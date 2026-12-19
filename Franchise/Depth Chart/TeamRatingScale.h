#pragma once
#include <array>
#include <cstdint>
#include <cstddef>

namespace TeamRating {
struct Slot { unsigned position, depth, weight; };
// Patch 6 TROV column (RVA 0x4d6628) and corresponding depth slots.
constexpr std::array<Slot,22> Slots{{
    {0,0,13},{1,0,11},{3,0,6},{3,1,6},{4,0,2},
    {5,0,3},{6,0,2},{7,0,2},{8,0,2},{9,0,2},
    {10,0,5},{11,0,5},{12,0,6},{13,0,5},{14,0,5},{15,0,5},
    {16,0,5},{16,1,5},{17,0,4},{18,0,4},{19,0,1},{20,0,1}
}};
constexpr unsigned WeightSum() {
    unsigned sum=0; for(auto slot:Slots) sum+=slot.weight; return sum;
}
static_assert(WeightSum()==100);
constexpr unsigned Scale(unsigned weightedHundredths) {
    // round-half-up(83 + 2.5*(score-84)), then clamp.
    if(weightedHundredths>9900) weightedHundredths=9900;
    const int n=static_cast<int>(weightedHundredths)*5-25300;
    return n<=0?0u:(n>=19800?99u:static_cast<unsigned>(n/200));
}
inline bool Score(const std::array<unsigned,Slots.size()>& grades,unsigned& result) {
    unsigned sum=0;
    for(std::size_t i=0;i<Slots.size();++i) {
        if(grades[i]>99) return false;
        sum+=grades[i]*Slots[i].weight;
    }
    result=Scale(sum);
    return true;
}
}
