#include "QbAskCurve.h"
#include <cassert>
#include <cstdio>
int main() {
    using namespace QbAskCurve;
    static_assert(asks[0]==455&&asks[5]==2500&&asks[10]==4500&&asks[15]==5200&&asks[19]==6700);
    for (unsigned i=1;i<21;i++) assert(asks[i]>=asks[i-1]&&asks[i]-asks[i-1]<=500);
    Input q{0,90,4,0,455,2601,6700,2460,140,10112};
    for (unsigned o=0;o<=128;++o) {
        q.overall=o;
        for (unsigned b=0;b<=450;++b) {
            q.bonus=b;
            assert(Adjust(q)==(o>80&&o<99?asks[o-80]-b:q.base));
        }
    }
    q={0,95,4,0,455,2601,6700,4300,250,10112};
    assert(Adjust(q)==4950);
    auto t=q;t.experience=0;assert(Adjust(t)==q.base);
    t=q;t.position=1;assert(Adjust(t)==q.base);
    t=q;t.row7=8137;assert(Adjust(t)==q.base);
    t=q;t.status=1;assert(Adjust(t)==q.base);
    t=q;t.bonus=9000;assert(Adjust(t)==q.base);
    t=q;t.ceiling=12000;assert(Adjust(t)==q.base);
    std::puts("QB curve: 58,179 rating/bonus cases and identity/fail-closed checks passed");
}
