#include <intrin.h>
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../Gameplay/Runtime/Diagnostics.h"
#include <detours.h>
#include <cstring>
#include <cwchar>

#include "TestGate.h"
void RecordTopGeometry();
namespace {
using Dispatch = bool(__cdecl*)(unsigned, unsigned, const void*, const void*, void*);
Dispatch original = nullptr, franchise=nullptr;
volatile unsigned* selection=nullptr;
constexpr unsigned char franchiseSig[]={0x0f,0xb7,0x44,0x24,4,0x83,0xf8,0x1b,0x0f,0x87,0xdc,2,0,0,0xff,0x24,0x85,0x30,0x36,0x67,0};
constexpr unsigned char getter[]={0xa1,0x58,0x27,0x91,0,0xc3};
bool installed = false;
constexpr unsigned routerRva=0x24a1a0;
constexpr unsigned char expected[]={0x0f,0xb7,0x44,0x24,0x04,0x48,0x83,0xf8,0x15,0x0f,0x87,0xf4,0x01,0x00,0x00,0xff,0x24,0x85,0xa8,0xa3,0x64,0x00};
volatile LONG remaining=1200;
ULONGLONG lastWrite=0;
unsigned lastSelector=~0u, lastCommand=~0u;
volatile LONG writing=0;


constexpr unsigned char querySig[]={0xa1,0x00,0xa6,0xe1,0x00,0x8b,0x15,0x04,0xa6,0xe1,0x00,0x83,0xec,0x0c,0x53,0x8b,0x5c,0x24,0x14,0x55,0x56,0x8b,0xf0,0x0f};

using Query=int(__cdecl*)(void*,const char*,...);
Query query=nullptr;


using Rebuild=int(__cdecl*)(unsigned,unsigned,unsigned,unsigned);
Rebuild rebuild=nullptr;
volatile LONG inDone=0;
int __cdecl TraceRebuild(unsigned team,unsigned players,unsigned chart,unsigned mode) {
    void* caller=_ReturnAddress();
    int result=rebuild(team,players,chart,mode);
    if(team==24) {
        wchar_t msg[180]{};
        swprintf_s(msg,L"Chart audit: Ravens rebuild caller=%p players=%08X chart=%08X mode=%u duringDone=%ld rc=%d",caller,players,chart,mode,inDone,result);
        Gameplay::Log(msg);
    }
    return result;
}
void ChartState(const wchar_t* phase) {
    if(!query || !loaded) return;
    unsigned count=0,rating=0;
    const char slots[]="select count(*) into \x85 from 'THCD' where ('DIGT' = \x85)\n";
    const char team[]="select 'BLRT' into \x85 from 'MAET' where ('DIGT' = \x85)\n";
    if(query(nullptr,slots,&count,24u) || query(nullptr,team,&rating,24u)) {
        Gameplay::Log(L"Chart audit unavailable");return;
    }
    wchar_t msg[120]{};
    swprintf_s(msg,L"Chart audit: %s Ravens slots=%u TRLB=%u",phase,count,rating);
    Gameplay::Log(msg);
}
struct Protected { unsigned value[7]; };
Protected baseline{};
bool readProtected(Protected& out) {
    constexpr char read[]="select 'EGFP' into \x85 and 'KMFP' into \x85 and 'ROMP' into \x85 and 'RWLP' into \x85 and 'RWLT' into \x85 and 'RWRP' into \x85 and 'RWRT' into \x85 from 'YALP' where ('DIGP' = \x85)\n";
    for(auto& v:out.value) v=~0u;
    return query && !query(nullptr,read,&out.value[0],&out.value[1],&out.value[2],&out.value[3],&out.value[4],&out.value[5],&out.value[6],1326u);
}
bool captureProtected() {
    constexpr Protected expectedValues={{1,8,90,2,2,2,2}};
    return readProtected(baseline) && !std::memcmp(&baseline,&expectedValues,sizeof baseline);
}
bool restoreProtected(LONG stamp) {
    if(!selection || *selection!=1326 || stamp!=loaded || !query) return false;
    Protected after{},check{};
    if(!readProtected(after)) return false;
    if(!std::memcmp(&baseline,&after,sizeof after)){
        Gameplay::Log(L"Visor test: protected fields already unchanged");
        return true;
    }
    wchar_t msg[200]{};
    swprintf_s(msg,L"Visor test: before correction PFGE=%u PFMK=%u PMOR=%u PLWR=%u TLWR=%u PRWR=%u TRWR=%u",after.value[0],after.value[1],after.value[2],after.value[3],after.value[4],after.value[5],after.value[6]);
    Gameplay::Log(msg);
    constexpr char update[]="update 'YALP' set 'EGFP' = \x85 and 'KMFP' = \x85 and 'ROMP' = \x85 and 'RWLP' = \x85 and 'RWLT' = \x85 and 'RWRP' = \x85 and 'RWRT' = \x85 where ('DIGP' = \x85) and ('DIGT' = \x85) and ('SOPP' = \x85)\n";
    if(stamp!=loaded || *selection!=1326 ||
       query(nullptr,update,baseline.value[0],baseline.value[1],baseline.value[2],baseline.value[3],baseline.value[4],baseline.value[5],baseline.value[6],1326u,24u,1u)) return false;
    return readProtected(check) && !std::memcmp(&check,&baseline,sizeof check);
}

bool ObserveLeague(unsigned id,unsigned cmd) {
    if(!query || !id || id>=65535) return false;
    unsigned year=0,phase=0,week=0,count=0,team=0,position=0,visor=0,eye=0;
    const char season[]="select 'RYES' into \x85 and 'TWES' into \x85 and 'NWES' into \x85 from 'IAES'\n";
    const char players[]="select count(*) into \x82 from 'YALP' where ('DIGP' = \x85)\n";
    const char gear[]="select 'DIGT' into \x85 and 'SOPP' into \x85 and 'SIVP' into \x85 and 'EYEP' into \x85 from 'YALP' where ('DIGP' = \x85)\n";
    __try {
        if(query(nullptr,season,&year,&phase,&week) || query(nullptr,players,&count,id) || count!=1 ||
           query(nullptr,gear,&team,&position,&visor,&eye,id)) {
            Gameplay::Log(L"League audit: season or unique player unavailable");return false;
        }
        wchar_t line[210]{};
        swprintf_s(line,L"League audit: action=%08X year=%u phase=%u week=%u PGID=%u team=%u position=%u PVIS=%u PEYE=%u",cmd,year,phase,week,id,team,position,visor,eye);
        Gameplay::Log(line);
        return id==1326 && year==0 && phase==200 && week==0 && team==24 && position==1 && visor==2 && eye==0;
    } __except(EXCEPTION_EXECUTE_HANDLER) {query=nullptr;Gameplay::Log(L"League audit stopped");return false;}
}

template<bool league> bool __cdecl Record(unsigned selector,unsigned command,const void* a,const void* b,void* c) {
    if(league && (selector&65535)==7) RecordTopGeometry();
    const unsigned before=*selection;

    if(league && (selector&65535)==7) fromLeague=true;
    if(!league && (selector&65535)==14) {fromLeague=false;opened=0;}
    if(!league && (selector&65535)==17 && command==0x80000001) {
        opened=0;
        LONG stamp=loaded;
        if(fromLeague) ChartState(L"editor open");
        if(fromLeague && stamp && !used && ObserveLeague(before,command) && captureProtected() && stamp==loaded) {
            opened=stamp;
            Gameplay::Log(L"Persistence test: verified EDITTEST and PGID 1326 at open");
        } else Gameplay::Log(L"Persistence test: editor locked at open");
    }
    const bool handled=(league?franchise:original)(selector,command,a,b,c);
    if(!league && (selector&65535)==17 && command==0x80000002) {if(opened || used) ChartState(L"editor closed");opened=0;}
    const unsigned after=*selection;
    selector&=0xffffu;
    if (remaining<=0 || (league ? selector!=7 : (selector!=14 && selector!=17)) ||
        InterlockedCompareExchange(&writing,1,0))
        return handled;
    const auto now=GetTickCount64();
    static unsigned lastValue=0;
    if (before!=after || after!=lastValue || selector!=lastSelector || command!=lastCommand || now-lastWrite>=1200) {
        --remaining; lastValue=after;
        lastSelector=selector; lastCommand=command; lastWrite=now;
        wchar_t line[180]{};
        swprintf_s(line,L"EditTrace: %llu group=%u selector=%u action=%08X handled=%u selection=%08X->%08X",
                   now,league?16u:7u,selector,command,handled?1u:0u,before,after);
        Gameplay::Log(line);
    }
    InterlockedExchange(&writing,0);
    return handled;
}
}
Gameplay::ModuleResult EditPlayerMenuTraceTick(const Gameplay::ModuleContext& ctx) {
    using Gameplay::ModuleStatus;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6) return {ModuleStatus::Unsupported};
    if(installed) return {ModuleStatus::Active};
    auto* site=ctx.image+routerRva;
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(site,&m,sizeof(m)) || m.State!=MEM_COMMIT || m.AllocationBase!=ctx.image ||
       (m.Protect&(PAGE_GUARD|PAGE_NOACCESS)) || std::memcmp(site,expected,sizeof(expected)))
        return {ctx.startup?ModuleStatus::Pending:ModuleStatus::Failed,L"Verified menu selector signature unavailable"};

    auto* root=ctx.image+0x273340;
    auto* slot=ctx.image+0x512758;
    if(std::memcmp(root,franchiseSig,sizeof franchiseSig) ||
       std::memcmp(ctx.image+0x170a10,getter,sizeof getter) ||
       !VirtualQuery(slot,&m,sizeof m) || m.State!=MEM_COMMIT || (m.Protect!=PAGE_READWRITE && m.Protect!=PAGE_EXECUTE_READWRITE && m.Protect!=PAGE_WRITECOPY && m.Protect!=PAGE_READONLY && m.Protect!=PAGE_EXECUTE_WRITECOPY && m.Protect!=PAGE_EXECUTE_READ) ||
       m.AllocationBase!=ctx.image || reinterpret_cast<unsigned>(slot)!=0x912758u)
        return {ctx.startup?ModuleStatus::Pending:ModuleStatus::Failed,L"Selection trace signatures unavailable"};
    if(!std::memcmp(ctx.image+0x2b5eb0,querySig,sizeof querySig))
        query=reinterpret_cast<Query>(ctx.image+0x2b5eb0);
    else Gameplay::Log(L"League audit: query signature unavailable");
    selection=reinterpret_cast<volatile unsigned*>(slot);
    franchise=reinterpret_cast<Dispatch>(root);
    original=reinterpret_cast<Dispatch>(site);
    constexpr unsigned char native[]={0x55,0x8b,0xec,0x83,0xe4,0xf8,0x81,0xec,0xe4,0x02,0,0,0xa1,0,0x61,0x8e,0};
    if(std::memcmp(ctx.image+0x2eda00,native,sizeof native)) return {ModuleStatus::Failed,L"Chart signature unavailable"};
    rebuild=reinterpret_cast<Rebuild>(ctx.image+0x2eda00);
    if(DetourTransactionBegin()!=NO_ERROR) return {ModuleStatus::Failed,L"Could not start observer setup"};
    if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR ||
       DetourAttach(reinterpret_cast<PVOID*>(&rebuild),TraceRebuild)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<PVOID*>(&realRead),TrackRead)!=NO_ERROR || DetourAttach(reinterpret_cast<PVOID*>(&original),Record<false>)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<PVOID*>(&franchise),Record<true>)!=NO_ERROR) {
        DetourTransactionAbort();
        return {ModuleStatus::Failed,L"Could not attach menu observer"};
    }
    if(DetourTransactionCommit()!=NO_ERROR) return {ModuleStatus::Failed,L"Could not enable menu observer"};
    installed=true;
    return {ModuleStatus::Active,L"Rosters and Franchise selectors with raw selection values"};
}





int __cdecl TestCommit(int mode) {
    LONG stamp=opened;
    opened=0;
    if(!installed || !fromLeague || !stamp || stamp!=loaded || mode!=1 || !selection || *selection!=1326 ||
       !ObserveLeague(*selection,0x64ce30) || !captureProtected() || stamp!=loaded || *selection!=1326 || InterlockedCompareExchange(&used,1,0)) {
        Gameplay::Log(L"Persistence test: commit blocked");return 0;
    }
    Gameplay::Log(L"Persistence test: one native Done for EDITTEST PGID 1326");
    ChartState(L"before native commit");
    InterlockedExchange(&inDone,1);
    const int result=nativeCommit(mode);
    InterlockedExchange(&inDone,0);
    ChartState(L"after native commit");
    if(restoreProtected(stamp))
        Gameplay::Log(L"Visor test: all seven fields verified unchanged after correction");
    else Gameplay::Log(L"Visor test: protection FAILED, discard test changes");
    ObserveLeague(*selection,0x64ce35);
    return result;
}
void SetCommitTarget(unsigned char* p) { nativeCommit=reinterpret_cast<NativeCommit>(p); }
