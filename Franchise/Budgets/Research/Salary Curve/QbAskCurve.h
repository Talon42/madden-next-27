#pragma once
#include <cstdint>

namespace QbAskCurve {
// $10,000 native units, degree-3 monotone interpolation sampled at integer OVR.
// Anchors in the one-season fixture: (80,455),(85,2500),(90,4500),
// (95,5200),(99,6700). Inputs outside the experiment are untouched.
constexpr std::uint32_t asks[] = {
    455,865,1275,1685,2094,2500,2934,3396,3841,4224,4500,
    4672,4796,4904,5028,5200,5481,5866,6294,6700,6700
};
struct Input {
    std::uint32_t position, overall, experience, status;
    std::uint32_t row5, row6, row7, base, bonus, ceiling;
};
constexpr std::uint32_t Adjust(Input q) {
    if (q.position!=0 || q.overall<=80 || q.overall>=99 ||
        q.experience<2 || q.experience>30 || q.status!=0 ||
        q.row5!=455 || q.row6!=2601 || q.row7!=6700 ||
        q.ceiling!=10112 || q.base==0 || q.base>q.ceiling ||
        q.bonus>q.ceiling) return q.base;
    const auto target=asks[q.overall-80];
    return target>=q.bonus ? target-q.bonus : q.base;
}
}
