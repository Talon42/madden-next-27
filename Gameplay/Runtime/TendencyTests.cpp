#include "TendencyScale.h"
#include <cassert>
#include <cstdio>
namespace { struct Case { int position; int ratings[17]; int expected; };
constexpr Case Cases[]={
#include "TendencyTestVectors.inc"
}; }
int main() {
    for(auto& c:Cases)assert(TendencyScale::Classify(c.position,c.ratings)==c.expected);
    int qb[17]{}; qb[1]=70; qb[2]=69; qb[3]=71;
    assert(TendencyScale::Classify(0,qb)==2);
    qb[1]=87;qb[2]=90;qb[3]=86;assert(TendencyScale::Classify(0,qb)==1);
    qb[2]=100;assert(TendencyScale::Classify(0,qb)==-1);
    assert(TendencyScale::Classify(2,qb)==-1 && TendencyScale::Classify(21,qb)==-1 && TendencyScale::Classify(0,nullptr)==-1);
    std::printf("Tendency model passed %zu cross-language vectors and boundary/fallback checks.\n",sizeof(Cases)/sizeof(Cases[0]));
}
