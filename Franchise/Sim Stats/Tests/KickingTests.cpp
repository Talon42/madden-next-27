#include "../Source/KickingPatch.h"
#include <cassert>
#include <cstdio>
int main(){
    using namespace SimKicking;
    constexpr auto f=FieldGoalCandidate();constexpr auto p=PuntCandidate();
    assert(f[ShortBaseOffset]==47&&f[ShortCap1]==251&&f[ShortCap2]==251);
    for(unsigned i=0;i<f.size();++i)
        if(i!=ShortBaseOffset&&i!=ShortCap1&&i!=ShortCap2&&(i<LongOffset||i>=LongOffset+LongTrial.size()))assert(f[i]==FieldGoalStock[i]);
    for(unsigned i=0;i<p.size();++i)assert(p[i]==(i==PuntOffset?32:PuntStock[i]));
    for(int d=17;d<=80;++d)for(int a=0;a<=255;++a)for(int pw=0;pw<=255;pw+=15){
        int prob=FieldGoalThreshold(d,a,pw,true);
        assert(prob>=0&&prob<=256);
        if(d>=40&&d<80)assert(FieldGoalThreshold(d+1,a,pw,true)<=prob);
        if(a<255)assert(FieldGoalThreshold(d,a+1,pw,true)>=prob);
    }
    constexpr auto xp=XpCandidate();
    for(unsigned i=0;i<xp.size();++i)assert(xp[i]==(i==XpOffset?96:XpStock[i]));
    unsigned ordinary=0,old=0;
    for(unsigned draw=0;draw<100;++draw){
        assert(!XpMade(0,draw,XpThreshold));
        ordinary+=XpMade(1,draw,XpThreshold); old+=XpMade(1,draw,99);
    }
    assert(ordinary==96&&old==99);
    std::puts("Verified field-goal distance curves and exact punt/FG instruction changes.");
}
