#pragma once
#include <cstddef>

namespace FullbackUi {
constexpr unsigned Fullback=2;
constexpr unsigned OldDepthCount=26;
constexpr unsigned NativePosition(unsigned displayed,unsigned removed=Fullback) {
    return displayed < removed ? displayed : displayed+1;
}
constexpr unsigned DisplayedPosition(unsigned native) {
    return native==Fullback ? 1 : native>Fullback ? native-1 : native;
}
inline unsigned CompactEditor(unsigned* map,unsigned count) {
    if(count==0 || count>21) return count;
    unsigned seen=0, which=count;
    for(unsigned i=0;i<count;++i) {
        const auto value=map[i];
        if(value>20 || (seen&(1u<<value))) return count;
        seen|=1u<<value;
        if(value==Fullback) which=i;
    }
    // One-entry legacy fallback is intentionally intact, not a zero-row picker.
    if(which==count || count==1) return count;
    for(unsigned j=which;j+1<count;++j) map[j]=map[j+1];
    return count-1;
}
}

