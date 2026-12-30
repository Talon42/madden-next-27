// Quick-sim injury severity calibration; verbose developer diagnostics opt in via MADDEN_INJURY_TRACE. No new RNG draws.
#pragma once
#include "InjuryCalibration.h"
namespace SimInjuryTrace {
namespace {
constexpr unsigned Sites[]={0x540f,0x542a,0x6244,0x65d5,0x6625,0x691b,0x696b,0x6cd9,0x6e96,0x7695,0x9329,0xa0c3,0xa46d};
struct Counts {unsigned checks{},first{},resistance{},handler{},approved{},promoted{},accepted{},shortEvents{},weekly{},terminal{};};
struct Event {unsigned site{},pos{},pgid{},threshold{},team{},type{},duration{},pinj{},sourceClass{},severityDraw{},promotionBp{};bool valid{},pending{},hasDuration{},promotion{},hasPinj{};};
thread_local Event event{};
thread_local Counts counts[13][22]{};
std::uintptr_t base{},entryResume{},firstResume{},resistResume{},firstExit{},resistExit{},attemptResume{},resultResume{},durationResume{},severityResume{};
bool ReadPlayer(const unsigned* p,unsigned& pgid,unsigned& pos){
    __try {pgid=p[0];pos=p[1];return pgid<0x7fffu&&pos<22;} __except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
#ifdef MADDEN_INJURY_TRACE
void Dump(unsigned s,unsigned p){
    const auto &c=counts[s][p];
    Gameplay::LogFormat(L"injury-trace-count","caller_rva=%05x pos=%u checks=%u first_pass=%u resistance_pass=%u handler=%u type_draw=%u promoted=%u accepted=%u selected_short=%u selected_week=%u selected_terminal=%u",
        Sites[s],p,c.checks,c.first,c.resistance,c.handler,c.approved,c.promoted,c.accepted,c.shortEvents,c.weekly,c.terminal);
}
#endif
void __cdecl Enter(const unsigned* p,const unsigned* stack){
    event={};
    unsigned s=0;
    const auto caller=stack[0]-base;
    for(;s<13;++s)if(caller==Sites[s]+5)break;
    if(s==13||!p||!ReadPlayer(p,event.pgid,event.pos))return;
    event.site=s;event.threshold=stack[3]&255;event.team=stack[2];event.valid=true;
    auto& c=counts[s][event.pos];
    ++c.checks;
#ifdef MADDEN_INJURY_TRACE
    if(c.checks==1||c.checks%128==0)Dump(s,event.pos);
#endif
}
void __cdecl First(unsigned draw,unsigned threshold){
    if(event.valid&&draw<threshold)++counts[event.site][event.pos].first;
}
void __cdecl Resist(unsigned draw,unsigned resistance){
    if(event.valid&&draw>=resistance)++counts[event.site][event.pos].resistance;
}
bool ReadPinj(const unsigned* player,unsigned& pinj){
    __try {
        const auto* p=reinterpret_cast<const unsigned char*>(player);
        if(!p||!p[8])return false;
        const int scaled=*reinterpret_cast<const short*>(p+0x2e);
        if(scaled<0||scaled>255)return false;
        pinj=(scaled*99+127)/255;return true;
    } __except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
bool FullSeverityMode(){
    __try {
        // 6F5B10's dec/neg/sbb sequence uses ONE native severity bucket when
        // this byte ==1; all other values allow the six-entry table.
        return *reinterpret_cast<const unsigned char*>(base+0xa421a1)!=1;
    } __except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
void __cdecl Attempt(const unsigned* player){
    if(event.valid){
        event.pending=true;++counts[event.site][event.pos].handler;
        event.hasPinj=ReadPinj(player,event.pinj);
    }
}
unsigned __cdecl Severity(unsigned nativeClass,unsigned draw){
    if(!event.pending||!event.hasPinj||!FullSeverityMode())return nativeClass;
    // Reuse the existing 0..9999 severity draw within its original class.
    // A class-conditional rank gives the same promotion fraction in each
    // of classes 1 and 2 without consuming or changing any native RNG state.
    if(!SimInjuryCalibration::IsShortDraw(nativeClass,draw))return nativeClass;
    const auto bp=SimInjuryCalibration::PromotionBasisPoints(event.pos,event.pinj);
    event.sourceClass=nativeClass;event.severityDraw=draw;event.promotionBp=bp;
    if(!SimInjuryCalibration::ShouldPromote(nativeClass,draw,bp))return nativeClass;
    event.promotion=true;++counts[event.site][event.pos].promoted;
    // Existing native facility downgrade remains intact. No compensation,
    // so any facility downgrade will continue protecting the player.
    return 3;
}
unsigned __cdecl Duration(unsigned type,unsigned duration){
    if(!event.pending)return duration;
    // Mod-promoted class 3 is still bounded to short absences; the
    // selected roles retain an occasional third week. Real native
    // class 3 and more serious/terminal injuries are never changed.
    const auto code=SimInjuryCalibration::DurationCode(duration&255u,event.pos,event.promotion);
    event.type=type;event.duration=code;event.hasDuration=true;
    ++counts[event.site][event.pos].approved;
    return (duration&~255u)|code;
}
void __cdecl Result(unsigned rc,unsigned flag){
    if(!event.pending)return;
    auto& c=counts[event.site][event.pos];const bool accepted=rc==0&&flag==1;
    if(accepted){
        ++c.accepted;
        if(event.hasDuration){
            if(event.duration>=254)++c.terminal;
            else if(event.duration>=24)++c.weekly;
            else ++c.shortEvents;
        }
    }
    // Duration/type is the native eligibility-approved new candidate, NOT necessarily
    // the persisted result after recurrence/extension. No game tables are queried.
#ifdef MADDEN_INJURY_TRACE
    if(accepted||event.hasDuration||c.handler%32==1)
        Gameplay::LogFormat(L"injury-trace-event","caller_rva=%05x team=%u pos=%u pgid=%u threshold=%u rc=%u flag=%u accepted=%u type_draw=%u candidate_type=%u candidate_duration=%u pinj=%u pinj_known=%u initial_class=%u severity_draw=%u promotion_bp=%u promoted=%u checks=%u first=%u resist=%u handler=%u accepted_total=%u",
            Sites[event.site],event.team,event.pos,event.pgid,event.threshold,rc,flag,unsigned(accepted),unsigned(event.hasDuration),event.type,event.duration,event.pinj,unsigned(event.hasPinj),event.sourceClass,event.severityDraw,event.promotionBp,unsigned(event.promotion),c.checks,c.first,c.resistance,c.handler,c.accepted);
#endif
    event.pending=false;
}
// Preserve EFLAGS, GPRs and x87/SSE, including live register state at native
// intermediate sites. Saved-register layout at EBP: EDI/ESI/EBP/ESP/EBX/EDX/ECX/EAX.
#define INJ_TRACE_SAVE \
    __asm pushfd \
    __asm pushad \
    __asm mov ebp,esp \
    __asm sub esp,210h \
    __asm and esp,0fffffff0h \
    __asm fxsave [esp]
#define INJ_TRACE_RESTORE \
    __asm fxrstor [esp] \
    __asm mov esp,ebp \
    __asm popad \
    __asm popfd
__declspec(naked) void Entry(){
    INJ_TRACE_SAVE
    __asm {
        lea ecx,[ebp+24h]
        push ecx
        push dword ptr[ebp+1ch]
        call Enter
        add esp,8
    }
    INJ_TRACE_RESTORE
    __asm {
        push ecx
        push ebx
        push ebp
        mov ebp,[esp+14h]
        jmp dword ptr[entryResume]
    }
}
__declspec(naked) void FirstGate(){
    INJ_TRACE_SAVE
    __asm {
        push dword ptr[ebp+18h]
        push dword ptr[ebp+1ch]
        call First
        add esp,8
    }
    INJ_TRACE_RESTORE
    __asm {
        cmp eax,ecx
        jge rejected
        jmp dword ptr[firstResume]
    rejected:
        jmp dword ptr[firstExit]
    }
}
__declspec(naked) void ResistanceGate(){
    INJ_TRACE_SAVE
    __asm {
        push dword ptr[ebp+1ch]
        push dword ptr[ebp]
        call Resist
        add esp,8
    }
    INJ_TRACE_RESTORE
    __asm {
        cmp edi,eax
        jl rejected
        jmp dword ptr[resistResume]
    rejected:
        jmp dword ptr[resistExit]
    }
}
__declspec(naked) void HandlerAttempt(){
    INJ_TRACE_SAVE
    __asm {
        push dword ptr[ebp+10h]
        call Attempt
        add esp,4
    }
    INJ_TRACE_RESTORE
    __asm {
        mov ecx,[ebx]
        lea eax,[esp+13h]
        jmp dword ptr[attemptResume]
    }
}
__declspec(naked) void HandlerSeverity(){
    INJ_TRACE_SAVE
    __asm {
        push dword ptr[ebp+18h]
        push dword ptr[ebp+1ch]
        call Severity
        add esp,8
        mov [ebp+1ch],eax
    }
    INJ_TRACE_RESTORE
    __asm {
        mov ebx,[esp+20h]
        mov edi,eax
        jmp dword ptr[severityResume]
    }
}
__declspec(naked) void HandlerDuration(){
    INJ_TRACE_SAVE
    __asm {
        push dword ptr[ebp+1ch]
        push dword ptr[ebp+8]
        call Duration
        add esp,8
        mov [ebp+1ch],eax
    }
    INJ_TRACE_RESTORE
    __asm {
        lea ecx,[esp+14h]
        push ecx
        jmp dword ptr[durationResume]
    }
}
__declspec(naked) void HandlerResult(){
    INJ_TRACE_SAVE
    __asm {
        movzx ecx,byte ptr[ebp+3fh]
        push ecx
        push dword ptr[ebp+1ch]
        call Result
        add esp,8
    }
    INJ_TRACE_RESTORE
    __asm {
        add esp,8
        test eax,eax
        jmp dword ptr[resultResume]
    }
}
#undef INJ_TRACE_SAVE
#undef INJ_TRACE_RESTORE
struct Probe {unsigned rva,size;unsigned char stock[8];void (*hook)();std::uintptr_t* resume;};
const Probe probes[]={
    {0x4710,7,{0x51,0x53,0x55,0x8b,0x6c,0x24,0x14},Entry,&entryResume},
    {0x4731,8,{0x3b,0xc1,0x0f,0x8d,0x23,0x01,0x00,0x00},FirstGate,&firstResume},
    {0x47ad,8,{0x3b,0xf8,0x0f,0x8c,0xa5,0x00,0x00,0x00},ResistanceGate,&resistResume},
    {0x4827,6,{0x8b,0x0b,0x8d,0x44,0x24,0x13},HandlerAttempt,&attemptResume},
    {0x2f80d3,6,{0x8b,0x5c,0x24,0x20,0x8b,0xf8},HandlerSeverity,&severityResume},
    {0x2f7e43,5,{0x8d,0x4c,0x24,0x14,0x51},HandlerDuration,&durationResume},
    {0x4834,5,{0x83,0xc4,0x08,0x85,0xc0},HandlerResult,&resultResume},
};
bool Exact(unsigned char* image,const Probe& p){
    const auto* address=image+p.rva;MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(address,&m,sizeof m)||m.AllocationBase!=image||m.State!=MEM_COMMIT||
       (m.Protect&(PAGE_NOACCESS|PAGE_GUARD)))return false;
    const auto offset=reinterpret_cast<std::uintptr_t>(address)-reinterpret_cast<std::uintptr_t>(m.BaseAddress);
    return p.size<=m.RegionSize&&offset<=m.RegionSize-p.size&&!std::memcmp(address,p.stock,p.size);
}
}
bool Install(unsigned char* image){
    static bool active=false;if(active)return true;
    if(!image)return false;
    const Probe severityPreconditions[]={
        {0x2f5b10,8,{0xa0,0xa1,0x21,0xe4,0x00,0x56,0x33,0xf6},nullptr,nullptr},
        {0x2f5b31,8,{0x0f,0xb7,0xc8,0x83,0xc4,0x08,0x33,0xc0},nullptr,nullptr},
        {0x2f80ce,5,{0xe8,0x3d,0xda,0xff,0xff},nullptr,nullptr},
        {0x2f5b40,8,{0x0f,0xb7,0x14,0x45,0x58,0x65,0x8d,0x00},nullptr,nullptr},
    };
    for(const auto& p:severityPreconditions)if(!Exact(image,p)){
        Gameplay::LogFormat(L"injury-trace","Severity precondition mismatch rva=%05x; no patches made",p.rva);return false;
    }
    for(const auto& p:probes)if(!Exact(image,p)){
        Gameplay::LogFormat(L"injury-trace","Native byte mismatch rva=%05x; no diagnostic patches made",p.rva);return false;
    }
    base=reinterpret_cast<std::uintptr_t>(image);firstExit=base+0x485c;resistExit=base+0x485a;
    constexpr unsigned N=sizeof(probes)/sizeof(probes[0]);
    unsigned installed=0;DWORD old[N]{},tmp{};
    for(unsigned i=0;i<N;++i){
        const auto& p=probes[i];auto* address=image+p.rva;*p.resume=base+p.rva+p.size;
        if(!VirtualProtect(address,p.size,PAGE_EXECUTE_READWRITE,&old[i]))break;
        unsigned char jump[8]={0xe9,0,0,0,0,0x90,0x90,0x90};
        const auto relative=static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(p.hook)-(base+p.rva+5));
        std::memcpy(jump+1,&relative,4);std::memcpy(address,jump,p.size);
        ++installed;
        bool ok=!std::memcmp(address,jump,p.size)&&FlushInstructionCache(GetCurrentProcess(),address,p.size);
        ok=(VirtualProtect(address,p.size,old[i],&tmp)!=FALSE)&&ok;
        if(!ok)break;
        if(i+1==N){active=true;break;}
    }
    if(!active){
        while(installed){const auto i=--installed;const auto& p=probes[i];auto* address=image+p.rva;
            if(VirtualProtect(address,p.size,PAGE_EXECUTE_READWRITE,&tmp)){
                std::memcpy(address,p.stock,p.size);FlushInstructionCache(GetCurrentProcess(),address,p.size);
                VirtualProtect(address,p.size,old[i],&tmp);
            }
        }
        Gameplay::LogComponent(L"injury-trace",L"Diagnostic transaction failed; restored native bytes.");return false;
    }
    Gameplay::LogComponent(L"injury-trace",L"Quick-sim injury severity Trial44 follow-up: cached HB role promotion +10pp; TE/DE/DT promotion +15pp; OT/LB/CB/S +5pp; selected TE/DL/DB promoted durations 1-3wk. Native serious injuries/RNG unchanged. Verbose counters/events require MADDEN_INJURY_TRACE.");
    return true;
}
}



