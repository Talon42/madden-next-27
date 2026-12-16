#pragma once
#include <cstdint>

namespace FranchiseEdit {
enum class Source { TopRow, ContextMenu };
enum class Policy { CancelOnly, CommitAfterValidation };
struct PlayerContext {
    std::uintptr_t activeFranchise;
    std::uintptr_t activePlayerTable;
    std::uint32_t playerId;
    std::uint32_t teamId;
    bool isFranchise;
    bool canEditSelectedTeam;
    bool validPlayer;
};

constexpr bool Eligible(const PlayerContext& p) {
    return p.isFranchise && p.canEditSelectedTeam && p.validPlayer &&
        p.activeFranchise != 0 && p.activePlayerTable != 0;
}
constexpr bool SameSelectedPlayer(const PlayerContext& a,const PlayerContext& b) {
    return Eligible(a) && Eligible(b) &&
        a.activeFranchise == b.activeFranchise &&
        a.activePlayerTable == b.activePlayerTable &&
        a.playerId == b.playerId && a.teamId == b.teamId;
}

class EditSession {
    PlayerContext selected_{};
    Source source_{};
    bool active_ = false;

public:
    constexpr bool Open(const PlayerContext& p,Source source) {
        if (active_ || !Eligible(p)) return false;
        selected_ = p;
        source_ = source;
        active_ = true;
        return true;
    }
    constexpr bool OpenOnSamePlayer(const PlayerContext& current) const {
        return active_ && SameSelectedPlayer(selected_,current);
    }
    constexpr bool Done(const PlayerContext& current,Policy policy) {
        const bool accepted = policy == Policy::CommitAfterValidation && OpenOnSamePlayer(current);
        Cancel();
        return accepted;
    }
    constexpr void Cancel() {
        active_ = false;
        selected_ = {};
    }
    constexpr Source EntryPoint() const { return source_; }
};
}
