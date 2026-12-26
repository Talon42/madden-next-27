#include "../Source/ReplacementModel.h"
#include <cassert>
#include <iostream>
using namespace NewProgression;
static_assert(sizeof(State)==216,"Serialized state format changed");
// Independent rate-scaled Trial44 reference for Trial45.
static double Reference45(const State& s){
    if(s.pos==0||s.pos==2||s.pos==4||s.pos>=19)return 1.;
    if(s.rate<0)return s.ovr>=75&&s.ovr<=79?1.3:1.;
    if(s.rate==0)return 1.;
    double v=0.;
    switch(s.pos){
    case 6:v=-.30;break; case 11:v=-.25;break; case 10:v=.10;break;
    case 13:v=.12;break; case 14:v=.20;break; case 15:v=-.10;break;
    case 16:v=.05;break; case 17:v=-.05;break; case 18:v=.12;break;
    default:break;
    }
    auto up=[](int x,int a,int b){return x<=a?0.:x>=b?1.:double(x-a)/(b-a);};
    double multiplier=1.+v*up(s.ovr,76,86)*((s.pos==6||s.pos==11)?1.-up(s.ovr,91,96):1.);
    if(s.exp>=3&&s.exp<=7&&s.ovr>=75&&s.ovr<=84)multiplier*=1.15;
    if(s.exp>=4&&s.exp<=8&&s.pos!=6&&s.pos!=11&&s.pos!=12)
        multiplier*=1.+.35*up(s.ovr,88,93)*(1.-up(s.ovr,95,98));
    if(s.pos==18&&s.ovr<=79)multiplier*=1.12;
    return multiplier;
}

static double Reference48(const State& s){
    if(s.rate<=0.||s.pos<0||s.pos==2||s.pos>=19)return 1.;
    double weight=0.;
    if(s.ovr>75&&s.ovr<80)weight=(s.ovr-75)*.2;
    else if(s.ovr>=80&&s.ovr<=85)weight=1.;
    else if(s.ovr>85&&s.ovr<91)weight=(91-s.ovr)/6.;
    double life=s.exp<=3?1.:s.exp==4?.35:0.;
    double value=1.-.26*weight*life;
    if(s.pos==11||s.pos==14){
        double boost=s.ovr<75?0.:s.ovr<82?(s.ovr-75)/7.:1.;
        if(s.ovr>91)boost*=std::max(0.,(97-s.ovr)/6.);
        value*=1+.08*boost;
    }
    return value;
}
static double Reference46(const State& s){
    if(s.pos==2||s.pos>=19||s.pos<0||s.rate<=0.)return 1.;
    double v=0.;
    switch(s.pos){
    case 0:v=.10;break;case 1:v=.18;break;case 3:v=.06;break;case 4:v=.24;break;
    case 5:case 6:case 8:case 9:v=.192;break;case 7:v=.28;break;
    case 16:v=.12;break;case 17:case 18:v=.132;break;default:break;
    }
    double low=s.ovr<=65?0.:s.ovr>=73?1.:double(s.ovr-65)/8;
    double high=s.ovr<=84?1.:s.ovr>=91?0.:double(91-s.ovr)/7;
    double service=s.exp<3?1.:s.exp<5?.5:0.;
    double top=s.ovr>=95&&s.ovr<=98?1.+5.*double(s.ovr-94)/4:1.;
    return (1.+v*low*high*service)*top;
}
static Player ReferenceAge46(Player p,int year,std::uint64_t seed){
    Player v=p;Age(v,year,seed,true,45);
    const int pos=p.pos;
    if(pos!=3&&!(pos>=5&&pos<=11)&&!(pos>=13&&pos<=18))return v;
    auto k=Key(p,year+1);
    const double original=std::clamp(1.+.22*Z(seed,k,std::max(0,year+1-p.exp),50),.45,1.6);
    const double wear=std::clamp(original*(original<.8?.75:1.04),.35,1.65);
    double mob=.32,str=.22;
    switch(pos){
    case 3:case 10:case 11:mob=.44;break;
    case 13:case 14:case 15:mob=.40;break;
    case 16:mob=.46;break;case 17:case 18:mob=.42;break;default:break;
    }
    if(pos==10||pos==11)str=.37;else if(pos>=13&&pos<=15)str=.30;
    const int traits[]={1,2,3,15,0};
    for(int i=0;i<5;++i){
        const int onset=i==4?30:MobilityOnset(pos,true);
        const double loss=1.15*wear*std::min(4.,(i==4?str:mob)*std::max(0,p.age-onset));
        v.traits[traits[i]]=clampRating(p.traits[traits[i]]-static_cast<int>(loss+U(seed,k,year,60+i)));
    }
    if(pos>=5&&pos<=9)for(int i=0;i<2;++i){
        const double loss=wear*std::min(3.,.45*std::max(0,p.age-30));
        v.traits[13+i]=clampRating(p.traits[13+i]-static_cast<int>(loss+U(seed,k,year,80+i)));
    }
    return v;
}

