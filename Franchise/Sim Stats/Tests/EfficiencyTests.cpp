#include "../Source/EfficiencyPatch.h"
#include <cassert>
#include <cmath>
#include <cstdio>
int main(){
    {
        using namespace SimEfficiency;
        constexpr auto third=ThirdDownCandidate();
        for(unsigned i=0;i<third.size();++i)if(i!=ThirdDownOffset)assert(third[i]==ThirdDownStock[i]);
        assert(ThirdDownStock[ThirdDownOffset]==40&&third[ThirdDownOffset]==0);
        for(int base=0;base<=255;++base)for(int score=-70;score<=70;++score)for(bool zone:{false,true}){
            assert(GainContext(base,score,false,zone,true)==GainContext(base,score,false,zone,false));
            assert(GainContext(base,score,true,zone,true)==GainContext(base,score,false,zone,false));
            assert(GainContext(base,score,true,zone,true)<=GainContext(base,score,true,zone,false));
        }
    }

    using namespace SimEfficiency;
    const auto p=PocketCandidate();constexpr std::uint32_t site=0x409241,target=0x10010000;
    const auto r=RushCandidate(site,target);
    for(std::size_t i=0;i<p.size();++i)assert(p[i]==(i==PocketOffset?PocketTrial:PocketStock[i]));
    for(std::size_t i=0;i<r.size();++i)
        if(i<RushOffset || i>=RushOffset+RushPatchSize)assert(r[i]==RushStock[i]);
    assert(r[RushOffset]==0xe9);
    std::uint32_t rel=0;
    for(unsigned i=0;i<4;++i)rel|=std::uint32_t(r[RushOffset+1+i])<<(8*i);
    assert(site+5+rel==target);
    for(unsigned i=5;i<RushPatchSize;++i)assert(r[RushOffset+i]==0x90);
    for(int t=-32;t<=288;++t)assert(PressureChance(t+6)<=PressureChance(t));
    assert(std::abs(PressureChance(PocketBase)-PressureChance(PocketTrial)-(PocketTrial-PocketBase)/256.0)<1e-12);
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    assert(PocketTrial==223);
#else
    assert(PocketTrial==223);
#endif
    for(int initial=-20;initial<=100;++initial)
        for(int additional=-20;additional<=100;++additional)
            for(unsigned draw=0;draw<256;++draw){
                assert(RushYards(initial,additional,false,draw,true)==RushYards(initial,additional,false,draw,false)+int(draw&1));
                assert(RushYards(initial,additional,true,draw,true)==RushYards(initial,additional,true,draw,false));
            }
    for(int d=0;d<=5;++d)for(int initial=-10;initial<=20;++initial)for(unsigned draw=0;draw<256;++draw)
        assert(LateRushYards(initial,3,false,draw,d)==initial+3+static_cast<int>(d!=2&&d!=3&&(draw&1)));
    for(unsigned threshold=0;threshold<256;++threshold){
        unsigned yes=0;
        for(unsigned draw=threshold;draw<256;++draw)yes+=draw&1;
        assert(std::abs(int(yes*2)-int(256-threshold))<=1);
    }
    std::puts("Verified pocket gate, relative jump and half-yard gain; stuffed branch unchanged.");
}
