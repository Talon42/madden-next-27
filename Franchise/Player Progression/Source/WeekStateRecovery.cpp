#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstring>
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../Gameplay/Runtime/Diagnostics.h"

#ifdef MADDEN_REPLACEMENT_PROGRESSION_TRIAL
namespace ReplacementProgression { int Finish(unsigned,unsigned); void Begin(); Gameplay::ModuleResult Install(const Gameplay::ModuleContext&); }
#endif
#ifdef MADDEN_SPECIALIST_ROSTER_TRIAL
void BeforeFranchiseRosterWeek();
#endif
namespace ProgressionWeekRecovery {
namespace {
std::uintptr_t weekState, continueResult, leaveResult, initializeWeek, updateWeek, finishWeek, advanceWeek, beginWeek;
using Stage=int(__cdecl*)(unsigned,unsigned);
int __cdecl ObserveFinish(unsigned week,unsigned phase) {
    const auto rc=reinterpret_cast<Stage>(finishWeek)(week,phase);
    if(rc) Gameplay::LogFormat(L"progression-week","End-of-week routine rc=%d phase=%u week=%u",rc,phase,week);
#ifdef MADDEN_REPLACEMENT_PROGRESSION_TRIAL
    if(!rc)return ReplacementProgression::Finish(week,phase);
#endif
    return rc;
}
int __cdecl ObserveAdvance(unsigned week) {
    const auto rc=reinterpret_cast<int(__cdecl*)(unsigned)>(advanceWeek)(week);
    if(rc) Gameplay::LogFormat(L"progression-week","Calendar counter advance rc=%d next=%u",rc,week);
    return rc;
}
int __cdecl ObserveBegin(unsigned week,unsigned phase) {
#ifdef MADDEN_SPECIALIST_ROSTER_TRIAL
    BeforeFranchiseRosterWeek();
#endif
    const auto rc=reinterpret_cast<Stage>(beginWeek)(week,phase);
    if(rc) Gameplay::LogFormat(L"progression-week","Start-of-week routine rc=%d phase=%u week=%u",rc,phase,week);
#ifdef MADDEN_REPLACEMENT_PROGRESSION_TRIAL
    if(!rc)ReplacementProgression::Begin();
#endif
    return rc;
}
#ifdef MADDEN_WEEK_TRANSITION_TRACE
void __cdecl ReportNativeError(unsigned site,int rc) {
    Gameplay::LogFormat(L"progression-week","Native transition aborted at RVA %06x rc=%d",site,rc);
}
#endif
using Initialize=int(__cdecl*)();
using Update=int(__cdecl*)(unsigned,unsigned);

void __cdecl ReloadWeek() {
    // Only called after the stock progression option gate has passed.
    const int rc=reinterpret_cast<Initialize>(initializeWeek)();
    const auto available=*reinterpret_cast<const std::uintptr_t*>(weekState)!=0;
    static LONG okay=0,broken=0;
    if(rc || !available) {
        if(InterlockedIncrement(&broken)<=4)
            Gameplay::LogFormat(L"progression-week","RELOAD FAILED rc=%d; progression context unavailable for this result",rc);
    } else if(InterlockedIncrement(&okay)<=4) {
        Gameplay::LogComponent(L"progression-week",L"Restored missing native week context before scoring a game result.");
    }
}

int __cdecl ObserveWeekChange(unsigned seasonType,unsigned week) {
    const auto rc=reinterpret_cast<Update>(updateWeek)(seasonType,week);
    if(rc) Gameplay::LogFormat(L"progression-week","Native week refresh returned %d (phase=%u, week index=%u)",rc,seasonType,week);
    return rc;
}

__declspec(naked) void EnsureWeek() {
    __asm {
        mov ecx,dword ptr [weekState]
        mov ecx,[ecx]
        test ecx,ecx
        jne ready
        pushfd
        pushad
        call ReloadWeek
        popad
        popfd
        mov ecx,dword ptr [weekState]
        mov ecx,[ecx]
        test ecx,ecx
        je unavailable
    ready:
        jmp dword ptr [continueResult]
    unavailable:
        jmp dword ptr [leaveResult]
    }
}

template<std::size_t N>
bool Match(unsigned char* image,unsigned rva,const unsigned char (&signature)[N]) {
    auto* at=image+rva;
    MEMORY_BASIC_INFORMATION m{};
    return VirtualQuery(at,&m,sizeof m) && m.AllocationBase==image &&
        m.State==MEM_COMMIT && !(m.Protect&(PAGE_GUARD|PAGE_NOACCESS)) &&
        at+N<=static_cast<unsigned char*>(m.BaseAddress)+m.RegionSize &&
        std::memcmp(at,signature,N)==0;
}
struct Patch { unsigned char* site; unsigned char before[6]; unsigned char after[6]; DWORD protection; std::size_t size; };
Patch MakePatch(unsigned char* site,std::size_t size,unsigned char opcode,std::uintptr_t target) {
    Patch p{};
    p.site=site; p.size=size;
    std::memcpy(p.before,site,size);
    p.after[0]=opcode; p.after[5]=0x90;
    const auto relative=static_cast<std::uint32_t>(target-reinterpret_cast<std::uintptr_t>(site+5));
    std::memcpy(p.after+1,&relative,4);
    return p;
}
#ifdef MADDEN_WEEK_TRANSITION_TRACE
struct Edge { unsigned from,to; };
constexpr Edge ErrorEdges[]{
    {0x3490f4,0x34940d},{0x34910f,0x34940b},{0x34911c,0x34940b},
    {0x34913c,0x34940b},{0x349149,0x34940b},{0x349156,0x34940b},
    {0x34919e,0x34940b},{0x34925b,0x34940b},{0x34926d,0x34940b},
    {0x34927f,0x34940b},{0x349291,0x34940b},{0x3492a3,0x34940b},
    {0x3492b5,0x34940b},{0x3492c7,0x34940b},{0x3492d9,0x34940b},
    {0x3492eb,0x34940b},{0x3492fd,0x34940b},{0x34930f,0x34940b},
    {0x349321,0x34940b},{0x349333,0x34940b},{0x34934c,0x34940b},
    {0x34935e,0x34940b},{0x349370,0x34940b},{0x349382,0x34940b},
    {0x307fec,0x3080fa},{0x308010,0x3080fa},{0x308034,0x3080fa},
    {0x308058,0x3080fa},{0x345399,0x3454bf}
};
bool TraceErrors(unsigned char* image) {
    constexpr auto count=sizeof(ErrorEdges)/sizeof(ErrorEdges[0]);
    constexpr unsigned stride=32;
    for(const auto e:ErrorEdges) {
        const auto x=e.to-e.from-6;
        const unsigned char stock[]{0x85,0xc0,0x0f,0x85,
            static_cast<unsigned char>(x),static_cast<unsigned char>(x>>8),
            static_cast<unsigned char>(x>>16),static_cast<unsigned char>(x>>24)};
        if(!Match(image,e.from-2,stock)) return false;
    }
    auto* area=static_cast<unsigned char*>(VirtualAlloc(nullptr,count*stride,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE));
    if(!area) return false;
    auto write32=[](unsigned char* to,std::uint32_t value){std::memcpy(to,&value,4);};
    auto delta=[](std::uintptr_t target,const unsigned char* past){
        return static_cast<std::uint32_t>(target-reinterpret_cast<std::uintptr_t>(past));
    };
    for(unsigned i=0;i<count;++i) {
        auto* at=area+i*stride;
        const auto e=ErrorEdges[i];
        // The original JNE still determines control flow. Record EAX and
        // preserve all machine state before jumping to the original target.
        constexpr unsigned char code[]{0x9c,0x60,0x50,0x68,0,0,0,0,0xe8,0,0,0,0,
                                       0x83,0xc4,8,0x61,0x9d,0xe9,0,0,0,0};
        std::memcpy(at,code,sizeof code);
        write32(at+4,e.from);
        write32(at+9,delta(reinterpret_cast<std::uintptr_t>(&ReportNativeError),at+13));
        write32(at+19,delta(reinterpret_cast<std::uintptr_t>(image+e.to),at+23));
    }
    DWORD old=0,scratch=0;
    if(!VirtualProtect(area,count*stride,PAGE_EXECUTE_READ,&old) ||
       !FlushInstructionCache(GetCurrentProcess(),area,count*stride)) {
        VirtualFree(area,0,MEM_RELEASE);
        return false;
    }
    unsigned countApplied=0;
    bool ok=true;
    for(unsigned i=0;i<count;++i) {
        auto* site=image+ErrorEdges[i].from;
        if(!VirtualProtect(site,6,PAGE_EXECUTE_READWRITE,&old)){ ok=false; break; }
        write32(site+2,delta(reinterpret_cast<std::uintptr_t>(area+i*stride),site+6));
        ++countApplied;
        const auto flushed=FlushInstructionCache(GetCurrentProcess(),site,6);
        const auto protectedAgain=VirtualProtect(site,6,old,&scratch);
        if(!flushed || !protectedAgain){ ok=false; break; }
    }
    if(!ok) {
        bool restored=true;
        for(unsigned i=0;i<countApplied;++i) {
            const auto e=ErrorEdges[i]; auto* site=image+e.from;
            if(!VirtualProtect(site,6,PAGE_EXECUTE_READWRITE,&old)){restored=false;continue;}
            write32(site+2,e.to-e.from-6);
            FlushInstructionCache(GetCurrentProcess(),site,6);
            VirtualProtect(site,6,old,&scratch);
        }
        if(restored) VirtualFree(area,0,MEM_RELEASE);
    }
    return ok;
}
#endif

}

Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& ctx) {
    using S=Gameplay::ModuleStatus;
    static bool active=false;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6) return {S::Unsupported};
    if(active) return {S::Active};
    if(!ctx.startup) return {S::Failed,L"Progression week recovery requires startup"};
    constexpr unsigned loadSite=0x36ca60, refreshCall=0x348f01, initializer=0x3683f0, refresh=0x36c5c0;
    constexpr unsigned char loadSig[]{0x8b,0x0d,0xec,0x4b,0xe4,0,0x83,0x79,0x10,7,0x74,0x19};
    constexpr unsigned char initSig[]{0x83,0xec,8,0x53,0x56,0x6a,1,0x68,0x47,0xaa,0x80,0};
    constexpr unsigned char refreshSig[]{0x83,0xec,8,0x8d,0x44,0x24,3,0x50,0x68,0x24,0xc0,0x84,0};
    constexpr unsigned char callerSig[]{0xe8,0xba,0x36,0x02,0,0x83,0xc4,8,0x85,0xc0};
    constexpr unsigned char finishSig[]{0xe8,0x49,0xfc,0xff,0xff,0x83,0xc4,8};
    constexpr unsigned char advanceSig[]{0xe8,0x24,0xf6,0xff,0xff,0x83,0xc4,4};
    constexpr unsigned char beginSig[]{0xe8,0xee,0xf9,0xff,0xff,0x83,0xc4,8};
    auto* image=ctx.image;
