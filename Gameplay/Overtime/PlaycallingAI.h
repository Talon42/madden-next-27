#pragma once
#include "PossessionRules.h"

namespace Overtime {
// Patch 6 offensive decision record, not live game state. In Q5 the
// three clock fields are copied from the same source by the native builder.
struct PlayContext {
    short teamData[2], margin, down, distance, toGoal, quarter;
    short seconds, halfSeconds, gameSeconds;
};
static_assert(sizeof(PlayContext)==20);

enum class PlayPolicy { Native, OpeningTouchdown, WinningKick, TyingKick, MustGo };

inline PlayPolicy AdjustPlayCall(const PossessionRules& rules, unsigned offense,
                                unsigned down, unsigned seconds,
                                unsigned home, unsigned away, PlayContext& call) {
    if (offense>=2 || rules.opening>=2 || call.quarter!=5 ||
        down<1 || down>4 || call.down!=static_cast<int>(down) ||
        !seconds || seconds>600 || call.seconds!=static_cast<int>(seconds) ||
        call.distance<0 || call.distance>99 || call.toGoal<1 || call.toGoal>99)
        return PlayPolicy::Native;
    // Match the native record against the live scoreboard before editing.
    const int margin=offense==0 ? int(home)-int(away) : int(away)-int(home);
    if (call.margin!=margin) return PlayPolicy::Native;

    auto touchdownFirst=[&]() {
        // Take the available kick with time nearly gone, or if this is not
        // a short conversion in field-goal territory. Keep native range checks.
        if (seconds<=15 || (down==4 && (call.distance>=7 || call.toGoal>35))) return;
        if (down==4) call.down=3;
        call.quarter=4;
    };
    if (rules.stage==PossessionRules::Stage::OpeningDrive &&
        offense==rules.opening && home==rules.entryScore && away==rules.entryScore) {
        // Opening drive: don't force a fourth-down conversion. Preserve
        // native kick-range decisions on fourth, and favor offense before it.
        if (down==4) return PlayPolicy::Native;
        call.quarter=4;
        if (seconds<60 && call.halfSeconds==call.seconds && call.gameSeconds==call.seconds)
            call.seconds=call.halfSeconds=call.gameSeconds=60;
        return PlayPolicy::OpeningTouchdown;
    }
    if (rules.stage!=PossessionRules::Stage::ReplyDrive || offense==rules.opening ||
        (offense==0?home:away)!=rules.entryScore)
        return PlayPolicy::Native;
    if (margin==-1 || margin==-2) return PlayPolicy::WinningKick;
    if (margin==-3) {
        touchdownFirst();
        return PlayPolicy::TyingKick;
    }
    if (margin>=-8 && margin<=-4) {
        // Scrimmage context with no last-play kick situation. No field-position
        // or distance threshold. Preserve both, along with the true deficit.
        if (call.halfSeconds!=call.seconds || call.gameSeconds!=call.seconds)
            return PlayPolicy::Native;
        if (down==4) call.down=3;
        call.quarter=4;
        if (seconds<60) call.seconds=call.halfSeconds=call.gameSeconds=60;
        return PlayPolicy::MustGo;
    }
    return PlayPolicy::Native;
}
}
