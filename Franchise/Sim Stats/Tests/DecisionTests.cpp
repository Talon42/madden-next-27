#include "../Source/DecisionPatch.h"
#include <cassert>
#include <cstdio>
int main(){
    using namespace SimDecision;
    constexpr auto g=GoCandidate(0x4079d0,0x10010000);constexpr auto pin=PinCandidate(0x406faa,0x10011000);constexpr auto k=RangeCandidate();constexpr auto r=ReturnCandidate();
    for(unsigned i=0;i<g.size();++i)if(i!=6&&(i<GoGateOffset||i>=GoGateOffset+GoGateSpan)&&i!=15&&i!=38&&i!=40)assert(g[i]==GoStock[i]);
    for(unsigned i=0;i<k.size();++i)if(i!=6&&i!=130&&i!=131&&i!=156)assert(k[i]==RangeStock[i]);
    for(unsigned i=0;i<r.size();++i)if(i!=74)assert(r[i]==ReturnStock[i]);
#ifdef MADDEN_SIM_DRIVE_DECISION_TRIAL
    assert(g[38]==13&&g[40]==DriveGoIntercept&&k[130]==0xcc&&k[131]==1&&k[156]==25);
#else
    assert(g[38]==18&&g[40]==110&&k[130]==0x98&&k[131]==1&&k[156]==50);
#endif
    assert(g[15]==0x7f&&g[6]==15&&k[6]==0xfb&&r[74]==110);
    #ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    assert(DriveGoIntercept==81);
#else
    assert(DriveGoIntercept==85);
#endif
    for(int y=1;y<=6;++y){
        assert(DriveGoThreshold(y)==std::clamp(int(DriveGoIntercept)-13*y,0,100));
        for(int aggr=0;aggr<=255;++aggr){
            const int old=std::clamp(int(PriorDriveGoIntercept)-13*y+AggressionDelta(aggr),0,100);
            const int next=std::clamp(int(MatureDriveGoIntercept)-13*y+AggressionDelta(aggr),0,100);
            assert(old-next>=0&&old-next<=4);
        }
    }
    assert(RangeStock[156]==50);
    constexpr auto ag=AggressionGoCandidate(g,0x4079f3,0x10012000);
    assert(ag[AggressionGateOffset]==0xe9&&AggressionDelta(166)==0&&AggressionDelta(0)==-42&&AggressionDelta(255)==22);
    for(unsigned i=0;i<ag.size();++i)if(i<AggressionGateOffset||i>=AggressionGateOffset+AggressionGateSpan)assert(ag[i]==g[i]);
    for(int a=1;a<=255;++a)assert(AggressionDelta(a)>=AggressionDelta(a-1));

    for(int x=-50;x<=50;++x)for(int power=0;power<=255;++power)assert(DriveRangeThreshold(x,power)<=RangeThreshold(x,power));
    assert(GoThreshold(1)==92&&GoThreshold(2)==74&&GoThreshold(3)==56&&GoThreshold(4)==38&&GoThreshold(5)==20&&GoThreshold(6)==2);
    for(int pos=-50;pos<=50;++pos)for(int power=0;power<=255;++power){
        int n=RangeThreshold(pos,power);
        assert(n>=std::clamp(power-34*pos-518,0,256));
        assert(ReturnThreshold(power)<=std::clamp(power/8+188,0,256));
    }
    assert(g[GoGateOffset]==0xe8&&pin[0]==0xe9);
    for(unsigned i=PinSpan;i<pin.size();++i)assert(pin[i]==PinStock[i]);
    for(int x=-49;x<=49;++x)for(int dist=0;dist<=100;++dist)for(unsigned draw=0;draw<256;++draw){
        const int landing=PinLanding(x,dist,draw);
        assert(landing<=x&&landing>=x-dist);
        if(x-dist<=-50&&(draw&1)&&x>int(draw&3)-47)assert(landing>=-47&&landing<=-44);
        else assert(landing==x-dist);
    }
    std::puts("Verified exact fourth-down and punt-return decisions.");
}