#ifdef MADDEN_SPECIALIST_ROSTER_TRIAL
    constexpr unsigned char firstWeekSig[]{0xe8,0x4a,0xf7,0xff,0xff,0x83,0xc4,8};
    if(!Match(image,0x349751,firstWeekSig))return {S::Pending,L"Waiting for the native phase-opening week path"};
#endif
    if(!Match(image,0x349462,finishSig) || !Match(image,0x349477,advanceSig) ||
       !Match(image,0x3494ad,beginSig) || !Match(image,loadSite,loadSig) || !Match(image,initializer,initSig) ||
       !Match(image,refresh,refreshSig) || !Match(image,refreshCall,callerSig))
        return {S::Pending,L"Waiting for exact progression week-state routines"};
    const auto base=reinterpret_cast<std::uintptr_t>(image);
    weekState=base+0xa44bec; continueResult=base+0x36ca66; leaveResult=base+0x36ca85;
    initializeWeek=base+initializer; updateWeek=base+refresh;
    finishWeek=base+0x3490b0; advanceWeek=base+0x348aa0; beginWeek=base+0x348ea0;
    Patch patches[]{MakePatch(image+loadSite,6,0xe9,reinterpret_cast<std::uintptr_t>(&EnsureWeek)),
                    MakePatch(image+refreshCall,5,0xe8,reinterpret_cast<std::uintptr_t>(&ObserveWeekChange)),
                    MakePatch(image+0x349462,5,0xe8,reinterpret_cast<std::uintptr_t>(&ObserveFinish)),
                    MakePatch(image+0x349477,5,0xe8,reinterpret_cast<std::uintptr_t>(&ObserveAdvance)),
                    MakePatch(image+0x3494ad,5,0xe8,reinterpret_cast<std::uintptr_t>(&ObserveBegin))
#ifdef MADDEN_SPECIALIST_ROSTER_TRIAL
                    ,MakePatch(image+0x349751,5,0xe8,reinterpret_cast<std::uintptr_t>(&ObserveBegin))
#endif
                    };
    DWORD scratch=0;
    unsigned applied=0;
    bool ok=true;
    for(auto& p:patches) {
        if(!VirtualProtect(p.site,p.size,PAGE_EXECUTE_READWRITE,&p.protection)){ok=false;break;}
        std::memcpy(p.site,p.after,p.size);
        ++applied;
        const auto flushed=FlushInstructionCache(GetCurrentProcess(),p.site,p.size);
        const auto protectedAgain=VirtualProtect(p.site,p.size,p.protection,&scratch);
        if(!flushed || !protectedAgain || std::memcmp(p.site,p.after,p.size)){ok=false;break;}
    }
    if(!ok){
        for(unsigned i=0;i<applied;++i) {
            auto& p=patches[i];
            if(!VirtualProtect(p.site,p.size,PAGE_EXECUTE_READWRITE,&scratch))continue;
            std::memcpy(p.site,p.before,p.size);
            FlushInstructionCache(GetCurrentProcess(),p.site,p.size);
            VirtualProtect(p.site,p.size,p.protection,&scratch);
        }
        return {S::Failed,L"Progression week-state patch failed verification"};
    }
#ifdef MADDEN_WEEK_TRANSITION_TRACE
    Gameplay::LogComponent(L"progression-week",TraceErrors(image)?L"Week transition diagnostics active.":L"Week transition diagnostics unavailable.");
#endif
    active=true;
    return {S::Active,L"Restore a missing week context before native performance progression"};
}
}
