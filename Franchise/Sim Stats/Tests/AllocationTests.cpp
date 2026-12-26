#include "../Source/AllocationPatch.h"
#include <cstdio>
int main(){
    using namespace SimAllocation;
    const auto a=Candidate();unsigned changes=0;
    for(unsigned i=0;i<a.size();++i){
        if(a[i]!=Stock[i]){
            ++changes;
            if(!((i<48&&i%6==3)||(i>=72&&(i-72)%6==3)))return 1;
        }
    }
    if(changes!=10 || a[75]!=21 || a[81]!=13 || a[87]!=1 || a[93]!=RusherWeights[3])return 2;
#ifndef MADDEN_SIM_POSITION_BALANCE_TRIAL
    if(a[21]!=19)return 2;
#endif
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    if(a[93]!=11)return 34;
#else
    if(a[93]!=10)return 34;
#endif
    for(int raw=0;raw<=255;++raw)for(int anchor:{210,211,212}){
        const int prior=RushContextWeight(raw,anchor,PriorQbRushWeight);
        const int mature=RushContextWeight(raw,anchor,MatureQbRushWeight);
        if(mature<prior||mature>prior+1)return 35;
    }
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    if(a[3]!=33||a[9]!=23||a[15]!=16||a[21]!=20)return 2;
#else
    if(a[3]!=36||a[9]!=26||a[15]!=11)return 2;
#endif
    constexpr auto profile=ProfileCandidate(),stock=ProfileStock();
    for(unsigned i=0;i<a.size();++i)if(profile[i]!=a[i])return 19;
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    constexpr std::array<unsigned,4> bases={0x49459c,0x4945c0,0x494604,0x49461c};
    constexpr std::array<unsigned,4> counts={6,7,4,3};
    unsigned pressureChanges=0;
    for(unsigned i=Stock.size();i<profile.size();++i){
        bool edited=false;
        for(unsigned p=0;p<bases.size();++p)for(unsigned j=0;j<counts[p];++j){
            const unsigned off=bases[p]-DataRva+6*j;
            if(i!=off+3)continue;
            const auto pos=stock[off+1];
            const int delta=pos==12?-8:(pos==10||pos==11)?4:0;
            if(profile[i]!=stock[i]+delta||profile[i]==0)return 20;
            edited=delta!=0;
        }
        if((profile[i]!=stock[i])!=edited)return 21;
        pressureChanges+=edited;
    }
    if(pressureChanges!=14)return 22;
    constexpr std::array<unsigned,8> cuts={80,145,190,220,238,240,252,256};
    const auto count=[&](int te,int wr,int other){std::array<unsigned,8> n{};for(unsigned draw=0;draw<256;++draw){const auto mapped=RemapReceivingDraw(draw,cuts,te,wr,other);if(mapped>255)return std::array<unsigned,8>{};unsigned i=0;while(mapped>cuts[i])++i;++n[i];}return n;};
    const auto neutral=count(2000,2232,2110),elite=count(2280,2080,2000),weak=count(1900,1700,1600),poor=count(1820,2300,2210);
    if(elite[2]<=neutral[2]||weak[2]>46||poor[2]>=46||AdaptiveShift(1900,1600,1500)>0)return 24;
    for(int te=0;te<=2550;te+=25)for(int wr=0;wr<=2550;wr+=25){const auto n=count(te,wr,wr/2);if(n[0]+n[1]+n[2]!=191||!n[0]||!n[1]||!n[2]||n[2]>unsigned(AdaptiveTECap(te,wr,wr/2)))return 25;for(unsigned i=3;i<8;++i)if(n[i]!=neutral[i])return 26;}
    auto bad=cuts;bad[7]=255;if(RemapReceivingDraw(100,bad,2280,2080,2000)!=100)return 27;
    if(AdaptiveTECap(2000,1700,1600)!=52||AdaptiveShift(2112,1700,1600)<7)return 32;
    if(AdaptiveShift(2447,2370,2318)>=AdaptiveShift(2447,2190,2000)||AdaptiveTECap(2447,2370,2318)>=AdaptiveTECap(2447,2190,2000)||AdaptiveShift(2280,2000,2100)!=AdaptiveShift(2280,2100,2000))return 31;
    const auto jump=AdaptiveJump(0x40401a,0x500123);if(jump[0]!=0xe9||jump[5]!=0x90||jump[6]!=0x90)return 28;
    unsigned fs=0,ss=0,dt=0;for(unsigned draw=0;draw<100;++draw){const auto p=SafetyPressureRole(draw);fs+=p==17;ss+=p==18;dt+=p==12;}
    if(fs!=6||ss!=6||dt!=88)return 29;
    const auto sj=SafetyPressureJump(0x409428,0x500000);if(sj[0]!=0xe9||sj[8]!=0x90)return 30;
    std::puts("Adaptive receiver draw: bounded relative and absolute talent, all 256 draws and untouched other roles verified.");
#else
    if(profile.size()!=Stock.size())return 23;
#endif
    if(Classify(0x494525,3,0)!=Pool::Receiver||Classify(0x494525,3,2)!=Pool::Other||
       Classify(0x494535,1,0)!=Pool::Other||Classify(0x49456d,1,0)!=Pool::Other||
       Classify(0x49459d,10,0)!=Pool::Pressure||Classify(0x494649,12,0)!=Pool::Defense||
       Classify(0x494744,16,0)!=Pool::Other)return 3;
    for(int v=-2550;v<=2550;++v){
        if(Scale(v,Pool::Other)!=v||Scale(v,Pool::Receiver)!=FloorDiv(v*3,2)||
           Scale(v,Pool::Pressure)!=FloorDiv(v*7,4)||Scale(v,Pool::Defense)!=FloorDiv(v*3,2))return 4;
    }
    for(int skill=0;skill<=255;++skill){
        if(Weight(skill,192,8,36,Pool::Receiver)<0||Weight(skill,200,8,17,Pool::Pressure)<0)return 5;
        if(skill&&Weight(skill,192,8,36,Pool::Receiver)<Weight(skill-1,192,8,36,Pool::Receiver))return 6;
    }
    const auto j=Redirect(0x407f75,0x501234);
    if(j[0]!=0xe9||j[10]!=0x90||j[11]!=InfluenceStock[11])return 7;
    if(Classify(0x494531,4,0)!=Pool::Other||ReceiverRedirect(0x404050,0x403dd0)!=ReceiverRoleStock)return 10;
    if(PassSelectionReturn(0xa639)||PassSelectionReturn(0x4fb0)||!PassSelectionReturn(0x500b)||!PassSelectionReturn(0x509c))return 14;
    unsigned secondary=0,receiving2=0,receiving3=0,receivingTE=0;
    for(unsigned draw=0;draw<100;++draw){
        secondary+=SecondaryReturn(draw,true);
        receiving2+=AlternateReceiveDepth(1,draw,true)==1;
        receiving3+=AlternateReceiveDepth(1,draw,true)==2;
        receivingTE+=AlternateReceiveDepth(4,draw,true)==1;
        if(AlternateReceiveDepth(1,draw,false)||AlternateReceiveDepth(4,draw,false)||
           AlternateReceiveDepth(3,draw,true)||AlternateReceiveDepth(4,draw,true)==2)return 11;
        if(SecondaryReturn(draw,false))return 8;
    }
    if(receiving2!=23||receiving3!=12||receivingTE!=24||secondary!=30||KickRedirect(0x4062fb,0x403dd0)!=KickRoleStock)return 9;
    for(int gain=-20;gain<=120;++gain)for(unsigned pos=0;pos<=21;++pos){
        const int q=QbRushGain(gain,pos);
        if(q!=(pos==0&&gain>0?(gain*7+4)/8:gain))return 12;
        for(int field=-50;field<=50;++field){
            const auto g=ReceiverGain(gain,pos,field);
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
            if(g!=(gain<=0||field<=-30?gain:pos==4?gain+(gain>=10?3:1):pos==1&&gain>=3?gain-1:gain))return 13;
#else
            if(g!=(gain<=0||field<=-30?gain:pos==4?gain+(gain>=10?2:1):pos==1&&gain>=3?gain-1:gain))return 13;
#endif
        }
    }
    {
        constexpr auto r=FullbackReplacementOrder(false,false);
        constexpr auto hb=FullbackReplacementOrder(true,false);
        constexpr auto te=FullbackReplacementOrder(true,true);
        if(r[0].formation!=2||r[0].depth!=1||r[1].depth!=2||r[2].depth!=0)return 15;
        if(hb[0].pos!=1||te[0].pos!=4||te[0].formation!=3||te[0].depth!=1)return 16;
        for(unsigned state=0;state<32;++state)for(bool pass:{false,true})for(bool teFirst:{false,true}){
            const auto order=FullbackReplacementOrder(pass,teFirst);
            auto slotIndex=[](OffensiveSlot x){return x.pos==1 ? x.depth : x.depth+3;};
            unsigned attempts=0;
            const auto actual=FullbackReplacement<unsigned>(pass,teFirst,[&](auto x){
                ++attempts;
                if((x.pos!=1&&x.pos!=4)||(!pass&&x.pos!=1))return 99u;
                const auto id=slotIndex(x);
                return state&(1u<<id)?id+1:0u;
            });
            unsigned expected=0, visits=0;
            while(visits<(pass?5u:3u)&&!expected){
                const auto id=slotIndex(order[visits++]);
                if(state&(1u<<id))expected=id+1;
            }
            if(attempts!=visits||actual!=expected)return 17;
        }
        if(Stock[31]!=2||Stock[32]!=0||Stock[85]!=2||Stock[86]!=0)return 18;
        std::puts("Legacy FB events: RB-only rush, balanced RB/TE targets, all availability combinations checked.");
    }
    std::puts("Allocation: slot-only base edits, distinct pool influence, signed arithmetic and redirect verified.");
}
