#include "../Source/PreviewBridge.h"
using namespace FranchiseEdit;

struct FakeHost final : PreviewHost {
    PlayerContext p{1,2,3,4,true,true,true};
    bool abandon=false, change=false;
    int enters=0, exits=0;
    PlayerContext CurrentSelection() const override { return p; }
    bool EnterWithoutCommit(const PlayerContext& selected) override {
        if(!SameSelectedPlayer(p,selected)) return false;
        ++enters;
        if(change) ++p.playerId;
        return !abandon;
    }
    void ExitWithoutCommit() override { ++exits; }
};

int main() {
    FakeHost host;
    {
        PreviewBridge bridge(host);
        if(!bridge.Open(Source::ContextMenu)) return 1;
        if(bridge.Open(Source::TopRow) || host.enters!=1) return 2;
        bridge.Cancel();
        bridge.Cancel();
        if(host.exits!=1 || !bridge.Open(Source::TopRow)) return 3;
    }
    if(host.enters!=2 || host.exits!=2) return 4;
    PreviewBridge bridge(host);
    host.change=true;
    if(bridge.Open(Source::TopRow) || host.exits!=3) return 5;
    host.change=false;
    host.abandon=true;
    if(bridge.Open(Source::ContextMenu) || host.exits!=4) return 6;
    host.p.isFranchise=false;
    if(bridge.Open(Source::TopRow) || host.enters!=4 || host.exits!=4) return 7;
}
