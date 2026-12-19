#pragma once
#include <array>
#include <cstdint>
namespace TendencyScale {
struct Rule { bool calibrated; std::array<int,17> weights; int low, high; };
inline constexpr Rule Rules[] = {
#include "TendencyRows.inc"
};
static_assert(sizeof(Rules)/sizeof(Rules[0])==21);
// -1 means delegate to stock (FB, invalid position or rating).
inline int Classify(int position,const int* ratings) noexcept {
    if(position<0 || position>=21 || !ratings || !Rules[position].calibrated)return -1;
    const auto& r=Rules[position]; std::int64_t score=0;
    for(unsigned i=0;i<r.weights.size();++i) {
        if(!r.weights[i])continue;
        const int value=ratings[i]; if(value<0 || value>99)return -1;
        score+=static_cast<std::int64_t>(value)*r.weights[i];
    }
    return score<r.low?0:score>r.high?1:2;
}
}
