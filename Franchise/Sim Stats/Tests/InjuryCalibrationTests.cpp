#include "../Source/InjuryCalibration.h"
#include <cstdio>
int main() {
    using namespace SimInjuryCalibration;
    constexpr unsigned stock[22]={0,0,0,45,30,25,0,10,0,25,42,42,35,35,35,35,65,50,50,0,0,0};
    unsigned checked=0;
    for(unsigned pos=0;pos<22;++pos) {
        const unsigned raised=pos==1?10u:pos==4||pos==10||pos==11||pos==12?15u:pos==5||pos==9||(pos>=13&&pos<=18)?5u:0u;
        if(BasePercent[pos]!=stock[pos]+raised)return 1;
        unsigned prior=8000;
        for(unsigned inj=0;inj<100;++inj) {
            const unsigned bp=PromotionBasisPoints(pos,inj);
            if(bp>prior||bp>8000)return 2;
            prior=bp;
            unsigned factor=140-inj;
            if(factor<40)factor=40;
            if(factor>120)factor=120;
            unsigned expected=(stock[pos]+raised)*100*factor/80;
            if(expected>8000)expected=8000;
            if(bp!=expected)return 3;
            // Independent count, exactly all 10,000 possible original draws.
            unsigned n1=0,n2=0;
            for(unsigned draw=0;draw<10000;++draw) {
                n1+=ShouldPromote(1,draw,bp);
                n2+=ShouldPromote(2,draw,bp);
                for(unsigned c=3;c<=6;++c)if(ShouldPromote(c,draw,bp))return 4;
                ++checked;
            }
            if(n1!=(6650*bp+9999)/10000||n2!=(1950*bp+9999)/10000)return 5;
        }
        unsigned bins[3]={};
        for(unsigned code=0;code<256;++code) {
            if(DurationCode(code,pos,false)!=code)return 6;
            const auto v=DurationCode(code,pos,true);
            if(code<24||code>103) { if(v!=code)return 7;continue; }
            const unsigned base=24+(code-24)%40;
            const unsigned expected=base+(ExtendedRole(pos)&&code>=64?20u:0u);
            if(v!=expected||v<24||v>83||(v-base!=0u&&v-base!=20u))return 8;
            ++bins[(v-24)/20];
        }
        if(ExtendedRole(pos)) {
            if(bins[0]!=20||bins[1]!=40||bins[2]!=20)return 9;
        } else if(bins[0]!=40||bins[1]!=40||bins[2]!=0)return 10;
    }
    if(PromotionBasisPoints(22,60)||PromotionBasisPoints(4,100))return 11;
    if(ShouldPromote(1,6650,8000)||ShouldPromote(2,6649,8000)||ShouldPromote(2,8600,8000)||ShouldPromote(1,0,8001))return 12;
    std::printf("Injury calibration PASS: %u draw/role/INJ cases; monotone protection, unchanged severe/terminal and unaffected roles, exact duration bins.\n",checked);
}
