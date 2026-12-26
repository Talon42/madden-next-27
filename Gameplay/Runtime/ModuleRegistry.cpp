#include "ModuleRegistry.h"
#include "Diagnostics.h"
#ifdef MADDEN_IR_CAP_GUARD
namespace InjuryCapGuard { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif

#ifdef MADDEN_ROOKIE_SCALE_TRIAL
namespace RookieScaleTrial { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif
#ifdef MADDEN_PROGRESSION_WEEK_RECOVERY
namespace ProgressionWeekRecovery { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif
#ifdef MADDEN_REPLACEMENT_PROGRESSION_TRIAL
#ifndef MADDEN_PROGRESSION_WEEK_RECOVERY
#error Replacement progression requires the progression week recovery hook.
#endif
namespace ReplacementProgression { Gameplay::ModuleResult Install(const Gameplay::ModuleContext&); }
namespace {
Gameplay::ModuleResult ReplacementTick(const Gameplay::ModuleContext& ctx) {
    // Week checkpoint interception must be active before suppressing native writers.
    const auto week=ProgressionWeekRecovery::Tick(ctx);
    if(week.status!=Gameplay::ModuleStatus::Active)
        return {week.status,L"Waiting for verified progression week checkpoint hooks"};
    return ReplacementProgression::Install(ctx);
}
}
#endif
#ifdef MADDEN_NO_FULLBACK_DRAFT_TRIAL
Gameplay::ModuleResult FullbackRemovalDraftTick(const Gameplay::ModuleContext&);
Gameplay::ModuleResult FullbackRemovalProBowlTick(const Gameplay::ModuleContext&);
#endif

#ifdef MADDEN_FULLBACK_UI_TRIAL
namespace FullbackUiTrial { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif
#ifdef MADDEN_KICKOFF_PERSONNEL_TRIAL
namespace KickoffPersonnelTrial { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif
#ifdef MADDEN_SIM_PLAYER_ALLOCATION_TRIAL
namespace SimAllocationTrial { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif
#ifdef MADDEN_SIM_DOWN_PASS_TRIAL
namespace SimDownPassTrial { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif

#ifdef MADDEN_SIM_THIRD_DOWN_TRIAL
namespace SimThirdDownTrial { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif

#ifdef MADDEN_COACH_PERSONALITY_TRIAL
namespace CoachPersonalityTrial { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif

#ifdef MADDEN_SIM_DECISION_TRIAL
namespace SimDecisionTrial { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif
#ifdef MADDEN_SIM_KICKING_TRIAL
namespace SimKickingTrial { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif
#ifdef MADDEN_SIM_EFFICIENCY_TRIAL
namespace SimEfficiencyTrial { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif
#ifdef MADDEN_SIM_PASS_TRIAL
namespace SimPassingTrial { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif
#ifdef MADDEN_SIM_PACE_TRIAL
namespace SimPaceTrial { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif
#ifdef MADDEN_TENDENCY_TRIAL
namespace TendencyTrial { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif
#ifdef MADDEN_TEAM_RATING_TRIAL
namespace TeamRatingTrial { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif
#ifdef MADDEN_FRANCHISE_HISTORY
namespace FranchiseHistory { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif
#ifdef MADDEN_QB_CURVE_TRIAL
namespace QbAskCurveTrial { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif
#ifdef MADDEN_OWNER_REVENUE_TRIAL
namespace OwnerRevenueTrial { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif
#ifdef MADDEN_OWNER_CASH_TRIAL
namespace OwnerCashTrial { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif
#ifdef MADDEN_FRANCHISE_SIM_TRACE
namespace FranchiseSimTrace { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif
namespace Kickoff { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
namespace Touchbacks { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
namespace Overtime { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#ifdef MADDEN_FRANCHISE_CANDIDATE
namespace Franchise { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
#endif

#ifdef MADDEN_DEPTH_CHART_RELEASE
Gameplay::ModuleResult FranchiseDepthChartTick(const Gameplay::ModuleContext&);
#endif

#ifdef MADDEN_STARTUP_VIDEO_SKIP
Gameplay::ModuleResult StartupVideosTick(const Gameplay::ModuleContext&);
#endif

#ifdef MADDEN_EDIT_PLAYER_PRODUCTION
Gameplay::ModuleResult LabelTraceTick(const Gameplay::ModuleContext&);
#endif

Gameplay::ModuleSummary Gameplay::TickModules(ModuleEntry* modules,std::size_t count,const ModuleContext& context) {
    ModuleSummary summary;
    for (std::size_t i=0;i<count;++i) {
        auto& module=modules[i];
        if (context.liveReload || module.last==ModuleStatus::NotRun || module.last==ModuleStatus::Pending) {
            const auto result=module.tick(context);
            if (result.status!=module.last) ReportStatus(module.id,result);
            module.last=result.status;
        }
        summary.pending |= module.last==ModuleStatus::Pending;
        summary.failed |= module.last==ModuleStatus::Failed || module.last==ModuleStatus::Unsupported;
    }
    return summary;
}

Gameplay::ModuleSummary Gameplay::TickRegisteredModules(const ModuleContext& context) {
    // Explicit registration avoids static constructors and makes order visible.
    static ModuleEntry modules[]={
    #ifdef MADDEN_IR_CAP_GUARD
        {L"injury-cap-guard",InjuryCapGuard::Tick},
    #endif

#ifdef MADDEN_ROOKIE_SCALE_TRIAL
        {L"franchise-rookie-scale-test",RookieScaleTrial::Tick},
#endif
#ifdef MADDEN_SIM_PACE_TRIAL
        {L"franchise-sim-pace-trial",SimPaceTrial::Tick},
#endif
#ifdef MADDEN_SIM_PASS_TRIAL
        {L"franchise-sim-pass-trial",SimPassingTrial::Tick},
#endif
#ifdef MADDEN_SIM_EFFICIENCY_TRIAL
        {L"franchise-sim-efficiency-trial",SimEfficiencyTrial::Tick},
#endif
#ifdef MADDEN_SIM_KICKING_TRIAL
        {L"franchise-sim-kicking-trial",SimKickingTrial::Tick},
#endif
#ifdef MADDEN_SIM_DECISION_TRIAL
        {L"franchise-sim-decision-trial",SimDecisionTrial::Tick},
#endif
#ifdef MADDEN_COACH_PERSONALITY_TRIAL
        {L"franchise-coach-personality-trial",CoachPersonalityTrial::Tick},
#endif
#ifdef MADDEN_SIM_THIRD_DOWN_TRIAL
        {L"franchise-sim-third-down-trial",SimThirdDownTrial::Tick},
#endif
#ifdef MADDEN_SIM_DOWN_PASS_TRIAL
        {L"franchise-sim-down-pass-trial",SimDownPassTrial::Tick},
#endif
#ifdef MADDEN_FULLBACK_UI_TRIAL
        {L"fullback-ui-test",FullbackUiTrial::Tick},
#endif
#ifdef MADDEN_NO_FULLBACK_DRAFT_TRIAL
        {L"fullback-draft-test",FullbackRemovalDraftTick},
        {L"fullback-pro-bowl-test",FullbackRemovalProBowlTick},
#endif
#ifdef MADDEN_PROGRESSION_WEEK_RECOVERY
        {L"progression-week-recovery-test",ProgressionWeekRecovery::Tick},
#endif
#ifdef MADDEN_REPLACEMENT_PROGRESSION_TRIAL
        {L"replacement-progression",ReplacementTick},
#endif
#ifdef MADDEN_KICKOFF_PERSONNEL_TRIAL
        {L"kickoff-personnel-test",KickoffPersonnelTrial::Tick},
#endif
#ifdef MADDEN_SIM_PLAYER_ALLOCATION_TRIAL
        {L"franchise-sim-player-allocation-trial",SimAllocationTrial::Tick},
#endif
#ifdef MADDEN_EDIT_PLAYER_PRODUCTION
        {L"franchise-edit-player",LabelTraceTick},
#endif
#ifdef MADDEN_TENDENCY_TRIAL
        {L"franchise-tendency",TendencyTrial::Tick},
#endif
#ifdef MADDEN_STARTUP_VIDEO_SKIP
        {L"startup-videos",StartupVideosTick},
#endif
#ifdef MADDEN_FRANCHISE_SIM_TRACE
        {L"franchise-sim-trace",FranchiseSimTrace::Tick},
#endif
        {L"kickoff-touchback",Touchbacks::Tick},
        {L"kickoff-tee",Kickoff::Tick},
        {L"overtime",Overtime::Tick},
#ifdef MADDEN_OWNER_CASH_TRIAL
        {L"owner-cash-trial",OwnerCashTrial::Tick},
#endif
#ifdef MADDEN_OWNER_REVENUE_TRIAL
        {L"owner-revenue-trial",OwnerRevenueTrial::Tick},
#endif
#if defined(MADDEN_VET_ALL_CURVE_TRIAL)
        {L"vet-all-curve-trial",QbAskCurveTrial::Tick},
#elif defined(MADDEN_QB_CURVE_TRIAL)
        {L"qb-ask-curve-trial",QbAskCurveTrial::Tick},
#endif
#ifdef MADDEN_FRANCHISE_CANDIDATE
        {L"franchise-2026",Franchise::Tick},
#endif
#ifdef MADDEN_FRANCHISE_HISTORY
        {L"franchise-history",FranchiseHistory::Tick},
#endif
#ifdef MADDEN_DEPTH_CHART_RELEASE
        {L"franchise-depth-chart",FranchiseDepthChartTick},
#ifdef MADDEN_TEAM_RATING_TRIAL
        {L"team-rating-trial",TeamRatingTrial::Tick},
#endif
#endif
    };
    return TickModules(modules,_countof(modules),context);
}
