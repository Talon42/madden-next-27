#pragma once
#include <array>
#include <cstdint>

namespace NoFullbackDraft {
inline constexpr unsigned FirstPosition = 0;
inline constexpr unsigned Fullback = 2;
inline constexpr unsigned StockPositionCount = 21;
inline constexpr unsigned EligiblePositionCount = StockPositionCount - 1;
inline constexpr std::uint32_t FillCallRva = 0x32FEB4;
inline constexpr std::uint32_t RangeRva = 0x2F1130;

// Includes original arguments, caller cleanup and slot index store.
inline constexpr std::array<std::uint8_t, 16> FillStock{
    0x6a, 0x15, 0x6a, 0x00, 0xe8, 0x77, 0x12, 0xfc, 0xff, 0x83, 0xc4,
    0x08, 0x89, 0x44, 0x24, 0x14
};
inline constexpr std::array<std::uint8_t, 7> FillLoopStock{
    0x66, 0xff, 0x04, 0x43, 0x4f, 0x75, 0xe9
};
inline constexpr std::array<std::uint8_t, 10> RangeStock{
    0x8b, 0x44, 0x24, 0x08, 0x56, 0x8b, 0x74, 0x24, 0x08, 0x3b
};

constexpr unsigned NativePosition(unsigned ordinal) {
    if (ordinal >= EligiblePositionCount) return FirstPosition;
    return ordinal >= Fullback ? ordinal + 1 : ordinal;
}

template<class Range, class OnExcluded>
unsigned Pick(Range range, OnExcluded onExcluded) {
    // The native upper bound is exclusive. Keep each stock non-FB draw intact.
    const auto stock = range(FirstPosition, StockPositionCount);
    if (stock != Fullback) return stock < StockPositionCount ? stock : FirstPosition;
    // Only a stock FB draw is replaced, uniformly from the 20 eligible positions.
    const auto replacement = NativePosition(range(FirstPosition, EligiblePositionCount));
    onExcluded(replacement);
    return replacement;
}

constexpr std::array<std::uint8_t, 5> Call(std::uint32_t site, std::uint32_t target) {
    const auto delta = target - site - 5u;
    return {0xe8, static_cast<std::uint8_t>(delta), static_cast<std::uint8_t>(delta >> 8),
            static_cast<std::uint8_t>(delta >> 16), static_cast<std::uint8_t>(delta >> 24)};
}
}
