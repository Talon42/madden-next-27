#pragma once
#include <cstdint>

namespace RookieScale {
struct Anchor { unsigned pick, apyPpm, bonusPpm; };
struct Deal { unsigned total, bonus; };
constexpr unsigned kTerm=4, kSlots=224;
// APY checkpoints are 2026 cohort medians, in parts per million of cap.
// Bonus checkpoints use the pooled signing-bonus reconstruction. The final
// two bonus points taper the sparse late-round data; they are model values.
constexpr Anchor kAnchors[]={
    {1,47535,115185},{3,43226,103739},{8,26969,64564},
    {15,19134,39201},{26,15901,30440},{48,8459,11517},
    {80,5780,4636},{112,4574,3390},{144,4039,1457},
    {176,3862,834},{208,3747,390},{224,3700,300}
};
constexpr unsigned Between(unsigned a,unsigned b,unsigned d,unsigned w){
    return (a*(d-w)+b*w+d/2)/d;
}
constexpr Deal Price(unsigned pick,std::uint32_t cap,unsigned unit) {
    if(pick<1 || pick>kSlots || cap<100000000 || cap>2147483647u || unit!=10000)
        return {};
    unsigned apy=kAnchors[0].apyPpm, bonus=kAnchors[0].bonusPpm;
    for(unsigned i=1;i<sizeof(kAnchors)/sizeof(*kAnchors);++i){
        const auto x=kAnchors[i-1],y=kAnchors[i];
        if(pick<=y.pick){
            apy=Between(x.apyPpm,y.apyPpm,y.pick-x.pick,pick-x.pick);
            bonus=Between(x.bonusPpm,y.bonusPpm,y.pick-x.pick,pick-x.pick);
            break;
        }
    }
    const std::uint64_t div=1000000ull*unit;
    // Round bonus in equal annual units so the whole amount is allocatable.
    const auto b=static_cast<unsigned>((std::uint64_t(cap)*bonus+2*div)/(4*div))*4;
    const auto t=static_cast<unsigned>((std::uint64_t(cap)*apy*4+div/2)/div);
    return b<=t && t<262144 && b<131072 ? Deal{t,b}:Deal{};
}
}
