#include "PlayCallCache.h"
#include <cassert>
struct Slot { unsigned stock=0; std::uint64_t lastUse=0; };
int main() {
    Slot slots[8]{};
    for (unsigned i=0;i<8;++i) {
        assert(PlayCallCache::Victim(slots)==i);
        slots[i]={i+1,i+1};
    }
    // Keep an older texture recently used by an on-screen glyph.
    slots[0].lastUse=9;
    for (unsigned id=9;id<=32;++id) {
        const auto slot=PlayCallCache::Victim(slots);
        assert(slot!=0);
        slots[slot]={id,id+1};
        slots[0].lastUse=id+2;
    }
    assert(slots[0].stock==1); // more than eight loads cannot exhaust the cache
    slots[5]={};
    assert(PlayCallCache::Victim(slots)==5);
}
