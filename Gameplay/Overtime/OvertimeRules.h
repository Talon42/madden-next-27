#pragma once
#include <cstdint>

namespace Overtime {
enum class Mode { Regular, Postseason };
enum class Side { Home, Away, None };
enum class Score { None, FieldGoal, Touchdown, Safety, Try };
enum class Phase { Opening, Reply, SuddenDeath, Final };
enum class Decision { Stock, Continue, Try, Kickoff, NextPeriod, Finish };
constexpr Side Other(Side s) { return s==Side::Home?Side::Away:Side::Home; }
constexpr unsigned PeriodSeconds(Mode mode) { return mode==Mode::Regular?600:900; }
constexpr unsigned RegularPeriodSeconds(unsigned configuredQuarterSeconds) {
    return configuredQuarterSeconds<PeriodSeconds(Mode::Regular)
        ? configuredQuarterSeconds : PeriodSeconds(Mode::Regular);
}

// The engine adapter must supply a settled, legally enforced play, never a
// provisional score or a frame-level possession guess. endMask denotes the
// ends of each initial opportunity, including qualified kicks and turnovers.
constexpr unsigned Mask(Side s) { return s==Side::Home?1u:s==Side::Away?2u:0u; }
struct Event {
    std::uint32_t sequence;
    unsigned home, away;
    Score score=Score::None;
    Side scorer=Side::None;
    unsigned endMask=0;
    bool periodExpired=false;
    bool extendDown=false;
    bool nullified=false;
};

struct State {
    Mode mode;
    Side openingReceiver;
    Phase phase=Phase::Opening;
    Side pendingTry=Side::None;
    unsigned ended=0;
    std::uint32_t sequence=0;
    Decision decision=Decision::Stock;
};

inline Decision Apply(State& s,const Event& e) {
    if (s.openingReceiver==Side::None || !e.sequence) return Decision::Stock;
    if (e.sequence<=s.sequence || s.phase==Phase::Final) return s.decision;
    s.sequence=e.sequence;
    const auto emit=[&](Decision d){return s.decision=d;};
    const auto finish=[&](){s.phase=Phase::Final; s.pendingTry=Side::None; return emit(Decision::Finish);};
    const auto carry=[&](Decision normal) {
        if (!e.periodExpired || e.extendDown) return emit(normal);
        return s.mode==Mode::Regular?finish():emit(Decision::NextPeriod);
    };
    const auto opening=s.openingReceiver;
    const auto reply=Other(opening);
    if (e.nullified || e.extendDown) return emit(Decision::Continue);
    const bool tied=e.home==e.away;
    const auto difference=e.home>e.away?e.home-e.away:e.away-e.home;
    const Side leader=tied?Side::None:(e.home>e.away?Side::Home:Side::Away);

    if (s.pendingTry!=Side::None) {
        if (e.score!=Score::Try) return emit(Decision::Try);
        s.pendingTry=Side::None;
        if (s.ended==3u && !tied) return finish();
        if (s.ended==3u) s.phase=Phase::SuddenDeath;
        return carry(Decision::Kickoff);
    }

    if (s.phase==Phase::Opening && e.score==Score::Safety && e.scorer==reply) return finish();
    s.ended|=e.endMask & 3u;
    if (e.score==Score::FieldGoal || e.score==Score::Touchdown) s.ended|=Mask(e.scorer);
    if (s.phase==Phase::SuddenDeath) return tied?carry(Decision::Continue):finish();
    // If the opening receiver never scores, any score by the opponent wins.
    if (s.phase==Phase::Opening && leader==reply && e.score!=Score::None) return finish();

    if (s.ended==3u) {
        // The reply touchdown can lead outright (no try), tie, or leave an
        // attainable one- or two-point deficit. Keep the try only if needed.
        if (e.score==Score::Touchdown && e.scorer==reply &&
            (tied || (leader!=reply && difference<=2))) {
            s.pendingTry=reply;
            return emit(Decision::Try);
        }
        if (!tied) return finish();
        s.phase=Phase::SuddenDeath;
        return carry(e.score==Score::FieldGoal?Decision::Kickoff:Decision::Continue);
    }

    if (s.phase==Phase::Opening && (s.ended & Mask(opening))) {
        s.phase=tied?Phase::SuddenDeath:Phase::Reply;
        if (e.score==Score::Touchdown && e.scorer==opening &&
            !(e.periodExpired && s.mode==Mode::Regular)) {
            s.pendingTry=opening;
            return emit(Decision::Try);
        }
        if (e.score==Score::FieldGoal) return carry(Decision::Kickoff);
    }
    return carry(Decision::Continue);
}
}
