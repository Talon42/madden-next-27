#include "VetAllCurve.h"
#include <cassert>
#include <cstdio>
int main() {
    using namespace VetAllCurve;
    unsigned checked=0;
    for(unsigned pos=0;pos<21;++pos) {
        const auto g=groupByPosition[pos];
        const auto a=anchors[g];
        Input q{pos,90,4,0,a.low,a.middle,a.top,600,10,10112};
        assert(PickGroup(q)==g);
        auto bad=q;bad.row6+=4;assert(VetAllCurve::Adjust(bad)==q.base);
        bad=q;bad.position=21;assert(VetAllCurve::Adjust(bad)==q.base);
        bad=q;bad.ceiling++;assert(VetAllCurve::Adjust(bad)==q.base);
        bad=q;bad.experience=1;assert(VetAllCurve::Adjust(bad)==q.base);
        bad=q;bad.status=1;assert(VetAllCurve::Adjust(bad)==q.base);
        for(unsigned rating=80;rating<=100;++rating) {
            q.overall=rating;
            if(rating>80) assert(Target(g,rating)>=Target(g,rating-1));
            if(g==0) assert(Target(g,rating)==QbAskCurve::asks[rating-80]);
            for(unsigned bonus=0;bonus<=450;++bonus) {
                q.bonus=bonus;const auto got=VetAllCurve::Adjust(q);++checked;
                if(rating<=80||rating>=99) assert(got==q.base);
                else {
                    const auto t=Target(g,rating);
                    const auto floor=baseFloor[4];
                    const auto expected=t<=bonus?q.base:t-bonus<floor?floor:t-bonus;
                    assert(got==expected && got>=floor && got<=q.ceiling);
                }
            }
        }
    }
    std::printf("VetAll curves: %u cases across 21 positions / 17 groups; scope and floor checks passed\n",checked);
}
