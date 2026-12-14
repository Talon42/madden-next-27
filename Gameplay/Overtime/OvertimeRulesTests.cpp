#include "OvertimeRules.h"
#include "PlaycallingAI.h"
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
    for (unsigned team : {0u,1u}) {
        PossessionRules rules;
        rules.Begin(0);
        auto check=[&](int down,int yards,int goal,int seconds,int expected) {
            PlayContext c{{},0,short(down),short(yards),short(goal),5,short(seconds),short(seconds),short(seconds)};
            AdjustPlayCall(rules,team,down,seconds,0,0,c);
            const bool changed=c.quarter!=5;
            assert(changed==(expected!=0));
            assert(c.down==(expected?expected:down) && c.quarter==(expected?4:5));
            assert(c.distance==yards && c.seconds==(expected && seconds<60?60:seconds) && c.toGoal==goal);
        };
        check(1,10,30,200,0);
        rules.Observe(0,team,0,0);
        rules.Observe(1,team,0,0);
        for(int d : {1,2,3}) check(d,10,28,200,d);
        check(4,6,35,16,0);
        check(3,1,4,1,3);
        check(4,1,4,200,0);
        check(4,7,35,16,0);
        check(4,2,36,90,0);
        check(4,1,4,15,0);
        check(6,1,2,60,0);
        auto reply=rules;
        reply.Observe(0,team,team?0:3,team?3:0);
        assert(reply.stage==PossessionRules::Stage::ReplyKick);
        rules.Observe(1,1-team,0,0);
        check(1,10,25,240,0);
        rules=reply;
        check(1,10,25,240,0);
    }
    // Compare the full reply policy across both orientations, down, clock,
    // distance and field position. The live game state never gets edited.
    for (unsigned replyTeam : {0u,1u}) {
        for (int deficit : {1,2,3,4,5,6,7,8,9}) {
            PossessionRules rules;
            rules.opening=1-replyTeam;
            rules.stage=PossessionRules::Stage::ReplyDrive;
            rules.entryScore=14;
            const unsigned h=14+(replyTeam==1?deficit:0), a=14+(replyTeam==0?deficit:0);
            for (int down : {1,2,3,4}) for (int yards : {1,6,7,30,99})
            for (int goal : {4,35,36,99}) for (int time : {1,15,16,59,60,300,600}) {
                PlayContext c{{},short(-deficit),short(down),short(yards),short(goal),5,
                              short(time),short(time),short(time)};
                const auto call=AdjustPlayCall(rules,replyTeam,down,time,h,a,c);
                const bool mustGo=deficit>=4 && deficit<=8;
                const bool favorsTD=mustGo || (deficit==3 && time>15 &&
                                                (down!=4 || (yards<=6 && goal<=35)));
                assert(call==(mustGo?PlayPolicy::MustGo:
                             deficit<3?PlayPolicy::WinningKick:
                             deficit==3?PlayPolicy::TyingKick:PlayPolicy::Native));
                assert(c.down==(favorsTD && down==4?3:down));
                assert(c.quarter==(favorsTD?4:5));
                assert(c.distance==yards && c.toGoal==goal && c.margin==-deficit);
                assert(c.seconds==(mustGo && time<60?60:time));
                assert(c.halfSeconds==c.seconds && c.gameSeconds==c.seconds);
            }
        }
    }
    PossessionRules replyRules;
    replyRules.opening=0; replyRules.stage=PossessionRules::Stage::ReplyDrive;
    PlayContext edge{{},-7,4,30,90,5,1,1,1};
    auto checkNative=[&](unsigned offense,unsigned time,unsigned h,unsigned a) {
        auto c=edge;
        assert(AdjustPlayCall(replyRules,offense,4,time,h,a,c)==PlayPolicy::Native);
        assert(c.down==edge.down && c.quarter==edge.quarter && c.seconds==edge.seconds);
    };
    checkNative(0,1,0,7); // wrong offense / possession already turned over
    checkNative(1,1,3,0); // stale score record
    checkNative(1,0,7,0); // expired OT
    edge.gameSeconds=2;
    checkNative(1,1,7,0); // unexpected decision-record shape
    edge.gameSeconds=1;
    edge.quarter=4;
    checkNative(1,1,7,0); // regulation
    edge.quarter=5;
    replyRules.stage=PossessionRules::Stage::ReplyKick;
    checkNative(1,1,7,0); // kickoff unresolved
    replyRules.stage=PossessionRules::Stage::Stock;
    edge.margin=0;
    checkNative(1,1,7,7); // tied in sudden death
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
