#include "../Source/EditSession.h"
#include <cstdio>
#include <initializer_list>

using namespace FranchiseEdit;
constexpr PlayerContext sample{0x1000,0x2000,7,4,true,true,true};
constexpr bool SameFromBoth() {
    for (const auto source : {Source::TopRow,Source::ContextMenu}) {
        EditSession session;
        if (!session.Open(sample,source) || session.EntryPoint()!=source ||
            !session.OpenOnSamePlayer(sample) || session.Open(sample,source) ||
            session.Done(sample,Policy::CancelOnly) || session.OpenOnSamePlayer(sample))
            return false;
    }
    return true;
}
constexpr bool DenyChangedContext() {
    EditSession s;
    auto p=sample;
    for (int change=0;change<7;++change) {
        p=sample;
        switch(change){
            case 0: ++p.activeFranchise; break;
            case 1: ++p.activePlayerTable; break;
            case 2: ++p.playerId; break;
            case 3: ++p.teamId; break;
            case 4: p.canEditSelectedTeam=false; break;
            case 5: p.validPlayer=false; break;
            case 6: p.isFranchise=false; break;
        }
        if(!s.Open(sample,Source::TopRow) || s.OpenOnSamePlayer(p) ||
            s.Done(p,Policy::CommitAfterValidation))
            return false;
    }
    return true;
}
constexpr bool RejectNoSelectionAndCancel() {
    EditSession s;
    if(s.Open({},Source::ContextMenu)) return false;
    if(!s.Open(sample,Source::TopRow)) return false;
    s.Cancel();
    return !s.Done(sample,Policy::CommitAfterValidation);
}
static_assert(SameFromBoth());
static_assert(DenyChangedContext());
static_assert(RejectNoSelectionAndCancel());
int main(){
    std::puts("Both menu paths share one guarded edit session; cancel-only and changed-context tests passed.");
    return 0;
}
