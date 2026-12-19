#pragma once
#include <cstdint>
#include <cstdio>
#include <limits>

namespace OwnerCashMath {
constexpr std::int32_t SeasonNet(std::uint32_t income,std::uint32_t expense,
    std::uint32_t incomeUnit,std::uint32_t expenseUnit) {
    // Native owner units are positive signed 32-bit dollars.
    if(!incomeUnit||incomeUnit>0x7fffffffu||expenseUnit>0x7fffffffu) return 0;
    const auto delta=std::int64_t(income)*incomeUnit-std::int64_t(expense)*expenseUnit;
    const auto net=delta/incomeUnit; // native truncation toward zero
    return net>INT32_MAX?INT32_MAX:net<INT32_MIN?INT32_MIN:static_cast<std::int32_t>(net);
}
constexpr std::uint64_t MagnitudeDollars(std::int32_t amount,std::uint32_t unit) {
    const auto wide=std::int64_t(amount);
    return static_cast<std::uint64_t>(wide<0?-wide:wide)*unit;
}
// Use actual magnitude, not the rounded text, for the $1B switch. The
// rounded hundredths are integer-only; no floating-point precision or wraps.
inline bool FormatBillions(char (&text)[40],std::uint64_t dollars,bool negative=false) {
    if(dollars<1000000000ULL) return false;
    const auto hundredths=dollars/10000000ULL+(dollars%10000000ULL>=5000000ULL);
    const auto billions=static_cast<unsigned long long>(hundredths/100);
    const auto fraction=static_cast<unsigned>(hundredths%100);
    const int n=std::snprintf(text,sizeof text,negative?"$- %llu.%02uB":"$%llu.%02uB",billions,fraction);
    return n>0&&static_cast<std::size_t>(n)<sizeof text;
}
inline bool FormatWide(char (&text)[40],std::int32_t amount,std::uint32_t unit) {
    if(!unit||unit>0x7fffffffu) return false;
    return FormatBillions(text,MagnitudeDollars(amount,unit),amount<0);
}
}
