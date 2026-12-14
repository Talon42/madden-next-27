#pragma once
namespace Overtime {

// Patch 6 adapter for observed stock states. It does not replace
// finalized-play events (penalty/replay and same-play turnovers are unverified).
struct PossessionRules {
    static constexpr unsigned None=2;
    enum class Stage { OpeningKick, OpeningDrive, ReplyKick, ReplyDrive, ReplyTry, Stock };
    Stage stage=Stage::Stock;
    unsigned opening=None, entryScore=0;
    unsigned replyTouchdownScore=0;
    bool sawKickoff=false;
    void Begin(unsigned tiedScore) { *this={}; entryScore=tiedScore; stage=Stage::OpeningKick; }
    bool Stop() { stage=Stage::Stock; return false; }

    bool Observe(unsigned down,unsigned possession,unsigned score0,unsigned score1) {
        if (stage==Stage::Stock) return false;
        const bool first=down==1 && possession<None;
        const bool tiedAtEntry=score0==entryScore && score1==entryScore;
        if (stage==Stage::OpeningKick) {
            // Q5 initially carries the final Q4 down; do not use it.
            if (!tiedAtEntry) return Stop();
            if (down==0) sawKickoff=true;
            if (sawKickoff && first) {opening=possession; stage=Stage::OpeningDrive;}
            return false;
        }

        const auto openingScore=opening==0?score0:score1;
        const auto replyScore=opening==0?score1:score0;
        if (openingScore<entryScore || replyScore<entryScore) return Stop();

        if (stage==Stage::OpeningDrive) {
            if (first && possession!=opening) return Stop(); // scoreless opening drive
            if (replyScore!=entryScore) return Stop();       // opening defensive score
            const auto delta=openingScore-entryScore;
            if (!delta) return false;
            if (possession!=opening || (delta!=3 && !(delta==6 && down==6))) return Stop();
            stage=Stage::ReplyKick;
            sawKickoff=(down==0);
            return true;
        }
        if (stage==Stage::ReplyKick) {
            if (down==0) sawKickoff=true; // ignore in-flight possession changes
            if (!sawKickoff || !first) return true;
            if (possession==opening) return Stop(); // first down awarded to kicking team
            stage=Stage::ReplyDrive;
            return true; // clean return or touchback: reply starts here
        }
        if (stage==Stage::ReplyTry) {
            // A missed try can leave the score unchanged. The ensuing kick mode
            // is the observed boundary where the try is no longer pending.
            if (down==0 || replyScore!=replyTouchdownScore) return Stop();
            return true;
        }
        if (replyScore>openingScore) return Stop();
        if (down==6 && replyScore-entryScore==6 &&
            openingScore-replyScore<=2 && possession!=opening) {
            replyTouchdownScore=replyScore;
            stage=Stage::ReplyTry;
            return true;
        }
        if (replyScore!=entryScore) return Stop(); // reply FG or stock sudden death
        if (first && possession==opening) return Stop();
        return true;
    }
};
}
