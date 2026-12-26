#include "../Source/MarketPriority.h"
#include <cassert>
#include <initializer_list>
#include <cstdio>
using namespace MarketPriority;
int main() {
    const Bid automatic{1,1170,192,3};
    unsigned minimum[Groups]{},counts[Groups]{};
    counts[5]=minimum[5]=4; counts[9]=minimum[9]=3;
    Coverage c;
    assert(!c.Check(automatic,automatic,9,counts,minimum)); // no shortage
    --counts[5]; // Jenkins resolution released Strickland before DT resolution
    assert(!c.Check({},automatic,9,counts,minimum)); // unobserved/manual
    assert(!c.Check(automatic,{1,1170,195,3},9,counts,minimum)); // revised
    assert(!c.Check(automatic,automatic,5,counts,minimum)); // mandatory
    assert(c.Check(automatic,automatic,9,counts,minimum));
    c.Consider(8,5);
    c.Consider(5,0);
    c.Consider(5,1946); // high pending Watkins offer is not affordable
    assert(!c.Displaces(432,321)); // no usable tackle, preserve native processing
    c.Consider(5,191);
    c.Consider(5,128);
    assert(c.Displaces(432,321));
    assert(!c.Displaces(432,304)); // exact fit
    assert(!c.Displaces(432,100)); // cheaper depth remains usable
    Coverage multiple;
    counts[5]=2; minimum[7]=2; counts[7]=1;
    assert(multiple.Check(automatic,automatic,9,counts,minimum));
    for(unsigned v: {180u,140u,160u})multiple.Consider(5,v);
    multiple.Consider(7,125);
    assert(multiple.AffordableCost(432)==425);
    assert(multiple.AffordableCost(270)==265);
    assert(!multiple.Displaces(270,5));
    assert(multiple.Displaces(270,6));
    // Synthetic required-bid diagnostic: same-group replacement before/after
    // consideration must count actual offer exactly once. No policy veto.
    unsigned m[Groups]{},r[Groups]{};
    r[1]=2;m[1]=3;r[5]=2;m[5]=4;r[13]=1;m[13]=2;
    Coverage shadow;
    assert(!shadow.Check(automatic,automatic,1,r,m)); // old policy untouched
    assert(!shadow.Check({},automatic,1,r,m,true)); // manual/unobserved
    assert(shadow.Check(automatic,automatic,1,r,m,true));
    shadow.Consider(1,120);shadow.Consider(5,150);shadow.Consider(5,222);shadow.Consider(13,178);
    auto e=shadow.Required(722,349,1);
    assert(e.missing==4&&e.cheapestSameGroup==120&&e.alternateSlots==4&&e.alternateCost==670);
    assert(e.withSlots==3&&e.withCost==677&&e.cheaperAlternativePreservesSlots);
    e=shadow.Required(722,120,1); // cheaper candidate fits all actual holes
    assert(e.withSlots==4&&e.withCost==670&&!e.cheaperAlternativePreservesSlots);
    e=shadow.Required(100,349,1); // cannot assess native release/IR relief
    assert(e.withSlots==0&&!e.cheaperAlternativePreservesSlots);
    Coverage two;
    unsigned m2[Groups]{},r2[Groups]{};
    m2[5]=2;
    assert(two.Check(automatic,automatic,5,r2,m2,true));
    two.Consider(5,100);two.Consider(5,160);
    e=two.Required(500,120,5);
    assert(e.alternateSlots==2&&e.alternateCost==260&&e.withSlots==2&&e.withCost==220);
    Coverage constrained;
    unsigned m3[Groups]{},r3[Groups]{}; m3[1]=1;m3[5]=2;
    assert(constrained.Check(automatic,automatic,1,r3,m3,true));
    constrained.Consider(1,200);constrained.Consider(5,70);constrained.Consider(5,70);
    e=constrained.Required(250,210,1);
    assert(e.cheapestSameGroup==200&&e.alternateSlots==1&&e.withSlots==1);
    assert(!e.cheaperAlternativePreservesSlots); // unrelated holes do not count
    std::puts("Market priority fixtures passed");
}
