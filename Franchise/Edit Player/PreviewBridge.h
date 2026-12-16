#pragma once
#include "EditSession.h"

namespace FranchiseEdit {
// The native adapter must bind its no-commit barrier BEFORE invoking the
// editor. Closing through the stock cancel path must retain that barrier.
struct PreviewHost {
    virtual ~PreviewHost() = default;
    virtual PlayerContext CurrentSelection() const = 0;
    virtual bool EnterWithoutCommit(const PlayerContext&) = 0;
    virtual void ExitWithoutCommit() = 0;
};

class PreviewBridge {
    PreviewHost& host_;
    EditSession session_;
    bool active_ = false;
public:
    explicit PreviewBridge(PreviewHost& host):host_(host) {}
    PreviewBridge(const PreviewBridge&) = delete;
    PreviewBridge& operator=(const PreviewBridge&) = delete;
    ~PreviewBridge() { Cancel(); }
    bool Open(Source source) {
        const auto selection=host_.CurrentSelection();
        if(!session_.Open(selection,source)) return false;
        // A failed native entry may still have opened/allocated a scene.
        active_=true;
        if(host_.EnterWithoutCommit(selection) &&
           session_.OpenOnSamePlayer(host_.CurrentSelection()))
            return true;
        Cancel();
        return false;
    }
    void Cancel() {
        if(!active_) return;
        active_=false;
        session_.Cancel();
        host_.ExitWithoutCommit();
    }
};
}
