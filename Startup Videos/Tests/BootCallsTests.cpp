#include "../Source/BootCalls.h"
#include <array>
#include <cstdio>
using namespace StartupVideos;
int main() {
    std::array<unsigned char,Span> baseline{};
    baseline.fill(0xcc);
    std::memcpy(baseline.data(),FirstExpected,sizeof FirstExpected);
    std::memcpy(baseline.data()+Second-First,SecondExpected,sizeof SecondExpected);
    for(unsigned offset: {CallOffset,Second-First+CallOffset,0u,Span-1}) {
        auto corrupt=baseline;
        corrupt[offset]^=1;
        const auto before=corrupt;
        if(SkipCalls(corrupt.data()) || corrupt!=before) return 1;
    }
    auto patched=baseline;
    if(!SkipCalls(patched.data())) return 2;
    for(unsigned i=0;i<Span;++i){
        const bool target=(i>=CallOffset && i<CallOffset+CallSize) ||
            (i>=Second-First+CallOffset && i<Second-First+CallOffset+CallSize);
        if(patched[i]!=(target?0x90:baseline[i]))return 3;
    }
    std::puts("PASS: exact movie call patches; mismatches and surrounding boot code preserved.");
}
