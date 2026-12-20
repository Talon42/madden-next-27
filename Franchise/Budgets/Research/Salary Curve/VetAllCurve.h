#pragma once
#include "QbAskCurve.h"
#include <cstdint>

// Trial only: pinned VetAll launch point, $338.428256M cap; 100% multiplier.
// Anchors/floors read from VetAll, not a new installer tuning source.
namespace VetAllCurve {
using QbAskCurve::Input;
struct Anchors {std::uint32_t low, middle, top;};
constexpr Anchors anchors[]={
    {455,2601,6700}, // QB
    {381,930,2107}, // HB
    {336,701,891}, // FB
    {225,1383,3800}, // WR
    {335,1067,1821}, // TE
    {191,1131,3096}, // OT
    {216,760,1885}, // OG
    {317,667,1326}, // C
    {485,1722,4160}, // DE
    {356,1581,3203}, // DT
    {400,1283,2568}, // OLB
    {314,843,1726}, // MLB
    {182,928,3388}, // CB
    {172,597,2003}, // FS
    {172,597,2004}, // SS
    {79,125,180}, // K
    {70,88,176}, // P
};
constexpr unsigned groupByPosition[]={0,1,2,3,4,5,6,7,6,5,8,8,9,10,11,10,12,13,14,15,16};
constexpr unsigned baseFloor[]={100,113,121,129,137,137,137,147,147,147,147,147,147,147,147,147,147,147,147};

constexpr bool Near(unsigned x,unsigned y) {return (x>y?x-y:y-x)<=1;}
constexpr unsigned PickGroup(Input q) {
    if(q.position>=21) return 17;
    const auto g=groupByPosition[q.position];
    const auto r=anchors[g];
    // Native salary and bonus are each rounded to $10k before summing.
    return Near(q.row5,r.low)&&Near(q.row6,r.middle)&&Near(q.row7,r.top)?g:17;
}
constexpr unsigned Target(unsigned group,unsigned overall) {
    const auto a=anchors[group];
    const auto start=QbAskCurve::asks[0];
    const auto width=QbAskCurve::asks[19]-start;
    return a.low+((a.top-a.low)*(QbAskCurve::asks[overall-80]-start)+width/2)/width;
}
constexpr unsigned Adjust(Input q) {
    if(q.overall<=80||q.overall>=99||q.experience<2||q.experience>30||
        q.status!=0||q.ceiling!=10112||q.base==0||q.base>q.ceiling||
        q.bonus>q.ceiling) return q.base;
    const auto group=PickGroup(q);
    if(group>=17) return q.base;
    const auto allIn=Target(group,q.overall);
    if(allIn<=q.bonus||allIn>q.ceiling) return q.base;
    const auto proposed=allIn-q.bonus;
    const auto floor=baseFloor[q.experience<19?q.experience:18];
    // Do not lower native base below its existing protected floor. Native
    // downstream offer checks still govern actual minimums, caps and terms.
    const auto lower=q.base<floor?q.base:floor;
    return proposed<lower?lower:proposed;
}
}
