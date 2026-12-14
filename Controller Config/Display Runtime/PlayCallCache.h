#pragma once
#include <cstddef>
#include <cstdint>

namespace PlayCallCache {
template<class Slot,std::size_t N>
std::size_t Victim(const Slot (&slots)[N]) {
    std::size_t oldest=0;
    for (std::size_t i=0;i<N;++i) {
        if (!slots[i].stock) return i;
        if (slots[i].lastUse<slots[oldest].lastUse) oldest=i;
    }
    return oldest;
}
}
