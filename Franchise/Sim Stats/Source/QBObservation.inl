#pragma once
#include "../../../Gameplay/Runtime/Diagnostics.h"
// Narrow quicksim active-QB eligibility policy. Release installs only the five
// policy/reset sites. Developer observation trace requires the explicit
// MADDEN_QB_OBSERVATION_TRACE compile flag; no native calls, RNG or medical writes.
namespace QBObservation {
struct Saved { unsigned edi,esi,ebp,esp,ebx,edx,ecx,eax; };
static_assert(sizeof(Saved)==32 && sizeof(void*)==4,"exact x86 frame");
static std::uintptr_t beginResume{};
#ifdef MADDEN_QB_OBSERVATION_TRACE
static std::uintptr_t qbResume{},pressureResume{},cacheResume{},statResume{},rushResume{};
#endif
static std::uintptr_t refreshResume{},leaveResume{},statusResume{},eligibilityResume{};
static std::uintptr_t nativeCleanup=0x6f52c0, nativeAllow=0x6f527d;
struct RefreshScope { unsigned team=0,pgid=0x7fff,caller=0,status=0xff; bool seen=false; unsigned decisions=0,allowed=0; };
static thread_local RefreshScope scope{};
static constexpr unsigned Base=0x400000, Context=0x8e6a20;
#ifdef MADDEN_QB_OBSERVATION_TRACE
static thread_local unsigned refreshID=0;
static volatile LONG gameCounter=0;
static thread_local unsigned game=0,seq=0,home=0,away=0;
static constexpr unsigned Formation=0x894400,MaxGames=64,MaxEvents=4096;
#endif
#ifdef QB_OBSERVATION_SYNTHETIC
static unsigned char syntheticContext[0x7000]{};
static unsigned char syntheticNodes[220]{};
static unsigned syntheticRows[91]{};
static unsigned syntheticCount=0;
#endif
static unsigned Read(unsigned p){
#ifdef QB_OBSERVATION_SYNTHETIC
    if(p>=Context && p<=Context+sizeof(syntheticContext)-4)return *reinterpret_cast<const unsigned*>(syntheticContext+p-Context);
    if(p==0xe41f34)return 0xe41f50;
    if(p==0xe41f40)return 0xe42030;
    if(p==0xe41f44)return syntheticCount;
    if(p>=0xe41f50 && p<=0xe41f50+sizeof(syntheticNodes)-4)return *reinterpret_cast<const unsigned*>(syntheticNodes+p-0xe41f50);
    if(p>=0xe42030 && p<=0xe42030+sizeof(syntheticRows)-4)return syntheticRows[(p-0xe42030)/4];
#endif
    return *reinterpret_cast<const unsigned*>(p);
}
static unsigned OriginalSP(const Saved* r){return r->esp+4;}
#ifdef MADDEN_QB_OBSERVATION_TRACE
static bool Enabled(){return game && game<=MaxGames;}
static bool Event(){
    if(!Enabled())return false;
    ++seq;
    if(seq==MaxEvents+1)Gameplay::LogFormat(L"qb-observe","game=%u event=overflow; discard game",game);
    return seq<=MaxEvents;
}
static void LogContext(const char* type,unsigned ctx,unsigned player,unsigned extra1,unsigned extra2){
    if(ctx!=Context || !Event())return;
    const unsigned side=Read(ctx+0x4a64);
    if(side>1){Gameplay::LogFormat(L"qb-observe","game=%u seq=%u event=badside side=%u",game,seq,side);return;}
    const unsigned pgid=player?Read(player):0xffffffffu;
    const unsigned pos=player?Read(player+4):0xffffffffu;
    Gameplay::LogFormat(L"qb-observe","game=%u seq=%u event=%s side=%u pgid=%u pos=%u down=%d field=%d distance=%d clock=%u a=%d b=%d",game,seq,type,side,pgid,pos,Read(ctx+0x4a6c),Read(ctx+0x4a84),Read(ctx+0x4a88),Read(ctx+0x4a80),extra1,extra2);
}
#endif // developer trace helpers
// INJL UI dispatch 6F612C explicitly maps 10..19 to Will return soon,
// 20 to one quarter,21..22 to two/three quarters; 23+ never eligible here.
static bool Temporary(unsigned code){return code>=10 && code<=22;}
static bool IsRefresh(unsigned caller){return caller==0x404857 || caller==0x407ce6 || caller==0x407cf9;}
static bool CanAllow(const RefreshScope& x,unsigned pgid,unsigned nativeResult,bool role){
    return role && x.team && x.pgid==pgid && pgid<0x7fff && x.seen && Temporary(x.status) && nativeResult==0;
}
struct RoleEvidence {unsigned requested=255,original=255,candidate=255,selector=0;bool valid=false;};
static RoleEvidence ExistingQBMatch(const Saved* r,unsigned sp){
    RoleEvidence x{};x.selector=Read(sp+12);
    // Stock 6F4F90 mode4 invokes injury callback at 6F508F, return6F5091.
    // Old outer ESI saved by 6F5240 at [sp+8]; EDI is candidate row
    // offset, preserved by cdecl native query. No USLP mode3 or other caller.
    if(x.selector!=0x6f5091 || Read(sp+16)!=r->esi)return x;
    const unsigned node=Read(sp+8),nodes=Read(0xe41f34);
    const unsigned rows=Read(0xe41f40),count=Read(0xe41f44)&0xffff;
    if(nodes!=0xe41f50 || rows!=0xe42030 || !count || count>91 ||
       node<nodes || node-nodes>=220 || (node-nodes)%20 ||
       r->edi%4 || r->edi/4>=count)return x;
    const unsigned record=Read(rows+r->edi);
    x.requested=(Read(node)>>8)&0xff;x.original=Read(node+4)&0xff;x.candidate=(record>>16)&0xff;
    x.valid=x.original==0 && x.requested==0 && x.candidate==0 && (record&0xffff)==r->esi;
    return x;
}
static void Policy(Saved* r,unsigned tag){
    const unsigned sp=OriginalSP(r);
    switch(tag){
    case 9: { // 403cc0 actual refresh entry, preexisting slot only.
        scope={};const unsigned caller=Read(sp);
        if(!IsRefresh(caller))return;
        const unsigned team=Read(sp+4),id=Read(sp+8);
        if((team!=Context+0x24 && team!=Context+0x2540)||Read(team)!=id)return;
        const unsigned pgid=Read(team+0x33c),pos=Read(team+0x340);
        if(pos!=0 || pgid>=0x7fff)return;
        scope.team=team;scope.pgid=pgid;scope.caller=caller;
#ifdef MADDEN_QB_OBSERVATION_TRACE
        ++refreshID;
#endif
        return;
    }
    case 10: { // 403dc0 native cleanup, scope ends before tailcall.
#ifdef MADDEN_QB_OBSERVATION_TRACE
        if(scope.team && scope.decisions && Event())
            Gameplay::LogFormat(L"qb-observe","game=%u seq=%u event=qb_policy_refresh refresh=%u side=%u pgid=%u new=%u caller=%08x decisions=%u allowed=%u",game,seq,refreshID,unsigned(scope.team!=Context+0x24),scope.pgid,Read(scope.team+0x33c),scope.caller,scope.decisions,scope.allowed);
#endif
        scope={};return;
    }
    case 11: { // 6f6be5 reached only on successful stock IGAM query.
        scope.seen=false;
        if(!scope.team || Read(sp+8)!=0x6f5268 || Read(sp+12)!=scope.pgid || r->eax!=0)return;
        // Native returned INJL in byte [esp+6], INJT in [esp+7].
        scope.status=(Read(sp+4)>>16)&0xff;scope.seen=true;return;
    }
    case 12: { // 6f5268 actual return from stock IGAM lookup in injury callback.
        const unsigned nativeResult=r->eax&0xff;
        if(scope.team && scope.pgid==r->esi && scope.seen){
            const RoleEvidence role=ExistingQBMatch(r,sp);
            const bool allow=CanAllow(scope,r->esi,nativeResult,role.valid);
#ifdef MADDEN_QB_OBSERVATION_TRACE
            ++scope.decisions;if(allow)++scope.allowed;
            if(Event())Gameplay::LogFormat(L"qb-observe","game=%u seq=%u event=qb_policy refresh=%u side=%u pgid=%u code=%u native=%u allow=%u role=%u requested=%u original=%u candidate=%u selector=%08x caller=%08x quarter=%u clock=%u",game,seq,refreshID,unsigned(scope.team!=Context+0x24),scope.pgid,scope.status,nativeResult,unsigned(allow),unsigned(role.valid),role.requested,role.original,role.candidate,role.selector,scope.caller,Read(Context+0x4a7c),Read(Context+0x4a80));
#endif
            // Sentinel only in saved AL; naked thunk consumes it and jumps
            // native allow epilogue. No sentinel escapes into game logic.
            if(allow)r->eax=(r->eax&~0xffu)|2u;
        }
        scope.seen=false;return;
    }
    default:return;
    }
}
static void __cdecl Observe(Saved* r,unsigned tag){
    const DWORD err=GetLastError();
    __try {
        if(tag>=9){Policy(r,tag);}
        else if(tag==1){
            // The native game boundary is a mandatory policy reset even with trace off.
            scope={};
#ifdef MADDEN_QB_OBSERVATION_TRACE
            refreshID=0;
            game=static_cast<unsigned>(InterlockedIncrement(&gameCounter));seq=0;away=r->esi;home=r->edi;
            if(Enabled())Gameplay::LogFormat(L"qb-observe","game=%u event=start native_team0=%u native_team1=%u thread=%u",game,away,home,GetCurrentThreadId());
            else if(game==MaxGames+1)Gameplay::LogFormat(L"qb-observe","game=%u event=stop",game);
#endif
        }
#ifdef MADDEN_QB_OBSERVATION_TRACE
        else if(Enabled()){
            switch(tag){
            case 2: LogContext("qb_lookup",r->esi,r->eax,0,0);break;
            case 3: LogContext("pocket_draw",r->esi,r->ebp,r->eax,r->edi);break;
            case 4: {
                if(r->ebx!=Formation)break;
                unsigned addr=r->esi-8;
                if(addr!=Context+0x360 && addr!=Context+0x360+0x251c)break;
                if(!Event())break;
                unsigned side=(addr!=Context+0x360);
                unsigned caller=Read(OriginalSP(r)+20);
                Gameplay::LogFormat(L"qb-observe","game=%u seq=%u event=qb_cache side=%u old=%u new=%u caller=%08x",game,seq,side,Read(addr),r->eax,caller);
                break;
            }
            case 5: {
                const unsigned sp=OriginalSP(r),caller=Read(sp);
                // Only stock quicksim update requests. No actual DB read or write.
                if(caller<0x403000||caller>=0x40b000)break;
                if(!Event())break;
                Gameplay::LogFormat(L"qb-observe","game=%u seq=%u event=stat_request caller=%08x pgid=%u tag=%08x value=%d",game,seq,caller,Read(sp+4),Read(sp+8),Read(sp+12));
                break;
            }
            case 6: LogContext("gain_before",r->ebp,r->ebx,r->esi,r->edi);break;
            case 7: LogContext("gain_after",r->ebp,r->ebx,r->esi,r->edi);break;
            case 8: LogContext("pressure_rush",r->esi,r->ebx,0,0);break;
            default:break;
            }
        }
#endif
    } __except(EXCEPTION_EXECUTE_HANDLER){
        // Fail closed on a native read error: never carry an invalid QB scope.
#ifdef MADDEN_QB_OBSERVATION_TRACE
        if(Enabled())Gameplay::LogFormat(L"qb-observe","game=%u seq=%u event=read_error tag=%u; discard game",game,seq,tag);
        game=0;
#endif
        scope={};
    }
    SetLastError(err);
}
// Entry ESP, all GPR, flags, x87/XMM/MXCSR restored. No native RNG or state changes.
#define QB_OBS_SAVE(n) \
    __asm pushfd \
    __asm pushad \
    __asm cld \
    __asm mov ebp,esp \
    __asm sub esp,210h \
    __asm and esp,0fffffff0h \
    __asm fxsave [esp] \
    __asm push n \
    __asm push ebp \
    __asm call QBObservation::Observe \
    __asm add esp,8 \
    __asm fxrstor [esp] \
    __asm mov esp,ebp \
    __asm popad \
    __asm popfd
__declspec(naked) void Begin(){
    QB_OBS_SAVE(1)
    __asm {push ebx
        push esi
        push 8e6a20h
        jmp dword ptr[beginResume]}
}
#ifdef MADDEN_QB_OBSERVATION_TRACE
__declspec(naked) void QB(){
    QB_OBS_SAVE(2)
    __asm {mov ebp,eax
        mov eax,[esi+4a68h]
        jmp dword ptr[qbResume]}
}
__declspec(naked) void Pressure(){
    QB_OBS_SAVE(3)
    __asm {add esp,8
        cmp eax,edi
        jmp dword ptr[pressureResume]}
}
__declspec(naked) void Cache(){
    QB_OBS_SAVE(4)
    __asm {mov [esi-8],eax
        mov byte ptr[esi],0
        jmp dword ptr[cacheResume]}
}
__declspec(naked) void Stat(){
    QB_OBS_SAVE(5)
    __asm {sub esp,9ch
        jmp dword ptr[statResume]}
}
__declspec(naked) void Rush(){
    QB_OBS_SAVE(8)
    __asm {mov edx,[esi+4a64h]
        jmp dword ptr[rushResume]}
}
#endif // observation-only code is absent in release
__declspec(naked) void Refresh(){
    QB_OBS_SAVE(9)
    __asm {push ebx
        push ebp
        mov ebp,[esp+10h]
        jmp dword ptr[refreshResume]}
}
__declspec(naked) void Leave(){
    QB_OBS_SAVE(10)
    __asm {pop edi
        pop esi
        pop ebp
        pop ebx
        jmp dword ptr[nativeCleanup]}
}
__declspec(naked) void Status(){
    QB_OBS_SAVE(11)
    __asm {mov al,[esp+6]
        cmp al,1
        jmp dword ptr[statusResume]}
}
__declspec(naked) void Eligibility(){
    QB_OBS_SAVE(12)
    __asm {cmp al,2
        jne stock
        add esp,4
        jmp dword ptr[nativeAllow]
    stock:
        add esp,4
        test al,al
        jmp dword ptr[eligibilityResume]}
}
struct Hook {unsigned rva,len; unsigned char bytes[12]; void(*target)();std::uintptr_t*resume;};
static Hook Hooks[]={
    {0x85a1,7,{0x53,0x56,0x68,0x20,0x6a,0x8e,0},Begin,&beginResume},
#ifdef MADDEN_QB_OBSERVATION_TRACE
    {0x9416,8,{0x8b,0xe8,0x8b,0x86,0x68,0x4a,0,0},QB,&qbResume},
    {0x94d2,5,{0x83,0xc4,8,0x3b,0xc7},Pressure,&pressureResume},
    {0x3d1c,6,{0x89,0x46,0xf8,0xc6,0x06,0},Cache,&cacheResume},
    {0x2f2840,6,{0x81,0xec,0x9c,0,0,0},Stat,&statResume},
    {0xa3c2,6,{0x8b,0x96,0x64,0x4a,0,0},Rush,&rushResume},
#endif
    {0x3cc0,6,{0x53,0x55,0x8b,0x6c,0x24,0x10},Refresh,&refreshResume},
    {0x3dc0,9,{0x5f,0x5e,0x5d,0x5b,0xe9,0xf7,0x14,0x2f,0},Leave,&leaveResume},
    {0x2f6be5,6,{0x8a,0x44,0x24,0x06,0x3c,0x01},Status,&statusResume},
    {0x2f5268,5,{0x83,0xc4,0x04,0x84,0xc0},Eligibility,&eligibilityResume}
};
#ifdef MADDEN_QB_OBSERVATION_TRACE
static_assert(sizeof(Hooks)/sizeof(Hooks[0])==10,"developer bounded trace sites");
#else
static_assert(sizeof(Hooks)/sizeof(Hooks[0])==5,"release QB policy/reset sites only");
#endif
static bool Write(unsigned char*p,const unsigned char*b,unsigned n){
    DWORD old=0,tmp=0;
    if(!VirtualProtect(p,n,PAGE_EXECUTE_READWRITE,&old))return false;
    std::memcpy(p,b,n);
    const bool ok=!std::memcmp(p,b,n) && FlushInstructionCache(GetCurrentProcess(),p,n);
    const bool restored=VirtualProtect(p,n,old,&tmp)!=FALSE;
    return ok&&restored;
}
static bool InstallAt(unsigned char* image){
    // Guard all sites before any changes, and ensure x86 FXSR availability.
    if(!IsProcessorFeaturePresent(PF_XMMI_INSTRUCTIONS_AVAILABLE))return false;
    for(const auto&h:Hooks){
        MEMORY_BASIC_INFORMATION m{}; auto*p=image+h.rva;
        if(!VirtualQuery(p,&m,sizeof m)||m.AllocationBase!=image||m.State!=MEM_COMMIT||(m.Protect&(PAGE_NOACCESS|PAGE_GUARD))||
            (reinterpret_cast<std::uintptr_t>(p)-reinterpret_cast<std::uintptr_t>(m.BaseAddress)+h.len>m.RegionSize)||std::memcmp(p,h.bytes,h.len))return false;
    }
    for(const auto&h:Hooks)*h.resume=reinterpret_cast<std::uintptr_t>(image+h.rva+h.len);
    unsigned i=0;
    for(const auto&h:Hooks){
        unsigned char b[12];std::memset(b,0x90,sizeof b);b[0]=0xe9;
        // x86 rel32 arithmetic wraps modulo 2^32.
        const auto rel=static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(h.target)-reinterpret_cast<std::uintptr_t>(image+h.rva+5));
        std::memcpy(b+1,&rel,4);
        if(!Write(image+h.rva,b,h.len)){
            bool restored=true;for(unsigned j=0;j<=i;++j)restored=Write(image+Hooks[j].rva,Hooks[j].bytes,Hooks[j].len)&&restored;
#ifdef MADDEN_QB_OBSERVATION_TRACE
            Gameplay::LogFormat(L"qb-observe","install_failed index=%u rollback=%u",i,unsigned(restored));
#else
            Gameplay::LogFormat(L"qb-policy","install_failed index=%u rollback=%u",i,unsigned(restored));
#endif
            return false;
        }
        ++i;
    }
#ifdef MADDEN_QB_OBSERVATION_TRACE
    Gameplay::LogFormat(L"qb-observe","install_ok sites=%u max_games=%u max_events=%u policy=temporary_active_qb",i,MaxGames,MaxEvents);
#else
    Gameplay::LogFormat(L"qb-policy","install_ok sites=%u policy=temporary_active_qb trace=disabled",i);
#endif
    return true;
}
static bool Install(unsigned char* image){return reinterpret_cast<std::uintptr_t>(image)==Base && InstallAt(image);}
}



