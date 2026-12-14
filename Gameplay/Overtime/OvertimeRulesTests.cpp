#include "OvertimeRules.h"
#include "PossessionRules.h"
#include <cassert>
#include <initializer_list>

using namespace Overtime;
static_assert(RegularPeriodSeconds(60)==60);
static_assert(RegularPeriodSeconds(300)==300);
static_assert(RegularPeriodSeconds(599)==599);
static_assert(RegularPeriodSeconds(600)==600);
static_assert(RegularPeriodSeconds(660)==600);
static_assert(RegularPeriodSeconds(900)==600);
int main() {
    PossessionRules trial;
    trial.Begin(0);
    assert(!trial.Observe(2,0,0,0)); // the final Q4 down still present
    assert(trial.opening==PossessionRules::None);
    assert(!trial.Observe(0,0,0,0));
    assert(!trial.Observe(0,1,0,0));
    assert(!trial.Observe(0,0,0,0));
    assert(!trial.Observe(1,1,0,0)); // CPU takes its first snap
    assert(trial.opening==1);
    assert(trial.Observe(6,1,0,6));
    assert(trial.Observe(0,1,0,7));
    assert(trial.Observe(0,0,0,7));
    assert(trial.Observe(1,0,0,7)); // observed premature ending: must continue
    assert(trial.Observe(2,0,0,7));
    assert(trial.Observe(6,0,6,7)); // reply TD needs its try
    assert(!trial.Observe(0,0,7,7)); // tying try: stock sudden death

    trial.Begin(14);
    assert(!trial.Observe(0,1,14,14));
    assert(!trial.Observe(1,0,14,14));
    assert(trial.Observe(6,0,20,14));
    assert(trial.Observe(0,0,21,14));
    assert(trial.Observe(0,1,21,14));
    assert(!trial.Observe(1,0,21,14)); // kicking team awarded first down

    trial.Begin(0);
    assert(!trial.Observe(0,0,0,0));
    assert(!trial.Observe(1,1,0,0));
    assert(!trial.Observe(1,0,0,0)); // opening drive scoreless
    assert(!trial.Observe(6,1,0,6)); // never rearm

    trial.Begin(0);
    assert(!trial.Observe(0,0,0,0));
    assert(!trial.Observe(1,0,0,0));
    assert(trial.Observe(0,0,3,0)); // opening field goal routes to kick
    assert(trial.Observe(1,1,3,0));
    assert(!trial.Observe(6,1,3,6)); // reply TD wins without try

    trial.Begin(0);
    assert(!trial.Observe(0,0,0,0));
    assert(!trial.Observe(1,0,0,0));
    assert(trial.Observe(6,0,6,0));
    assert(trial.Observe(0,0,7,0));
    assert(trial.Observe(1,1,7,0));
    assert(trial.Observe(6,1,7,6));
    assert(!trial.Observe(0,1,7,6)); // failed reply try
    // Reproduce the live 0-7 reply loss through a settled turnover.
    trial.Begin(0);
    assert(!trial.Observe(0,1,0,0));
    assert(!trial.Observe(1,1,0,0));
    assert(trial.Observe(6,1,0,6));
    assert(trial.Observe(0,1,0,7));
    assert(trial.Observe(1,0,0,7));
    assert(trial.Observe(4,0,0,7));
    assert(!trial.Observe(1,1,0,7));
    assert(!trial.Observe(2,1,0,7));

    const auto open=Mask(Side::Home), reply=Mask(Side::Away);
    State s{Mode::Regular,Side::Home};
    assert(PeriodSeconds(Mode::Regular)==600 && PeriodSeconds(Mode::Postseason)==900);
    assert(Apply(s,{1,6,0,Score::Touchdown,Side::Home})==Decision::Try);
    assert(Apply(s,{1,6,0,Score::Touchdown,Side::Home})==Decision::Try);
    assert(Apply(s,{2,7,0,Score::Try,Side::Home})==Decision::Kickoff);
    assert(Apply(s,{3,7,6,Score::Touchdown,Side::Away})==Decision::Try);
    assert(Apply(s,{4,7,7,Score::Try,Side::Away})==Decision::Kickoff);
    assert(s.phase==Phase::SuddenDeath);
    assert(Apply(s,{5,10,7,Score::FieldGoal,Side::Home})==Decision::Finish);

    s={Mode::Regular,Side::Home};
    assert(Apply(s,{1,3,0,Score::FieldGoal,Side::Home})==Decision::Kickoff);
    assert(Apply(s,{2,3,0,Score::None,Side::None,reply,false,false,true})==Decision::Continue);
    assert(s.phase==Phase::Reply && s.ended==open);
    assert(Apply(s,{3,3,0,Score::None,Side::None,reply})==Decision::Finish);

    s={Mode::Regular,Side::Home};
    assert(Apply(s,{1,3,0,Score::FieldGoal,Side::Home})==Decision::Kickoff);
    assert(Apply(s,{2,3,6,Score::Touchdown,Side::Away})==Decision::Finish);

    s={Mode::Regular,Side::Home};
    assert(Apply(s,{1,0,2,Score::Safety,Side::Away})==Decision::Finish);
    s={Mode::Regular,Side::Home};
    assert(Apply(s,{1,0,0,Score::None,Side::None,open})==Decision::Continue);
    assert(s.phase==Phase::SuddenDeath);
    assert(Apply(s,{2,0,3,Score::FieldGoal,Side::Away})==Decision::Finish);

    s={Mode::Regular,Side::Away};
    assert(Apply(s,{1,0,3,Score::FieldGoal,Side::Away})==Decision::Kickoff);
    assert(Apply(s,{2,0,3,Score::None,Side::None,0,true})==Decision::Finish);
    s={Mode::Postseason,Side::Away};
    assert(Apply(s,{1,0,3,Score::FieldGoal,Side::Away})==Decision::Kickoff);
    assert(Apply(s,{2,0,3,Score::None,Side::None,0,true})==Decision::NextPeriod);
    assert(s.phase==Phase::Reply && s.ended==reply);
    assert(Apply(s,{3,3,3,Score::FieldGoal,Side::Home})==Decision::Kickoff);
    assert(s.phase==Phase::SuddenDeath);

    s={Mode::Regular,Side::Home};
    assert(Apply(s,{1,6,0,Score::Touchdown,Side::Home,0,true})==Decision::Finish);
    s={Mode::Regular,Side::Home};
    assert(Apply(s,{1,0,0,Score::None,Side::None,0,true,true})==Decision::Continue);
    assert(Apply(s,{2,0,0,Score::None,Side::None,0,true})==Decision::Finish);
    // Reply try can win, tie (above), or lose; a replay keeps it pending.
    for (unsigned away : {6u, 8u}) {
        s={Mode::Regular,Side::Home};
        assert(Apply(s,{1,6,0,Score::Touchdown,Side::Home})==Decision::Try);
        assert(Apply(s,{2,7,0,Score::Try,Side::Home})==Decision::Kickoff);
        assert(Apply(s,{3,7,6,Score::Touchdown,Side::Away})==Decision::Try);
        assert(Apply(s,{4,7,6,Score::None,Side::None,0,false,false,true})==Decision::Continue);
        assert(s.pendingTry==Side::Away);
        assert(Apply(s,{5,7,away,Score::Try,Side::Away})==Decision::Finish);
    }
    s={Mode::Regular,Side::Home};
    assert(Apply(s,{1,3,0,Score::FieldGoal,Side::Home})==Decision::Kickoff);
    // On an ensuing legal kick recovery, the receiving opportunity has ended.
    assert(Apply(s,{2,3,0,Score::None,Side::None,reply})==Decision::Finish);
    s={Mode::Regular,Side::None};
    assert(Apply(s,{1,6,0,Score::Touchdown,Side::Home})==Decision::Stock);
}