int main(){
    for(int pos=0;pos<21;++pos)for(int ovr=70;ovr<=99;++ovr)for(int exp=0;exp<=12;++exp)for(double rate:{-1.,0.,1.}){State s{};s.pos=pos;s.ovr=ovr;s.exp=exp;s.rate=rate;assert(std::abs(Trial45LearningScale(s)-Reference45(s))<1e-12);}
    for(int pos=0;pos<21;++pos)for(int ovr=50;ovr<=99;++ovr)for(int exp=0;exp<=12;++exp)for(double rate:{-1.,0.,1.}){State x{};x.pos=pos;x.ovr=ovr;x.exp=exp;x.rate=rate;assert(std::abs(Trial46LearningScale(x)-Reference46(x))<1e-12);}
    for(int pos=0;pos<21;++pos){double sum=0.;for(const auto& slot:J3PositiveAllocation(pos)){assert(slot.trait>=0&&slot.trait<19);sum+=slot.share;}assert(std::abs(sum-1.)<1e-12);}
    for(int pos=0;pos<21;++pos)for(int ovr=50;ovr<=99;++ovr)for(int exp=0;exp<=12;++exp)for(double rate:{-1.,0.,1.}){State x{};x.pos=pos;x.ovr=ovr;x.exp=exp;x.rate=rate;assert(std::abs(Trial48LearningScale(x)-Reference48(x))<1e-12);}
    int tested=0;std::uint64_t digest=1469598103934665603ull,legacyDigest=digest,candidateDigest=digest,trial25Digest=digest,trial41Digest=digest,trial43Digest=digest,trial44Digest=digest,trial46Digest=digest,trial47Digest=digest,trial48Digest=digest,trial49Digest=digest,trial50Digest=digest;
    auto mix=[](std::uint64_t& h,int v){h^=static_cast<unsigned>(v);h*=1099511628211ull;};
    for(int pos=0;pos<21;++pos)if(pos!=2)
      for(int age:{22,25,29,33,38,45})
       for(int rating:{59,70,80,89,95,99})
        for(int depth=0;depth<4;++depth)
         for(std::uint64_t seed:{503,504,505}){
            int year=15,exp=std::max(0,age-22);
            Player p{};p.id=pos*100+age;p.poid=rating*7+depth;p.pos=pos;
            p.team=3;p.age=age;p.exp=exp;p.ovr=rating;p.depth=depth;p.traits.fill(rating);
            auto s=Start(p,year,seed);auto q=p;auto t=s;auto old=p;auto legacy=s;auto candidate=p;auto cs=s;auto previous=p;auto ps=s;auto last41=p;auto ls=s;auto last43=p;auto l43=s;auto independent=p;auto ir=s;auto last44=p;auto l44=s;auto reference45=p;auto r45=s;auto candidate46=p;auto c46=s;auto reference46=p;auto r46=s;auto candidate47=p;auto c47=s;auto candidate48=p;auto c48=s;auto candidate49=p;auto c49=s;auto candidate50=p;auto c50=s;
            r45.rate*=Reference45(s);
            r46.rate*=Reference46(s);
            if(pos==4&&ir.rate>0)ir.rate*=1-.60*std::clamp((rating-78)/10.,0.,1.);
            for(int stage=0;stage<=4;++stage){
                if(stage==2&&depth==3)continue;
                Evidence e{};e.scheduled=stage?4.:0.;
                if(stage)for(int g=0;g<4;++g)e.add(pos,20.+g,25.,{.5*g,.2*g,-.02*g},82.,85.);
                assert(Book(p,s,stage,e,seed));
                assert(BookGrade(q,t,stage,e.load,e.residual(t,q.depth),seed));
                assert(BookGrade(old,legacy,stage,e.load,e.residual(legacy,old.depth),seed,false,true,false));
                assert(Book(candidate,cs,stage,e,seed,45));
                assert(Book(candidate46,c46,stage,e,seed,46));
                assert(Book(candidate47,c47,stage,e,seed,47));
                assert(Book(candidate48,c48,stage,e,seed,48));
                assert(Book(candidate49,c49,stage,e,seed,49));
                assert(Book(candidate50,c50,stage,e,seed,50));
                assert(c50.performance==c49.performance);
                if(pos>=19)assert(candidate50.traits==candidate49.traits);
                if(PairMate(pos)!=pos){
                    State left=c50,right=c50;right.pos=PairMate(pos);
                    assert(PairRaw(left,50)==PairRaw(right,50));
                    const auto la=PairedAllocation(pos,50),ra=PairedAllocation(right.pos,50);
                    for(int j=0;j<4;++j)assert(la[j].trait==ra[j].trait&&la[j].share==ra[j].share);
                }
                for(int v:candidate50.traits){assert(v>=0&&v<=99);mix(trial50Digest,v);}mix(trial50Digest,c50.performance);
                assert(c49.performance==c48.performance);
                if(pos>=19)assert(candidate49.traits==candidate48.traits);
                if(PairMate(pos)!=pos){
                    State left=c49,right=c49;right.pos=PairMate(pos);
                    assert(PairRaw(left)==PairRaw(right));
                    const auto la=PairedAllocation(pos),ra=PairedAllocation(right.pos);
                    for(int j=0;j<4;++j){assert(la[j].trait==ra[j].trait&&la[j].share==ra[j].share);}
                }
                for(int v:candidate49.traits){assert(v>=0&&v<=99);mix(trial49Digest,v);}mix(trial49Digest,c49.performance);

                assert(c48.performance==c47.performance);
                if(pos>=19||c48.rate<=0.||Trial48LearningScale(c48)==1.)assert(candidate48.traits==candidate47.traits);
                for(int v:candidate48.traits){assert(v>=0&&v<=99);mix(trial48Digest,v);}mix(trial48Digest,c48.performance);
                if(pos>=19)assert(candidate47.traits==candidate46.traits);
                for(int v:candidate47.traits){assert(v>=0&&v<=99);mix(trial47Digest,v);}mix(trial47Digest,c47.performance);
                assert(Book(reference46,r46,stage,e,seed,45));
                assert(candidate46.traits==reference46.traits&&c46.last==r46.last&&c46.performance==r46.performance);
                for(int v:candidate46.traits)mix(trial46Digest,v);mix(trial46Digest,c46.performance);
                assert(Book(previous,ps,stage,e,seed,25));
                assert(Book(last41,ls,stage,e,seed,41));
                assert(Book(last43,l43,stage,e,seed,43));
                assert(Book(independent,ir,stage,e,seed,43));
                assert(Book(last44,l44,stage,e,seed,44));
                assert(Book(reference45,r45,stage,e,seed,44));
                assert(last44.traits==independent.traits&&l44.last==ir.last&&l44.performance==ir.performance);
                assert(candidate.traits==reference45.traits&&cs.last==r45.last&&cs.performance==r45.performance);
                if(pos!=4||rating<=78||l43.rate<=0)assert(last44.traits==last43.traits&&l44.last==l43.last&&l44.performance==l43.performance);
                if(pos==0||pos==4||pos>=19)assert(candidate.traits==last44.traits&&cs.last==l44.last&&cs.performance==l44.performance);
                for(int v:last44.traits)mix(trial44Digest,v);mix(trial44Digest,l44.performance);
                for(int v:last43.traits)mix(trial43Digest,v);mix(trial43Digest,l43.performance);
                if(pos>=19)assert(candidate.traits==last41.traits&&cs.last==ls.last&&cs.performance==ls.performance);
                for(int v:last41.traits)mix(trial41Digest,v);mix(trial41Digest,ls.performance);
                for(int v:previous.traits)mix(trial25Digest,v);
                mix(trial25Digest,ps.performance);
                for(int v:candidate.traits){assert(v>=0&&v<=99);mix(candidateDigest,v);}
                mix(candidateDigest,cs.performance);
                assert(p.traits==q.traits&&s.last==t.last&&s.stage==t.stage&&s.performance==t.performance);
                for(int v:p.traits){assert(v>=0&&v<=99);mix(digest,v);}
                for(int v:old.traits)mix(legacyDigest,v);
                mix(digest,s.performance);mix(legacyDigest,legacy.performance);
            }
            ++p.age;++p.exp;++old.age;++old.exp;Age(p,year,seed);Age(old,year,seed,false);for(int v:p.traits)mix(digest,v);for(int v:old.traits)mix(legacyDigest,v);
            ++candidate46.age;++candidate46.exp;auto aged=ReferenceAge46(candidate46,year,seed);Age(candidate46,year,seed,true,46);assert(candidate46.traits==aged.traits);for(int v:candidate46.traits)mix(trial46Digest,v);
            ++candidate47.age;++candidate47.exp;auto priorAge47=candidate47;Age(priorAge47,year,seed,true,46);Age(candidate47,year,seed,true,47);if(pos==0||pos>=19)assert(candidate47.traits==priorAge47.traits);for(int v:candidate47.traits)mix(trial47Digest,v);
            ++candidate49.age;++candidate49.exp;auto before49=candidate49;Age(candidate49,year,seed,true,49);Age(before49,year,seed,true,48);
            if(pos!=1&&pos!=10&&pos!=11&&pos!=16&&pos!=17&&pos!=18)assert(candidate49.traits==before49.traits);
            if(PairMate(pos)!=pos){auto twin=before49;twin.pos=PairMate(pos);auto natural=before49;
                Age(twin,year,seed,true,49);Age(natural,year,seed,true,49);assert(twin.traits==natural.traits);}
            for(int v:candidate49.traits)mix(trial49Digest,v);
            ++candidate50.age;++candidate50.exp;auto before50=candidate50;Age(candidate50,year,seed,true,50);Age(before50,year,seed,true,49);
            if(pos>=19)assert(candidate50.traits==before50.traits);
            if(PairMate(pos)!=pos){auto twin=before50;twin.pos=PairMate(pos);auto natural=before50;
                Age(twin,year,seed,true,50);Age(natural,year,seed,true,50);assert(twin.traits==natural.traits);}
            for(int v:candidate50.traits)mix(trial50Digest,v);
            ++candidate48.age;++candidate48.exp;auto oldAge48=candidate48;Age(oldAge48,year,seed,true,47);Age(candidate48,year,seed,true,48);assert(candidate48.traits==oldAge48.traits);for(int v:candidate48.traits)mix(trial48Digest,v);
            ++tested;
         }
    assert(legacyDigest==0xcb4858416b7c36c2ull);
    assert(digest==0xf41e002283cea7d3ull);
    assert(trial25Digest==0x35d4a3dd06f3ca1aull);
    assert(trial41Digest==0x8fc6b05540bb3b58ull);
    assert(trial43Digest==0xd4820691231adcb8ull);
    assert(trial44Digest==0x438d1e641dcf7768ull);
    assert(candidateDigest==0x58887cd2eedf71bdull);
    assert(trial46Digest==0x66987ef455bb1bfeull);
    assert(trial47Digest==0x907e31c465ee52c2ull);
    assert(trial48Digest==0x66dc27302519dcb9ull);
    assert(trial49Digest==0xfb5e6daacd99ffaaull);
    std::cout<<"candidate50 digest "<<std::hex<<trial50Digest<<"; candidate49 digest "<<std::hex<<trial49Digest<<"; candidate48 digest "<<std::hex<<trial48Digest<<"; candidate47 digest "<<std::hex<<trial47Digest<<"; candidate46 digest "<<std::hex<<trial46Digest<<"; candidate45 digest "<<std::hex<<candidateDigest<<"; legacy digest "<<std::hex<<legacyDigest<<std::dec<<"; "<<tested<<" shared vectors, state bytes "<<sizeof(State)<<", exact integer digest "<<std::hex<<digest<<"\n";
}


