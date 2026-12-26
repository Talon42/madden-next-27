#include "../Source/PassingPatch.h"
#include <cassert>
#include <cmath>
#include <cstdio>
int main(){
    using namespace SimPassing;
    auto a=CompletionCandidate();auto b=InterceptionCandidate();auto cpatch=DeflectionCandidate();
    for(std::size_t i=0;i<a.size();++i)assert(a[i]==(i==CompletionOffset?CompletionTrial:CompletionStock[i]));
    for(std::size_t i=0;i<b.size();++i)assert(b[i]==(i==InterceptionOffset?InterceptionTrial:InterceptionStock[i]));
    for(std::size_t i=0;i<cpatch.size();++i)assert(cpatch[i]==(i==DeflectionOffset?DeflectionTrial:DeflectionGate[i]));
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    assert(InterceptionTrial==2&&DeflectionTrial==96&&RedZonePenalty==4);
#else
    assert(DeflectionTrial==100&&RedZonePenalty==8);
#endif
    constexpr auto late=RedirectSpan(CompletionGate,LateGateOffset,LateGateSpan,0x409b15,0x10010000);
    constexpr auto gain=RedirectSpan(EarlyGainStock,EarlyGainOffset,EarlyGainSpan,0x406150,0x10011000);
    for(unsigned i=0;i<late.size();++i)if(i<LateGateOffset||i>=LateGateOffset+LateGateSpan)assert(late[i]==CompletionGate[i]);
    for(unsigned i=0;i<gain.size();++i)if(i<EarlyGainOffset||i>=EarlyGainOffset+EarlyGainSpan)assert(gain[i]==EarlyGainStock[i]);
    assert(late[LateGateOffset]==0xe9&&gain[EarlyGainOffset]==0xe9);
    for(int d=0;d<=5;++d){
        for(int t=-20;t<=120;++t){
            assert(ContextCompletion(t,d)==t-((d==2||d==3)?10:0));
            assert(Gate(ContextCompletion(t,d),100)<=Gate(t,100));
        }
        for(int y=-20;y<=100;++y)for(int x=-50;x<=50;++x)
            assert(ContextGain(y,d,x)==y+((d<=1&&y>0&&x>=-30)?2:0));
    }
    for(int d=0;d<=5;++d)for(int x=-50;x<=50;++x){
        for(int t=-20;t<=120;++t){
            assert(FieldCompletion(t,d,x)==ContextCompletion(t,d)+(x<=-30?-RedZonePenalty:(d<=1?4:0)));
            const auto mature=FieldCompletionWithPenalty(t,d,x,MatureRedZonePenalty);
            const auto old=FieldCompletionWithPenalty(t,d,x,OriginalRedZonePenalty);
            assert(mature-old==(x<=-30?4:0));
            assert(Gate(mature,100)>=Gate(old,100));
            assert(LateFieldCompletion(t,d,x)==FieldCompletion(t,d,x)-(d==2?3:d==3?12:0));
        }
        for(int y=-20;y<=100;++y){
            const int expected=y+(y>0&&d<=1&&x>-30?(y<15?2:(y<30?1:0)):0);
            assert(FieldGain(y,d,x)==expected);
        }
    }
    for(int d=0;d<=5;++d)for(int x=-50;x<=50;++x)for(int y=-20;y<=100;++y){
        const int fg=FieldGain(y,d,x),lg=LongGain(y,d,x);
        const int mid=MidLongGain(y,d,x);
        assert(mid>=lg&&mid<=fg);
        if(x<=-30||fg<=15)assert(mid==fg);
        else assert(mid==fg-(fg-9)/12);
        assert(lg<=fg);
        if(x<=-30||fg<=15)assert(lg==fg);
        else assert(lg==fg-(fg-13)/5&&lg>=15);
    }
    assert(LongGain(50,2,0)==43&&LongGain(50,2,-31)==50);
    assert(InterceptionLong==0&&InterceptionPrior==2);
    for(int raw=-20;raw<=276;++raw)assert(Gate(raw+InterceptionLong,256)<=Gate(raw+InterceptionPrior,256));
    unsigned cases=0;
    for(int c=-20;c<=120;++c)for(int j=-20;j<=276;++j){
        assert(Gate(c+9,100)>=Gate(c,100));
        assert(InterceptionProbability(c+9,j-8)<=InterceptionProbability(c,j)+1e-12);
        assert(InterceptionProbability(c+9,j-8)>=0);
        // Independent deflection operand compensates the inherited INT
        // threshold, including clipping; no extra draws or fabricated credits.
        const int prior=j+InterceptionLong,next=j+InterceptionMature;
        const double ip=InterceptionProbability(c,next),dp=DeflectionProbability(c,next,DeflectionMature);
        assert(ip+1e-12>=InterceptionProbability(c,prior));
        assert(dp<=DeflectionProbability(c,prior,DeflectionBase)+1e-12);
        assert(dp>=0&&ip+dp<=1-Gate(c,100)+1e-12);
        ++cases;
    }
    assert(std::abs(InterceptionProbability(65,17)-0.0232421875)<1e-12);
    std::printf("Verified %u clipped probability pairs and three guarded probability operands.\n",cases);
}
