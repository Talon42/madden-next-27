// Display only: two calls in the shared Owner Mode header, never the common
// game stat functions themselves. The stock calls always run first.
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../Gameplay/Runtime/InstalledFeatures.h"
#include "HistoryMath.h"
#include "TeamRecordTotals.h"
#include "TeamRecordTitle.h"
#include "VerifiedTeamRecords.h"
#include "SuperBowlHistoryGuard.h"
#include "LeagueRecordRates.h"
#include "LeagueRecordOverlay.h"
#include "../../../Gameplay/Runtime/Diagnostics.h"
#ifdef MADDEN_PLAYER_AWARDS_TRIAL
#include "PlayerAwards.h"
#endif
#include <cstdint>
#include <cstring>
#include <cwchar>

namespace FranchiseHistory {
namespace {
#include "HistoryRows.inc"
static_assert(_countof(history)==32 && sizeof(Record)==16);
using Query=int(__cdecl*)(int,const char*,...);
using AllTime=void(__cdecl*)(int,Record*);
Query query=nullptr;
AllTime nativeAllTime=nullptr;
void* nativeWinning=nullptr;

bool Readable(const void* p,std::size_t size,const void* image) {
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(p,&m,sizeof m)||m.State!=MEM_COMMIT||m.AllocationBase!=image||
        (m.Protect&(PAGE_GUARD|PAGE_NOACCESS))) return false;
    const auto offset=static_cast<const BYTE*>(p)-static_cast<const BYTE*>(m.BaseAddress);
    return offset>=0&&static_cast<std::size_t>(offset)<=m.RegionSize&&
        size<=m.RegionSize-static_cast<std::size_t>(offset);
}

const Baseline* Find(int team) {
    if(team<0 || team>31) return nullptr;
    // Look up the franchise ID from the selected runtime team ID. Save IDs
    // for Houston, Minnesota and Tennessee aren't template ID minus one.
    constexpr char id[]="select 'DIOT' into \x82 from 'MAET' where 'DIGT' = \x85\n";
    int original=0;
    if(query(0,id,&original,team)||original<1||original>32) return nullptr;
    return &history[original-1];
}

bool IsModernFranchise() {
    // Same opening-calendar schedule signature used by the calendar display
    // feature. Does not use the selected team or any current-season result.
    constexpr char anchor[]="select count(*) into \x82 from 'HHCS' where ('RYES' = \x85) and ('TWES' = \x85) and ('NWES' = \x85) and ('ATSG' = \x85) and ('GTAG' = \x85) and ('GTHG' = \x85)\n";
    unsigned first=0,second=0;
    return !query(0,anchor,&first,0u,25u,17u,1u,27u,23u)&&first==1u
        && !query(0,anchor,&second,0u,25u,17u,1u,10u,25u)&&second==1u;
}

#ifdef MADDEN_PLAYER_AWARDS_TRIAL
#include "PlayerAwards.inl"
#endif
struct HeaderPass { int team; const Baseline* baseline; };
thread_local HeaderPass pass{-1,nullptr};
void __cdecl AllTimeHook(int team,Record* record) {
    pass={team,nullptr};
    nativeAllTime(team,record);
    if(!record) return;
    if(const auto* baseline=Find(team); baseline&&IsModernFranchise()) {
        *record=Add(*record,*baseline);
        pass.baseline=baseline;
    }
}
int __cdecl AddWinning(int team,int nativeCount) {
    const auto current=pass;
    pass={-1,nullptr};
    return current.team==team&&current.baseline?nativeCount+current.baseline->winningSeasons:nativeCount;
}
// The second stock call takes the team in ESI rather than a stack argument.
__declspec(naked) void WinningHook() {
    __asm {
        call dword ptr [nativeWinning]
        push eax
        push esi
        call AddWinning
        add esp,8
        ret
    }
}
}

Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& context) {
    using S=Gameplay::ModuleStatus;
    if(context.version!=Gameplay::GameVersion::UsPatch6) return {S::Unsupported};
    static bool active=false;
    if(active) return {S::Active};
    if(!Gameplay::FeatureInstalled(Gameplay::InstalledFeature::History,L"FranchiseHistory.enabled"))
        return {S::Stock};
    auto* base=context.image;
    constexpr unsigned sites[]={0x27f607,0x27f61a};
    constexpr unsigned targets[]={0x27e500,0x27f2a0};
    constexpr unsigned char expected[]={0x8d,0x4c,0x24,0x20,0x51,0x56,0xe8,0xf4,0xee,0xff,0xff,
        0x8b,0x57,0x04,0x52,0x55,0x8d,0x44,0x24,0x30,0xe8,0xd6,0xeb,0xff,0xff,
        0xe8,0x81,0xfc,0xff,0xff,0x50};
    if(!Readable(base+0x27f601,sizeof expected,base)||std::memcmp(base+0x27f601,expected,sizeof expected)||
        !Readable(base+targets[0],16,base)||!Readable(base+targets[1],16,base)||!Readable(base+0x2b5eb0,16,base))
        return {context.startup?S::Pending:S::Failed,L"Original Owner Mode header calls not found"};

    DWORD old=0;
    constexpr unsigned region=sites[1]+5-sites[0];
    if(!VirtualProtect(base+sites[0],region,PAGE_EXECUTE_READWRITE,&old))
        return {S::Failed,L"Owner Mode header unchanged"};
    query=reinterpret_cast<Query>(base+0x2b5eb0);
    nativeAllTime=reinterpret_cast<AllTime>(base+targets[0]);
    nativeWinning=base+targets[1];
    const std::uintptr_t hooks[]={reinterpret_cast<std::uintptr_t>(&AllTimeHook),reinterpret_cast<std::uintptr_t>(&WinningHook)};
    for(unsigned i=0;i<_countof(sites);++i) {
        const auto delta=static_cast<std::uint32_t>(hooks[i]-reinterpret_cast<std::uintptr_t>(base+sites[i]+5));
        std::memcpy(base+sites[i]+1,&delta,4);
    }
    FlushInstructionCache(GetCurrentProcess(),base+sites[0],region);
    DWORD ignored=0;
    VirtualProtect(base+sites[0],region,old,&ignored);
    active=true;
    const bool totals=TeamRecordTotals::Apply(base);
    Gameplay::LogComponent(L"team-record-totals",totals?
        L"Team Records total offense and total defense corrected at four exact native sites.":
        L"Team Records correction did not verify or restore native protection; inspect signatures before relying on corrected totals.");
    static_assert(_countof(TeamRecordOverlay::VerifiedRows)==1024);
    const bool records=totals&&TeamRecordOverlay::Install(base,TeamRecordOverlay::VerifiedRows,_countof(TeamRecordOverlay::VerifiedRows));
    Gameplay::LogComponent(L"team-record-history",records?
        L"Team Records: verified 1024 records from 1966 through 2025; display-only native comparison armed.":
        L"Historical Team Records overlay unavailable; native records retained.");
    const bool title=records&&TeamRecordOverlay::InstallTitle(base);
    Gameplay::LogComponent(L"team-record-history",title?
        L"Team Records 1966+ exact scene caption active.":
        L"Stock Team Records caption retained.");
    const auto leagueRates=LeagueRecordRates::Apply(base,context.startup);
    const bool leagueRateReady=leagueRates==LeagueRecordRates::Result::Applied;
    Gameplay::LogComponent(L"league-record-rates",leagueRateReady?
        L"League Records: eight guarded record-only rate and eligibility sites corrected.":
        leagueRates==LeagueRecordRates::Result::UnsafeFailure?
        L"HOLD: League record rate protection or rollback could not be verified.":
        L"League record rates not ready or safely rolled back; historical overlay disabled.");
    const bool leagueHistory=leagueRateReady&&LeagueRecordHistory::Display::Install(base,context.startup);
    Gameplay::LogComponent(L"league-record-history",leagueHistory?
        L"League Records: all 64 verified historical individual records and native winner overlay armed.":
        L"Historical individual record overlay unavailable; stock presentation retained.");
    Gameplay::LogComponent(L"super-bowl-history",SuperBowlHistory::Install(base)?
        L"Super Bowl I-LX: exact paired historical archives and native logo selection verified.":
        L"Super Bowl historical selector not verified or protection restore failed; inspect archive compatibility.");
#ifdef MADDEN_PLAYER_AWARDS_TRIAL
    if(InstallAwardDisplay(base)) return {S::Active,L"Owner Mode history and Player Information historical awards enabled"};
    return {S::Active,L"Owner Mode history enabled; Player Information award signatures did not match"};
#else
    return {S::Active,L"Owner Mode history display enabled for the authored 2026 franchise"};
#endif
}
}
