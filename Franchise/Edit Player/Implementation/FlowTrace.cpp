#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../Gameplay/Runtime/Diagnostics.h"
#include <detours.h>
#include <cstring>
#include <cwchar>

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
void ObserveLeague(unsigned id,unsigned cmd) {
    if(!query || !id || id>=65535) return;
    unsigned year=0,phase=0,week=0,count=0,team=0,position=0,visor=0,eye=0;
    const char season[]="select 'RYES' into \x85 and 'TWES' into \x85 and 'NWES' into \x85 from 'IAES'\n";
    const char players[]="select count(*) into \x82 from 'YALP' where ('DIGP' = \x85)\n";
    const char gear[]="select 'DIGT' into \x85 and 'SOPP' into \x85 and 'SIVP' into \x85 and 'EYEP' into \x85 from 'YALP' where ('DIGP' = \x85)\n";
    __try {
        if(query(nullptr,season,&year,&phase,&week) || query(nullptr,players,&count,id) || count!=1 ||
           query(nullptr,gear,&team,&position,&visor,&eye,id)) {
            Gameplay::Log(L"League audit: season or unique player unavailable");return;
        }
        wchar_t line[210]{};
        swprintf_s(line,L"League audit: action=%08X year=%u phase=%u week=%u PGID=%u team=%u position=%u PVIS=%u PEYE=%u",cmd,year,phase,week,id,team,position,visor,eye);
        Gameplay::Log(line);
    } __except(EXCEPTION_EXECUTE_HANDLER) {query=nullptr;Gameplay::Log(L"League audit stopped");}
}

template<bool league> bool __cdecl Record(unsigned selector,unsigned command,const void* a,const void* b,void* c) {
    if(league && (selector&65535)==7) RecordTopGeometry();
    const unsigned before=*selection;
    static bool fromLeague=false;
    if(league && (selector&65535)==7) fromLeague=true;
    if(!league && (selector&65535)==14) fromLeague=false;
    if(!league && (selector&65535)==17 && fromLeague &&
       (command==0x80000001 || command==0x80000002)) ObserveLeague(before,command);
    const bool handled=(league?franchise:original)(selector,command,a,b,c);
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
    if(DetourTransactionBegin()!=NO_ERROR) return {ModuleStatus::Failed,L"Could not start observer setup"};
    if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR || DetourAttach(reinterpret_cast<PVOID*>(&original),Record<false>)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<PVOID*>(&franchise),Record<true>)!=NO_ERROR) {
        DetourTransactionAbort();
        return {ModuleStatus::Failed,L"Could not attach menu observer"};
    }
    if(DetourTransactionCommit()!=NO_ERROR) return {ModuleStatus::Failed,L"Could not enable menu observer"};
    installed=true;
    return {ModuleStatus::Active,L"Rosters and Franchise selectors with raw selection values"};
}
