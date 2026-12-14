#pragma once
#include <cstdint>

namespace Touchbacks {
inline constexpr std::uint32_t TouchbackSpot(unsigned requested, unsigned down, std::uint32_t tee,
        unsigned resultDown, unsigned flags, std::uint32_t spot) {
    if (requested!=35 || down!=0 || resultDown!=1 || (flags & 0x1c0)!=0x140) return spot;
    tee &= 0x7fffffffU;
    if (tee!=0x41a00000U && tee!=0x41700000U) return spot;
    if ((spot & 0x7fffffffU)!=0x41f00000U) return spot;
    return (spot & 0x80000000U) | 0x41700000U;
}
}
