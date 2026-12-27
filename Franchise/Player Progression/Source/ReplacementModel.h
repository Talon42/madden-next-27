#pragma once
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>

namespace NewProgression {
using Traits=std::array<int,19>;
constexpr int Aw=4, Sta=17, Inj=18;
inline constexpr int Tech[21]={8,11,4,5,5,13,13,13,13,13,12,12,12,12,12,12,4,4,4,10,10};
inline constexpr int Second[21]={8,6,4,5,14,14,14,14,14,14,12,12,12,12,12,12,5,12,12,10,10};
struct SkillShare {int trait; double share;};
using SkillAllocation=std::array<SkillShare,4>;
inline constexpr SkillAllocation Allocation(int pos,bool expanded=true,int calibration=0){
    if(calibration>=31){
        if(pos==3)return {{{Aw,.40},{5,.45},{11,.10},{6,.05}}};
        if(pos==7)return {{{Aw,.35},{13,.30},{14,.35},{0,0.}}};
        if(pos==16)return {{{Aw,.65},{12,.25},{5,.10},{0,0.}}};
        if(pos==19)return {{{Aw,.35},{10,.40},{9,.25},{0,0.}}};
        if(pos==20)return {{{Aw,.20},{10,.45},{9,.35},{0,0.}}};
    }
    if(calibration>=2){
        if(pos==3)return {{{Aw,.50},{5,.35},{11,.10},{6,.05}}};
        if(pos==4)return {{{Aw,.35},{5,.40},{14,.25},{0,0.}}};
        if(pos==16)return {{{Aw,.55},{12,.25},{5,.20},{0,0.}}};
        if(pos==17||pos==18)return {{{Aw,.60},{12,.23},{5,.17},{0,0.}}};
        if(pos==19)return {{{Aw,.45},{10,.35},{9,.20},{0,0.}}};
        if(pos==20)return {{{Aw,.25},{10,.45},{9,.30},{0,0.}}};
    }
    if(expanded){
        // Keep each developmental budget at 100%; add small complementary skills.
        if(pos==1)return {{{Aw,.42},{11,.30},{6,.20},{5,.08}}};
        if(pos==3)return {{{Aw,.40},{5,.45},{11,.10},{6,.05}}};
        if(pos==16)return {{{Aw,.65},{12,.25},{5,.10},{0,0.}}};
        if(pos==17||pos==18)return {{{Aw,.70},{12,.23},{5,.07},{0,0.}}};
    }
    return {{{Aw,.45},{Tech[pos],.32},{Second[pos],.23},{0,0.}}};
}
// Trial43/J3: only positive positional learning is redistributed. Losses and
// specialist development keep the Trial41 allocation and rate exactly.
inline constexpr SkillAllocation J3PositiveAllocation(int pos){
    switch(pos){
    case 0:return {{{Aw,.60},{8,.23},{8,.17},{0,0.}}};
    case 3:return {{{Aw,.50},{5,.35},{11,.10},{6,.05}}};
    case 4:return {{{Aw,.70},{5,.20},{14,.10},{0,0.}}};
    case 5:case 9:return {{{Aw,.50},{13,.30},{14,.20},{0,0.}}};
    case 6:return {{{Aw,.65},{13,.21},{14,.14},{0,0.}}};
    case 7:return {{{Aw,.48},{13,.25},{14,.27},{0,0.}}};
    case 8:return {{{Aw,.55},{13,.27},{14,.18},{0,0.}}};
    case 10:case 15:return {{{Aw,.65},{12,.20},{12,.15},{0,0.}}};
    case 11:case 12:case 13:return {{{Aw,.60},{12,.23},{12,.17},{0,0.}}};
    case 14:return {{{Aw,.55},{12,.26},{12,.19},{0,0.}}};
    case 16:return {{{Aw,.60},{12,.22},{5,.18},{0,0.}}};
    case 17:case 18:return {{{Aw,.55},{12,.20},{5,.25},{0,0.}}};
    default:return Allocation(pos,true,41);
    }
}
inline constexpr double J3PositiveScale[21]={1.,.89,1.,1.05,1.85,1.15,1.28,1.15,1.08,.90,1.20,1.15,1.,1.,1.22,1.,.95,1.,1.,1.,1.};
inline constexpr int Group[21]={0,1,2,3,4,5,6,7,6,5,8,8,9,10,11,10,12,13,14,15,16};
struct Fit {double mean[3],sd[3],keep[3],xmean[17],xsd[17],coef[17],intercept,residualSd,learningScale;};
inline constexpr Fit Fits[21]={
#include "ReplacementFit.inc"
};
struct Player {
    int id{},poid{},team{},pos{},age{},exp{},ovr{},tendency{},depth{99};
    Traits traits{};
};
inline int clampRating(int x) {return std::clamp(x,0,99);}
inline std::uint64_t Mix(std::uint64_t x) {
    x+=0x9e3779b97f4a7c15ull;x=(x^(x>>30))*0xbf58476d1ce4e5b9ull;
    x=(x^(x>>27))*0x94d049bb133111ebull;return x^(x>>31);
}
inline std::uint64_t Key(const Player& p,int year) {
    auto k=Mix(static_cast<unsigned>(p.id));k=Mix(k^static_cast<unsigned>(p.poid));
    k=Mix(k^static_cast<unsigned>(year-p.age));return Mix(k^static_cast<unsigned>(year-p.exp));
}
inline double U(std::uint64_t seed,std::uint64_t key,int yr,unsigned tag) {
    auto x=Mix(seed^key);
    x=Mix(x^static_cast<std::uint64_t>(static_cast<unsigned>(yr)));
    x=Mix(x^static_cast<std::uint64_t>(tag));
    return (static_cast<double>(x>>11)+.5)/9007199254740992.;
}
inline double Z(std::uint64_t seed,std::uint64_t key,int yr,unsigned tag) {
    return std::sqrt(-2*std::log(U(seed,key,yr,tag)))*std::cos(6.283185307179586*U(seed,key,yr,tag+1));
}
inline int SR(double x,double u) {return (x<0?-1:1)*static_cast<int>(std::floor(std::abs(x)+u));}
inline double Learning(std::uint64_t seed,std::uint64_t k,int year,int service) {
    const int first=std::max(0,year-service);
    double z=Z(seed,k,first,10);
    for(int y=first+1;y<=year;++y)z=.72*z+std::sqrt(1-.72*.72)*Z(seed,k,y,12);
    return z;
}
struct State {
    std::uint64_t key{};int year{-1},pos{},age{},exp{},ovr{},stage{-1};
    Traits base{},last{};
    double work{},score{},rate{};
    int performance{};
};
// Trial 45: rating-dependent positional balance and modest prime differentiation.
// This scales ordinary learning only; allocations, exceptional credit and aging stay pinned.
inline double Trial45LearningScale(const State& s){
    if(s.pos<=0||s.pos==2||s.pos==4||s.pos>=19||s.rate==0.)return 1.;
    if(s.rate<0.)return s.ovr>=75&&s.ovr<80?1.30:1.;
    constexpr double factor[19]={1.,1.,1.,1.,1.,1.,.70,1.,1.,1.,1.10,.75,1.,1.12,1.20,.90,1.05,.95,1.12};
    const double ramp=std::clamp((s.ovr-76)/10.,0.,1.);
    const double fade=s.pos==6||s.pos==11?1-std::clamp((s.ovr-91)/5.,0.,1.):1.;
    double scale=1+(factor[s.pos]-1)*ramp*fade;
    if(s.exp>=3&&s.exp<=7&&s.ovr>=75&&s.ovr<85)scale*=1.15;
    if(s.exp>=4&&s.exp<=8&&s.pos!=6&&s.pos!=11&&s.pos!=12)
        scale*=1+.35*std::clamp((s.ovr-88)/5.,0.,1.)*(1-std::clamp((s.ovr-95)/3.,0.,1.));
    if(s.pos==18&&s.ovr<80)scale*=1.12;
    return scale;
}

inline double Trial46LearningScale(const State& s){
    if(s.rate<=0.||s.pos<0||s.pos==2||s.pos>=19)return 1.;
    constexpr double early[19]={.10,.18,0.,.06,.24,.192,.192,.28,.192,.192,0.,0.,0.,0.,0.,0.,.12,.132,.132};
    const double ramp=std::clamp((s.ovr-65)/8.,0.,1.)*std::clamp((91-s.ovr)/7.,0.,1.);
    const double life=s.exp<=2?1.:s.exp<=4?.5:0.;
    const double tail=s.ovr>94&&s.ovr<99?1.+5.*std::clamp((s.ovr-94)/4.,0.,1.):1.;
    return (1.+early[s.pos]*ramp*life)*tail;
}

// Trial47: selected composition-sweep Candidate82. Positive ordinary learning only.
inline double Trial47LearningScale(const State& s){
    if(s.rate<=0.||s.pos<0||s.pos==2||s.pos>=19)return 1.;
    const double life=s.exp==0?.30:s.exp<=3?1.:s.exp==4?.20:0.;
    const double ramp=std::clamp((s.ovr-64)/6.,0.,1.)*std::clamp((81-s.ovr)/7.,0.,1.);
    const double posBoost=s.pos==0?.5:(s.pos==3||s.pos==4?.65:1.);
    double scale=1.+.65*posBoost*ramp*life;
    if(s.exp<=3&&s.pos!=0)
        scale*=1.-.15*std::clamp((s.ovr-83)/7.,0.,1.)*(1.-std::clamp((s.ovr-94)/4.,0.,1.));
    if(s.pos==3||s.pos==4){
        const double cut=s.pos==3?.25:.30;
        scale*=1.-cut*std::clamp((s.ovr-80)/8.,0.,1.)*(1.-std::clamp((s.ovr-94)/3.,0.,1.));
    }
    if(s.pos==6){
        const double ramp2=std::clamp((s.ovr-76)/10.,0.,1.);
        const double fade=1.-std::clamp((s.ovr-91)/5.,0.,1.);
        scale*=(1.-.10*ramp2*fade)/(1.-.30*ramp2*fade);
    }
    return scale;
}


// Trial48: selected Candidate124; narrow young starter-to-elite brake.
// No changes to ordinary negative learning, performance awards or annual aging.
inline double Trial48LearningScale(const State& s){
    if(s.rate<=0.||s.pos<0||s.pos==2||s.pos>=19)return 1.;
    const double stage=s.exp<=3?1.:s.exp==4?.35:0.;
    const double window=std::clamp((s.ovr-75)/5.,0.,1.)*(1.-std::clamp((s.ovr-85)/6.,0.,1.));
    double scale=1.-.26*window*stage;
    if(s.pos==11||s.pos==14)
        scale*=1+.08*std::clamp((s.ovr-75)/7.,0.,1.)*(1.-std::clamp((s.ovr-91)/6.,0.,1.));
    return scale;
}

struct Evidence {
    double load{},op{},games{},scheduled{},qsum{},opponent{},own{};
    void add(int pos,double opportunities,double cap,const std::array<double,3>& quality,double opp,double unit) {
        double w=std::clamp(opportunities/cap,0.,1.);const auto& f=Fits[pos];
        double q=0,n=0;
        for(int i=0;i<3;++i)if(f.keep[i]){q+=std::clamp((quality[i]-f.mean[i])/f.sd[i],-2.,2.);++n;}
        if(n>0)q/=n;
        load+=w;op+=opportunities;++games;qsum+=w*q;opponent+=w*opp;own+=w*unit;
    }
    double residual(const State& s,int depth)const {
        if(load<=0 || scheduled<=0) return 0;
        const auto& f=Fits[s.pos];if(f.residualSd<=0)return 0;
        double r=s.ovr-80,y=s.age-26;
        double x[17]={r,r*r,y,y*y,static_cast<double>(s.exp),depth==0?1.:0.,depth==1?1.:0.,depth==2?1.:0.,
            load,load*load,op,op*op,games/scheduled,r*load,scheduled,opponent/load,own/load};
        double pred=f.intercept;
        for(int i=0;i<17;++i)pred+=(x[i]-f.xmean[i])/f.xsd[i]*f.coef[i];
        return std::clamp((qsum/load-pred)/f.residualSd,-2.,2.);
    }
};
inline State Start(Player& p,int year,std::uint64_t seed) {
    State s{};s.key=Key(p,year);s.year=year;s.pos=p.pos;s.age=p.age;s.exp=p.exp;s.ovr=p.ovr;
    const double z=Learning(seed,s.key,year,p.exp);
    double factor=std::clamp(-.75+2.2*z+Z(seed,s.key,year,20),-.12,4.);
    if(p.pos==0)factor=std::max(.45,factor);
    double tau=.76*(p.pos==1?2.:(p.pos==0||(p.pos>=5&&p.pos<=9)||p.pos>=19)?3.7:2.8);
    double f=std::exp(-p.exp/tau)-std::exp(-(p.exp+1)/tau);
    if(p.exp==0)f*=.65;else if(p.exp==1)f*=1+.35*std::exp(1/tau);
    if(p.exp>=3&&p.exp<7&&p.ovr<85&&z>.5)f+=.035;
    s.rate=24*f*std::exp(-.13*std::max(0,p.age-27))*factor*Fits[p.pos].learningScale;
    const int cond=SR(std::min(7.,std::max(0,80-p.traits[Sta])*.28)*std::max(0.,1-p.exp/6.),U(seed,s.key,year,25));
    p.traits[Sta]=clampRating(p.traits[Sta]+cond);
    s.base=p.traits;s.last.fill(0);return s;
}
inline double RawLearning48(const State& s,int calibration){
    double raw=s.rate*s.work;
    // Offline candidate comparisons only; calibration zero is the pinned live control.
    if(calibration>=3&&calibration<=6){
        const bool weak=s.pos==3||s.pos==4||s.pos==5||s.pos==10||s.pos==16||s.pos==17||s.pos==20;
        const double prime=calibration==6?2.1:1.8;
        if(raw<0&&s.exp<=7)raw*=calibration>=5?5.:3.;
        if(raw>0&&weak&&s.exp>=3&&s.exp<=7&&s.ovr>=80)raw*=prime;
        if(calibration>=4&&raw>0&&s.exp<3)
            raw*=1-(calibration==4?.25:.15)*std::clamp((s.ovr-76)/12.,0.,1.);
        if(calibration>=5&&raw>0&&s.exp>=3&&s.exp<=7&&s.ovr<74)raw*=.8;
        if(calibration==6&&raw>0&&s.exp>=3&&s.exp<=7&&s.ovr>=85&&!weak)raw*=1.25;
    }
    if(calibration>=7&&calibration<=10){
        const bool need=s.pos==3||s.pos==5||s.pos==10||s.pos==17||s.pos==20;
        const bool excess=s.pos==7||s.pos==14||s.pos==15||s.pos==18||s.pos==19;
        // Avoid accelerating already adequate strengths; distinguish the tail
        // from ordinary development with the player's current career stage.
        if(raw<0&&s.exp<=7)raw*=calibration==9?6.:4.;
        if(raw>0){
            if(s.exp<3)raw*=1-.24*std::clamp((s.ovr-76)/12.,0.,1.);
            if(s.exp>=3&&s.exp<=7&&s.ovr>=80){
                double tail=s.ovr>=85?(calibration==8?2.45:2.0):1.25;
                if(need)tail*=1.25;
                if(s.pos==16||s.pos==4)tail=std::min(tail,1.3);
                if(excess)tail=std::min(tail,1.0);
                raw*=tail;
            }
            if(s.exp>=3&&s.exp<=7&&s.ovr<74)raw*=.8;
            if(calibration==10&&s.exp>=8&&s.ovr>=88&&need)raw*=2.;
        }
    }
    if(calibration>=11&&calibration<=14){
        const bool need=s.pos==3||s.pos==5||s.pos==10||s.pos==17||s.pos==20;
        const bool excess=s.pos==7||s.pos==13||s.pos==14||s.pos==15||s.pos==18||s.pos==19;
        if(raw<0&&s.exp<=7)raw*=calibration==13?5.:3.8;
        if(raw>0){
            // Early high ratings are established talent, not a reason to
            // accelerate further. Redistribute opportunity towards prime.
            if(s.exp<=3) raw*=1-.38*std::clamp((s.ovr-75)/15.,0.,1.);
            if(s.exp>=4&&s.exp<=8){
                double tail=s.ovr>=85?(calibration==12?3.0:2.5):s.ovr>=80?1.4:1.;
                if(need)tail*=1.20;
                if(s.pos==16||s.pos==4)tail=std::min(tail,1.5);
                if(excess)tail=std::min(tail,1.0);
                raw*=tail;
            }
            if(s.exp>=3&&s.exp<=7&&s.ovr<74)raw*=.85;
            if(calibration==14&&s.exp<=3&&s.ovr<80)raw*=.85;
        }
    }
    if(calibration>=15&&calibration<=18){
        const bool need=s.pos==3||s.pos==5||s.pos==10||s.pos==17||s.pos==20;
        const bool excess=s.pos==7||s.pos==14||s.pos==15||s.pos==18||s.pos==19;
        if(raw<0&&s.exp<=7)raw*=calibration==17?5.:3.5;
        if(raw>0){
            if(s.exp<=2)raw*=1-.22*std::clamp((s.ovr-76)/12.,0.,1.);
            if(s.exp>=3&&s.exp<=8){
                double high=calibration==16?4.0:calibration==18?3.5:3.0;
                double tail=1+(high-1)*std::clamp((s.ovr-86)/6.,0.,1.);
                if(need)tail=std::max(tail,1.35);
                if(s.pos==16||s.pos==4)tail=std::min(tail,1.35);
                if(excess||s.pos==0)tail=std::min(tail,1.0);
                raw*=tail;
            }
            if(calibration==18&&s.exp>=3&&s.exp<=8&&s.ovr<80)raw*=.85;
        }
    }
    if(calibration>=19){
        const bool need=s.pos==3||s.pos==5||s.pos==10||s.pos==17||s.pos==20;
        const bool excess=s.pos==7||s.pos==14||s.pos==15||s.pos==18||s.pos==19;
        if(raw<0&&s.exp<=7)raw*=calibration==22?5.5:(calibration==25||calibration>=31)?3.5:4.5;
        // Trial31: position-family adjustments, preserving QB/ordinary aging.
        constexpr double gain[21]={1.,.95,1.,1.20,.90,.90,1.,1.10,.95,.85,1.,1.,.83,.82,.82,.82,1.24,.97,1.15,1.08,1.15};
        if(raw>0){
            if(calibration>=31&&s.pos!=0&&!(s.exp>=3&&s.exp<=8))
                raw*=1+.5*(gain[s.pos]-1.);
            if(s.exp<=2)raw*=1-.22*std::clamp((s.ovr-76)/12.,0.,1.);
            if(s.exp>=3&&s.exp<=8){
                double high=calibration==21?3.5:calibration==23?4.2:calibration==24?4.2:(calibration==25||calibration>=31)?3.8:3.0;
                double tail=1+(high-1)*std::clamp((s.ovr-86)/5.,0.,1.);
                if(need)tail=std::max(tail,calibration==20?1.65:1.35);
                if(s.pos==16||s.pos==4)tail=std::min(tail,1.35);
                if(excess||s.pos==0)tail=std::min(tail,1.0);
                if(s.ovr>=95)tail=std::min(tail,calibration==23?1.8:calibration==24?2.3:(calibration==25||calibration>=31)?1.7:1.15);
                if(calibration>=31){
                    tail*=gain[s.pos];
                    if(s.ovr>=90&&s.pos!=0)
                        tail*=1-.20*std::clamp((s.ovr-90)/5.,0.,1.);
                }
                raw*=tail;
            }
        }
    }
    if(calibration>=41&&raw>0&&s.pos!=0){
        if(s.exp<=2)raw*=1-(calibration==42?.15:.10)*std::clamp((s.ovr-78)/10.,0.,1.);
        raw*=1-(calibration==42?.55:.40)*std::clamp((s.ovr-94)/4.,0.,1.);
    }
    if(calibration>=31&&raw<0&&s.exp<=7&&s.pos!=0)
        raw*=1+.65*std::clamp((85-s.ovr)/10.,0.,1.);
    if(calibration>=43&&raw>0&&s.pos<19){
        const double elite=s.pos==4?.23:s.pos==16?.15:0.;
        raw=raw*J3PositiveScale[s.pos]
            *(1-.10*std::clamp((s.ovr-85)/10.,0.,1.)*(s.exp<=3))
            *(1-elite*std::clamp((s.ovr-88)/7.,0.,1.));
        raw=raw*(1-.12*std::clamp((s.ovr-84)/9.,0.,1.)*(s.exp<=2));
    }
    // Trial44: preserve developing tight ends and exceptional performance credit.
    // Taper only positive learning from 78 OVR to 88 OVR.
    if(calibration>=44&&raw>0&&s.pos==4)
        raw*=1-.60*std::clamp((s.ovr-78)/10.,0.,1.);
    if(calibration>=45)raw*=Trial45LearningScale(s);
    if(calibration>=46)raw*=Trial46LearningScale(s);
    if(calibration>=47)raw*=Trial47LearningScale(s);
    if(calibration>=48)raw*=Trial48LearningScale(s);
    return raw;
}
inline int PairMate(int pos){
    switch(pos){case 5:return 9;case 9:return 5;case 6:return 8;case 8:return 6;case 10:return 11;case 11:return 10;case 13:return 15;case 15:return 13;default:return pos;}
}
struct PairArm {double ot,mlb,de,hb,cb,qb,low,age,tail,neg;};
// Trial49 = research Candidate171; the table of rejected research arms is not shipped.
inline constexpr PairArm Trial49Arm{1.50,2.00,.90,.66,.82,.85,.20,.13,.45,.22};
struct CompositionArm50 {double ot,mlb,hb,qb,wr,te,fs,mid,age,otAw,dt;};
// Candidate192 composition, with the separately validated Candidate219 career curve.
inline constexpr CompositionArm50 Candidate50(int calibration){
    if(calibration>=55)return {1.90,2.05,.90,.72,1.06,.96,.72,.12,.30,.40,1.30};
    if(calibration>=54)return {1.90,2.05,.90,.72,1.06,.88,.72,.12,.30,.40,1.20};
    if(calibration>=51)return {1.90,2.05,.90,.72,.98,.96,.72,.12,.30,.40,1.30};
    return calibration>=50?CompositionArm50{2.05,1.65,.85,.72,.98,.96,.72,.12,.16,.40,1.15}:
        CompositionArm50{1.50,2.00,.66,.85,1.,1.,1.,0.,0.,.50,1.};
}
struct CareerAgeArm {double youngQ,oldQ,accuracy,power,youngSkill,oldSkill,techAge;};
// Trial50 = research Candidate219; independently sampled on two archive supplies.
inline constexpr CareerAgeArm CareerAgeTune(int calibration){
    return calibration>=50?CareerAgeArm{.55,.75,1.05,.28,.05,.20,.25}:
        CareerAgeArm{0.,0.,0.,0.,0.,0.,0.};
}
inline double CareerAgePositive(const State& s,int cal){
    const auto a=CareerAgeTune(cal);
    const double ramp=std::clamp((s.ovr-65)/13.,0.,1.);
    // Opportunity and individual learning already enter raw; reweight age of
    // existing positive growth only, not negative performance or awareness.
    if(s.pos==0){
        const double young=std::clamp((6-s.exp)/3.,0.,1.)*std::clamp((28-s.age)/3.,0.,1.);
        const double veteran=cal>=50?std::max(std::clamp((s.exp-3)/4.,0.,1.),std::clamp((s.age-26)/5.,0.,1.)):std::clamp((s.age-28)/5.,0.,1.);
        return (1.+a.youngQ*young*ramp)*(1.-a.oldQ*veteran*ramp);
    }
    // Skill/coverage/pressure rooms with older elite profiles. Do not affect
    // tackles, guards, centers, tight ends or interior defenders already young.
    if(s.pos==1||s.pos==3||s.pos==10||s.pos==11||s.pos==14||s.pos==16||s.pos==17||s.pos==18){
        const double young=std::clamp((6-s.exp)/3.,0.,1.)*std::clamp((27-s.age)/3.,0.,1.);
        const double veteran=cal>=50?std::clamp((s.age-(s.pos==1?24:26))/4.,0.,1.):std::clamp((s.age-(s.pos==1?26:28))/4.,0.,1.);
        if(cal>=50&&s.pos==1)return 1.;
        double youthScale=(cal>=50&&s.pos==14)?0.:a.youngSkill;
        return (1.+youthScale*young*ramp)*(1.-a.oldSkill*veteran*ramp);
    }
    return 1.;
}
inline double PairRaw(const State& s,int calibration=49){
    auto raw=RawLearning48(s,48);auto other=s;other.pos=PairMate(s.pos);
    if(other.pos!=s.pos)raw=.5*(raw+RawLearning48(other,48));
    const auto a=Trial49Arm;
    const auto cand=Candidate50(calibration);
    if(raw>0&&s.pos<19){
       double tune=1.;
       if(s.pos==5||s.pos==9)tune=cand.ot;
       else if(s.pos==14)tune=cand.mlb;
       else if(s.pos==10||s.pos==11)tune=calibration>=51?1.35:a.de;
       else if(s.pos==1)tune=cand.hb;
       else if(s.pos==16)tune=calibration>=55?.79:calibration>=54?.76:a.cb;
       else if(s.pos==0)tune=cand.qb;
       else if(s.pos==3)tune=cand.wr;
       else if(s.pos==4)tune=cand.te;
       else if(s.pos==17)tune=cand.fs;
       else if(s.pos==18&&calibration>=51)tune=.78;
       else if(s.pos==12)tune=cand.dt;
       // Concentrate on starter/elite development; do not nerf younger backups.
       const double ramp=std::clamp((s.ovr-74)/9.,0.,1.);
       const double ceiling=1.-.5*std::clamp((s.ovr-94)/4.,0.,1.);
       raw*=1.+(tune-1.)*ramp*ceiling;
       if(calibration>=50&&s.pos!=1&&s.pos!=5&&s.pos!=9&&s.exp<=4)
           raw*=1.-cand.mid*std::clamp((s.ovr-62)/3.,0.,1.)*std::clamp((75-s.ovr)/5.,0.,1.);
       // Small extra low-rating experience growth, only young; no specialist changes.
       if(s.exp<=3)raw*=1.+a.low*std::clamp((s.ovr-54)/6.,0.,1.)*std::clamp((72-s.ovr)/7.,0.,1.);
       if(s.ovr>=91&&s.ovr<99)raw*=1.+a.tail*std::clamp((s.ovr-91)/6.,0.,1.);
       if(calibration>=50)raw*=CareerAgePositive(s,calibration);
       // Trial65: limit positive upper-mid/elite development; keep rare 99 progression.
       if(calibration>=65){
          const double upperRamp=std::clamp((s.ovr-84)/10.,0.,1.);
          double cut=0.;
          if(s.pos==0)cut=.40;
          else if(s.pos==1)cut=.18;
          else if(s.pos==3)cut=.08;
          else if(s.pos==10||s.pos==11)cut=.22;
          else if(s.pos==17)cut=.20;
          const double fade=std::clamp((99-s.ovr)/5.,0.,1.);
          raw*=1.-cut*upperRamp*fade;
       }

    }
    if(raw<0&&s.pos<19&&s.exp<=7)raw*=1.-a.neg*std::clamp((s.ovr-50)/10.,0.,1.)*std::clamp((74-s.ovr)/9.,0.,1.);
    return raw;
}
inline SkillAllocation PairedAllocation(int pos,int calibration=49){
   if(calibration>=50&&(pos==5||pos==9)){auto a=Candidate50(calibration).otAw;return {{{Aw,a},{13,(1.-a)*.60},{14,(1.-a)*.40},{0,0.}}};}
   if(pos==6||pos==8)return {{{Aw,.60},{13,.24},{14,.16},{0,0.}}};
   if(pos==10||pos==11||pos==13||pos==15)return {{{Aw,.625},{12,.215},{12,.16},{0,0.}}};
   return J3PositiveAllocation(pos);
}

// Stage 0=preseason, 1/2/3=regular windows, 4=first supported postseason.
// A returning free agent may have skipped stages. Advance without granting
// practice or performance credit for the missed windows. Never replay a stage.
inline bool BookGrade(Player& p,State& s,int stage,double load,double grade,std::uint64_t seed,
                      bool positionalOpportunity=false,bool performance=true,bool expandedSkills=true,int calibration=0,double observedUse=-1.,double productionQuality=-2.) {
    if(stage<=s.stage || stage<0 || stage>4 || p.pos!=s.pos ||
       !std::isfinite(load)||load<0||!std::isfinite(grade)||!std::isfinite(observedUse)||(observedUse<0.&&observedUse!=-1.)||observedUse>1.||!std::isfinite(productionQuality)||productionQuality < -2.||productionQuality>1.)return false;
    double c=std::min(1.,load/4.);
    const bool proxy=p.pos>=5&&p.pos<=18;
    if(proxy){
        double credit=p.depth==0?.5:0.;
        if(positionalOpportunity){
            // Research-only A/B option; installed runtime remains on control.
            const int d=p.depth;
            if(p.pos==16)credit=d==0||d==1?.5:d==2?.3:d==3?.1:0.;
            else if(p.pos==12)credit=d==0?.5:d==1?.4:d==2?.2:d==3?.1:0.;
            else if(p.pos==14)credit=d==0?.5:d==1?.2:d==2?.05:0.;
            else if(p.pos>=5&&p.pos<=9)credit=d==0?.5:d==1?.1:0.;
            else credit=d==0?.5:d==1?.15:0.;
        }
        c*=credit;
    }
    if(stage==0)s.work=.35;
    if(stage>=1&&stage<=3)s.work+=.15+.4*c/3.;
    constexpr int youngOnset[21]={29,26,27,27,27,28,29,29,29,28,28,28,27,28,28,28,27,28,28,32,32};
    constexpr double youngThreshold[21]={1.8,2.04,999,1.3899999999999999,2.2599999999999998,0.81000000000000005,1.27,1.28,1.27,0.81000000000000005,1.49,1.49,0.47499999999999998,1.1100000000000001,1.53,1.1100000000000001,1.1100000000000001,1.6699999999999999,1.48,999,999};
    const auto clip=[](double x){return std::clamp(x,0.,1.);};
    const auto smooth=[&](double x){x=clip(x);return x*x*(3.-2.*x);};
    const double currentScore=s.score+((stage>0&&performance)?c*std::clamp(grade,-2.,2.):0.);
    const double meritGrade=smooth((currentScore/youngThreshold[s.pos]-.5)/.5);
    const double meritOutput=productionQuality>=0.?smooth((productionQuality-.60)/.25):0.;
    double raw=calibration>=49?PairRaw(s,calibration):RawLearning48(s,calibration);
    // Trial71: modest foundational development rate from existing practice.
    // Uses the same young learnability-factor reference as QB (.45), but only
    // for the low non-QB cohort and tapering by age/service. Higher learning
    // is preserved; no OVR floor, no performance or aging adjustment.
    if((calibration==71||calibration==75||calibration==76||calibration==77||calibration==83) && s.pos>0 && s.pos<19 && s.pos!=2 && s.age<=25 && s.exp<=3 && s.ovr>=60 && s.ovr<=64){
        const double young=1.-.35*std::max(std::clamp((s.age-23)/2.,0.,1.),std::clamp((s.exp-1)/2.,0.,1.));
        const double foundation=.45*young;
        const double tau=.76*(s.pos==1?2.:(s.pos>=5&&s.pos<=9)?3.7:2.8);
        double f=std::exp(-s.exp/tau)-std::exp(-(s.exp+1)/tau);
        if(s.exp==0)f*=.65;else if(s.exp==1)f*=1+.35*std::exp(1/tau);
        if(s.exp>=3&&s.exp<7&&s.ovr<85&&Learning(seed,s.key,s.year,s.exp)>.5)f+=.035;
        const double rate=24*f*std::exp(-.13*std::max(0,s.age-27))*foundation*Fits[s.pos].learningScale;
        auto coached=s;coached.rate=std::max(s.rate,rate);raw=PairRaw(coached,calibration);
    }
    // Bound exceptional accrued practice, not career learnability or earned
    // performance. Explicit observedUse enables this independently of
    // historical calibration-83 replay; pre-elite starting OVR fades 80-85.
    if(calibration==83&&observedUse>=0.&&s.pos>=0&&s.pos<19&&s.pos!=2&&raw>0&&s.work>0){
        const double expected=.35+.15*std::min(stage,3);
        if(s.work+1e-6>=expected){
            const double credited=std::max(0.,s.work-expected);
            const double u=std::max(std::clamp(credited/(proxy?.2:.4),0.,1.),std::clamp(observedUse/.25,0.,1.));
            const double fade=u*u*(3.-2.*u);
            const double accrued=raw*std::min(s.work,expected)/s.work;
            if(accrued>10.){
                const double constrained=10.+8.*std::tanh((accrued-10.)/8.);
                const double preElite=std::clamp((85.-s.ovr)/5.,0.,1.);
                raw-=(accrued-constrained)*(1.-fade)*preElite*preElite*(3.-2.*preElite);
                if(productionQuality>=-1.&&observedUse>0.&&s.exp<=2&&s.age<=youngOnset[s.pos]&&accrued>28.&&s.ovr>55){
                    const double exceptional=std::max(productionQuality>=0.?smooth((productionQuality-.7)/.2):0.,meritGrade*.5);
                    const double withheld=accrued-(28.+12.*std::tanh((accrued-28.)/12.));
                    raw-=withheld*fade*(s.exp<=1?1.:.5)*smooth((s.ovr-55)/5.)*preElite*preElite*(3.-2.*preElite)*(1.-.35*exceptional);
                }
            }
        }
    }
    // Research-only timing transfer from earlier extraordinary practice
    // to the existing service-dependent learning curve. Preserve same
    // per-season positive latent raw, allocations and annual age function.
    if(calibration==83&&productionQuality>=-1.&&observedUse>0.&&raw>0.&&s.pos>=0&&s.pos<19&&s.pos!=2&&s.exp>=3&&s.exp<=6){
        constexpr double transfer[21]={0.017737239754431124,0.53668103372520992,0,0.066179203020116123,0.44250123017104326,0.081948722395118523,0.81227544687221509,0.7058907105380634,0.81227544687221509,0.081948722395118523,0.062971993056195164,0.062971993056195164,0.026075720172218625,0.0051327924599283842,4.3368086899420177e-19,0.0051327924599283842,0.39210334073837827,0.02508917699218452,0.15929559545546967,0,0};
        constexpr double bell[4]={.20,.30,.30,.20};
        const double tau=.76*(s.pos==1?2.:(s.pos==0||(s.pos>=5&&s.pos<=9))?3.7:2.8);
        double f=std::exp(-s.exp/tau)-std::exp(-(s.exp+1)/tau);
        if(s.ovr<85)f+=.035;
        const double curve=(1.-std::exp(-2./tau))*bell[s.exp-3]/f;
        const double age=clip((youngOnset[s.pos]+1-s.age)/2.);
        const double band=clip((s.ovr-70)/5.)*clip((95-s.ovr)/5.);
        const double merit=age*band*smooth(observedUse/.5)*std::max(meritGrade,meritOutput);
        raw+=12.*std::tanh(raw*transfer[s.pos]*curve*merit/12.);
    }
    if(raw>0)raw*=1-std::pow(std::clamp((s.ovr+.055*raw-50)/50.,0.,1.),(calibration>=15&&calibration<=18&&s.exp>=3&&s.exp<=8&&s.ovr>=90)?24:14);
    Traits target=s.base;
    const auto allocation=(calibration>=43&&raw>0&&s.pos<19)?(calibration>=49?PairedAllocation(s.pos,calibration):J3PositiveAllocation(s.pos)):Allocation(s.pos,expandedSkills,calibration);
    for(int j=0;j<static_cast<int>(allocation.size());++j) {
        if(allocation[j].share==0.)continue;
        int t=allocation[j].trait;double amount=raw*allocation[j].share;
        // P only: cap the existing historical positive prime tail at2 for nonpower.
        // Raw remains exactly original (including elite taper); KPW untouched.
        if(calibration==83 && s.pos==20 && amount>0. && t!=9 && s.exp>=3 && s.exp<=8){
            double legacy=std::max(1.35,1.+2.8*std::clamp((s.ovr-86)/6.,0.,1.));
            if(s.ovr>=95)legacy=std::min(legacy,1.7);
            amount*=std::min(1.,2./legacy);
        }

        if(amount>0)amount*=std::clamp((100-target[t])/14.,0.,1.);
        // Cumulative positive KAC credit taper, exact original SR draw and cap2 intervention.
        const double rounding=U(seed,s.key,s.year,30+j);
        int earned=SR(amount,rounding);
        if(calibration==83 && s.pos==20 && t==10 && amount>0. && s.exp<=5){
            const double taper=1.-0.6*std::clamp((s.base[10]-84)/6.,0.,1.);
            earned=std::max(earned-2,SR(amount*taper,rounding));
        }
        target[t]+=earned;

    }
    if(stage>0&&performance)s.score+=c*std::clamp(grade,-2.,2.);
    int n=0;
    if(performance){
        if(p.pos==0)n=SR(std::clamp(s.score/2.,-2.,2.),U(seed,s.key,s.year,40));
        else if(p.pos==1||p.pos==3||p.pos==4||(p.pos>=10&&p.pos<=18))n=s.score>=(proxy?.95:1.9)?1:0;
    }
    // One additional cumulative performance point; no practice or age mutation.
    if((calibration==75||calibration==77||calibration==83) && performance && s.pos>=0 && s.pos<19 && s.pos!=2
       && s.age<youngOnset[s.pos] && stage>=3 && s.score>=youngThreshold[s.pos]
       && s.work>=(s.pos>=5?.95:1.10))++n;
    // Reallocate a bounded part of extraordinary early learning into
    // independently earned technical achievement. Negative practice remains
    // in target, and existing positive awards are not counted twice.
    if(calibration==83&&productionQuality>=-1.&&observedUse>0.&&s.rate<0.&&stage>=3&&performance&&s.pos>=0&&s.pos<19&&s.pos!=2&&s.exp>=2&&s.exp<8){
        const double service=clip(s.exp/4.)*clip((8-s.exp)/2.);
        const double age=clip((youngOnset[s.pos]+1-s.age)/2.);
        const double band=clip((s.ovr-70)/5.)*clip((90-s.ovr)/5.);
        const double merit=service*age*band*smooth(observedUse/.5)*std::max(meritGrade,meritOutput);
        const int earned=SR(3.*merit,U(seed,s.key,s.year,40));
        n+=std::max(0,earned-std::max(0,n));
    }
    const int skill=(p.pos>=13&&p.pos<=18)?Aw:Tech[p.pos];
    target[skill]+=n;
    // K-only: move one actually earned integer AWR point into ONE technical
    // skill in the final cumulative season target. No extra budget or rounding.
    if(calibration==83 && s.pos==19 && stage>=3 && raw>0.){
        auto base=[&](int t){return clampRating(p.traits[t]-s.last[t]);};
        auto applied=[&](int t){return clampRating(base(t)+target[t]-s.base[t]);};
        int receiver=s.base[9]<96?9:10;
        if(applied(receiver)>=99)receiver=receiver==9?10:9;
        const int aw=applied(Aw),tech=applied(receiver);
        if(aw>base(Aw) && tech<99){
            target[Aw]=s.base[Aw]+aw-1-base(Aw);
            target[receiver]=s.base[receiver]+tech+1-base(receiver);
        }
    }

    // Combined cumulative target. Store the actual applied delta, not the
    // requested bonus, and retain any independent changes to current traits.
    for(int j=0;j<19;++j) {
        const int baseline=clampRating(p.traits[j]-s.last[j]);
        p.traits[j]=clampRating(baseline+target[j]-s.base[j]);
        s.last[j]=p.traits[j]-baseline;
    }
    s.performance=n;s.stage=stage;
    return true;
}
inline constexpr int TrialCalibration=83;
// Regular-season positional downs and raw Evidence::load, before the depth proxy.
// Missing/invalid extraction is handled by the native transaction, never by
// treating unreadable evidence as lack of playing time.
inline double ObservedPracticeUse(int downs,double cumulativeLoad) {
    if(downs<0||downs>511||!std::isfinite(cumulativeLoad)||cumulativeLoad<0.)return -1.;
    return std::max(std::min(1.,downs/250.),std::min(1.,cumulativeLoad/12.));
}
inline bool Book(Player& p,State& s,int stage,const Evidence& e,std::uint64_t seed,int calibration=0,double observedUse=-1.,double productionQuality=-2.) {
    return BookGrade(p,s,stage,e.load,e.residual(s,p.depth),seed,false,true,true,calibration,observedUse,productionQuality);
}

// Native annual entry is also called during the preseason exit. Its pinned
// 76C6A0 body skips SEST=9 and OPLP!=1. Preserve those non-aging calls.
enum class AnnualAction { Native, Block, Duplicate, Replace };
inline constexpr AnnualAction AnnualPlan(bool enabled,bool queryOK,int phase,int option,
                                          bool poison,int year,int lastAged,int stage){
    if(!enabled)return AnnualAction::Native;
    if(!queryOK)return AnnualAction::Block;
    if(phase==9||option!=1)return AnnualAction::Native;
    if(poison||year<0)return AnnualAction::Block;
    if(lastAged==year)return AnnualAction::Duplicate;
    if(stage<3)return AnnualAction::Block;
    return AnnualAction::Replace;
}
inline constexpr int NFLMobilityOnset[21]={30,26,27,27,29,30,31,31,31,30,28,28,29,28,28,28,27,28,28,32,32};
inline constexpr int MobilityOnset(int pos,bool nflAge){
    return nflAge?NFLMobilityOnset[pos]:(pos==1?25:(pos==0||(pos>=5&&pos<=9)||pos>=19)?29:27);
}
inline constexpr double MobilitySlope(int pos,bool nflAge){return nflAge&&pos==1?.42:.32;}
inline constexpr int ThrowPowerOnset(int pos,bool nflAge){return nflAge&&pos==0?34:32;}
inline constexpr int KickPowerOnset(int pos,bool nflAge){return nflAge&&pos>=19?35:34;}
inline constexpr bool Trial46AgingPosition(int pos){
    return pos==3||(pos>=5&&pos<=11)||(pos>=13&&pos<=18);
}
inline double Trial46Wear(double original){
    return std::clamp(original*(original<.80?.75:1.04),.35,1.65);
}
inline constexpr double Trial46Mobility(int pos,double normal){
    return pos==3||pos==10||pos==11?.44:pos>=13&&pos<=15?.40:
           pos==16?.46:pos==17||pos==18?.42:normal;
}
inline constexpr double Trial46Strength(int pos){
    return pos==10||pos==11?.37:pos>=13&&pos<=15?.30:.22;
}
inline constexpr bool Trial47TrenchOrTE(int pos){return (pos>=4&&pos<=9)||pos==12;}
inline constexpr double Trial47Mobility(int pos,double old){
    if(pos>=5&&pos<=9)return .52;
    if(pos==12)return .65;
    if(pos==4)return .54;
    if(pos==1)return .50;
    if(pos>=13&&pos<=15)return .50;
    if(pos==17||pos==18)return .52;
    return old;
}
inline constexpr double Trial47Strength(int pos,double old){
    if(pos>=5&&pos<=9)return .44;
    if(pos==12)return .60;
    if(pos==4)return .46;
    return old;
}

// Exact pinned rating function used only for offline phase-eligibility check.
inline int PhaseOVR(const Player& p){
    constexpr double weights[21][19]={{0,0.5,1.5,0,3,0,0,3.5,4,0,0,0.5,0,0,0,0,0,0,0},
{0.5,2.5,2.5,1,1.5,1,1.5,0,0,0,0,2.5,0,0.5,0,0,0,0,0},
{1,0.5,1,1,1.5,3,1,0,0,0,0,1,0,0.5,4,0,0,0,0},
{0.5,1.5,1.5,1.5,1.5,3,0,0,0,0,0,0.5,0,0,0,1,0,0,0},
{1,0.5,1,0.5,1,2,0,0,0,0,0,0.5,0,0.5,2,0,0,0,0},
{2,0.5,0.5,0.5,2,0,0,0,0,0,0,0,0,3,2.5,0,0,0,0},
{2,0.5,1,1,2,0,0,0,0,0,0,0,0,2,3,0,0,0,0},
{2,0.5,1,1,2,0,0,0,0,0,0,0,0,2,3,0,0,0,0},
{2,0.5,1,1,2,0,0,0,0,0,0,0,0,2,3,0,0,0,0},
{2,0.5,0.5,0.5,2,0,0,0,0,0,0,0,0,3,2.5,0,0,0,0},
{1,0.5,1,1,0.5,0,0,0,0,0,0,0,1.5,0,0,0,0,0,0},
{1,0.5,1,1,0.5,0,0,0,0,0,0,0,1.5,0,0,0,0,0,0},
{3,0.5,1,1.5,2,0,0,0,0,0,0,0,2.5,0,0,0,0,0,0},
{1,1,1.5,0.5,1.5,0.5,0,0,0,0,0,0,2,0,0,0,0,0,0},
{2,1,0.5,1,3,0,0,0,0,0,0,0,3,0,0,0,0,0,0},
{1,1,1.5,0.5,1.5,0.5,0,0,0,0,0,0,2,0,0,0,0,0,0},
{0.5,1,2.5,1.5,2.5,2,0,0,0,0,0,0,1,0,0,1,0,0,0},
{0.5,1,2,1.5,3,2,0,0,0,0,0,0,1.5,0,0,1,0,0,0},
{1,1,2,1,3,2,0,0,0,0,0,0,2,0,0,0.5,0,0,0},
{0,0,0,0,0.5,0,0,0,0,3,3.5,0,0,0,0,0,0,0,0},
{0,0,0,0,0.5,0,0,0,0,3.5,3,0,0,0,0,0,0,0,0}};
    constexpr double den[21]={7.0909090843051672,7.4999999930150807,5.5656565604731441,6.4444444384425879,3.8181818146258593,6.333333327434957,6.156565650831908,6.156565650831908,6.156565650831908,6.333333327434957,2.7222222196869552,2.7222222196869552,5.4090909040533006,4.1212121173739433,5.8333333279006183,4.1212121173739433,6.4848484788089991,6.3131313072517514,6.1868686811067164,2.3333333311602473,2.2979797958396375};
    constexpr double offset[21]={455,472.5,507.5,385,315,385,402.5,402.5,402.5,385,192.5,192.5,367.5,280,367.5,280,420,437.5,437.5,420,420};
    double sum=0.;for(int j=0;j<19;++j)sum+=p.traits[j]*weights[p.pos][j];
    return std::clamp(static_cast<int>(std::floor((sum-offset[p.pos])/den[p.pos]+.5)),12,99);
}
inline bool EarnedAgeRelief75(const Player& p,int year,const State* s) {
    constexpr int onset[21]={29,26,27,27,27,28,29,29,29,28,28,28,27,28,28,28,27,28,28,32,32};
    constexpr double threshold[21]={1.5700000000000001,1.4299999999999999,999,1.29,2.1699999999999999,0.84999999999999998,1.3600000000000001,1.1899999999999999,1.3600000000000001,0.84999999999999998,1.46,1.46,0.47499999999999998,1.1899999999999999,1.6499999999999999,1.1899999999999999,0.78000000000000003,1.3500000000000001,1.0600000000000001,999,999};
    return s && p.pos>=0 && p.pos<19 && p.pos!=2 && p.age-1>=onset[p.pos]
       && s->key==Key(p,year+1) && s->year==year && s->age==p.age-1
       && s->exp==p.exp-1 && s->pos==p.pos && s->stage>=3 && s->stage<=4
       && std::isfinite(s->score) && std::isfinite(s->work)
       && s->score>=threshold[p.pos] && s->work>=(p.pos>=5?.95:1.10)
       && p.ovr<=s->ovr;
}
inline void Age(Player& p,int year,std::uint64_t seed,bool nflAge=true,int calibration=0,const State* performance=nullptr) {
    double reliefFactor=1.;
    if((calibration==76||calibration==77||calibration==83) && nflAge && EarnedAgeRelief75(p,year,performance)){
        Player ordinary=p;Age(ordinary,year,seed,nflAge,71);
        if(PhaseOVR(ordinary)<PhaseOVR(p))reliefFactor=.80;
    }

    // Native annual callback already incremented PAGE/PYRP, while franchise year may still be the finished year.
    const auto k=Key(p,year+1);
    const double originalWear=std::clamp(1+.22*Z(seed,k,std::max(0,year+1-p.exp),50),.45,1.6);
    const bool trial46=calibration>=46&&nflAge&&Trial46AgingPosition(p.pos);
    const bool trial47=calibration>=47&&nflAge;
    const bool newWear=trial47&&(p.pos==1||p.pos==4||p.pos==12);
    const double wear=(trial46||newWear||(calibration==83&&nflAge&&p.pos==0&&originalWear<.80))?Trial46Wear(originalWear):originalWear;
    const int onsetSpeed=MobilityOnset(p.pos,nflAge)-(trial47&&Trial47TrenchOrTE(p.pos)?2:0);
    const double normal=MobilitySlope(p.pos,nflAge);
    const double priorMobility=trial46?Trial46Mobility(p.pos,normal):normal;
    double mobility=trial47?Trial47Mobility(p.pos,priorMobility):priorMobility;
    // Only older overrepresented groups; both DE sides use the same age slope.
    if(calibration>=49&&p.age>=30&&(p.pos==1||p.pos==10||p.pos==11||p.pos==16||p.pos==17||p.pos==18))
        mobility+=Trial49Arm.age;
    if(calibration>=50&&p.age>=29&&p.pos<19){
        const auto c=Candidate50(calibration);
        if(p.pos==1||p.pos==3||(p.pos>=13&&p.pos<=18)){
            const double factor=calibration>=50&&p.pos==14?.5:1.;
            mobility+=c.age*factor;
        }
    }
    if(calibration>=51&&p.age>=29&&p.pos==4)mobility+=.20;
    if(calibration>=50&&p.age>=29&&(p.pos==16||p.pos==17||p.pos==18))
        mobility+=.35*CareerAgeTune(calibration).techAge;
    const int attrs[]={1,2,3,15,0,7,9,Sta,Inj};
    const int onset[]={onsetSpeed,onsetSpeed,onsetSpeed,onsetSpeed,trial47&&Trial47TrenchOrTE(p.pos)?28:30,ThrowPowerOnset(p.pos,nflAge),KickPowerOnset(p.pos,nflAge),28,28};
    const double priorStrength=trial46?Trial46Strength(p.pos):.22;
    const double slope[]={mobility,mobility,mobility,mobility,trial47?Trial47Strength(p.pos,priorStrength):priorStrength,.27,.32,.17,.17};
    for(int j=0;j<9;++j) {
        double loss=1.15*(j<5?wear:originalWear)*std::min(4.,slope[j]*std::max(0,p.age-onset[j]));
        if(attrs[j]==Sta&&p.team>=0&&p.team<32)loss=.09*std::max(0,p.age-30);
        p.traits[attrs[j]]=clampRating(p.traits[attrs[j]]-SR(loss*(j<7?reliefFactor:1.),U(seed,k,year,60+j)));
    }
    if(calibration>=50&&p.age>=30&&p.pos>=13&&p.pos<=15){
        const double loss=wear*std::min(3.,Candidate50(calibration).age*(calibration>=50?1.25:2.)*(p.age-29));
        p.traits[12]=clampRating(p.traits[12]-SR(loss*reliefFactor,U(seed,k,year,82)));
    }
    if(calibration>=50&&nflAge){
        const auto a=CareerAgeTune(calibration);
        if(p.pos==0){
            const double accuracyLoss=wear*std::min(calibration>=50?4.5:3.5,a.accuracy*std::max(0,p.age-(calibration>=50?29:30)));
            const double powerLoss=wear*std::min(2.,a.power*std::max(0,p.age-32));
            p.traits[8]=clampRating(p.traits[8]-SR(accuracyLoss*reliefFactor,U(seed,k,year,83)));
            p.traits[7]=clampRating(p.traits[7]-SR(powerLoss*reliefFactor,U(seed,k,year,84)));
        }
        // Modest technical/physical-role aging, separate from awareness.
        const int trait=p.pos==1?11:p.pos==3?5:
            (p.pos==10||p.pos==11||p.pos==14||p.pos==16||p.pos==17||p.pos==18)?12:-1;
        if(trait>=0 && !(calibration>=50&&(p.pos==1||p.pos==14))){
            const double loss=wear*std::min(2.,a.techAge*std::max(0,p.age-(p.pos==1?27:29)));
            p.traits[trait]=clampRating(p.traits[trait]-SR(loss*reliefFactor,U(seed,k,year,85)));
        }
    }
    if(trial46&&p.pos>=5&&p.pos<=9){
        const double blockSlope=trial47?(p.pos==7?1.25:1.15):.45;
        const double cap=trial47?5.5:3.;
        const double loss=wear*std::min(cap,blockSlope*std::max(0,p.age-(trial47?28:30)));
        for(int j=0;j<2;++j)p.traits[13+j]=clampRating(p.traits[13+j]-SR(loss*reliefFactor,U(seed,k,year,80+j)));
    }
}
}



