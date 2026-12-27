#pragma once
#include "ReplacementModel.h"
namespace ReplacementProgression::Longevity {
using NewProgression::Player;
inline constexpr int MinimumAge[21]={30,29,28,28,28,29,29,29,29,29,29,29,29,28,29,28,28,28,28,30,30};
inline constexpr int AgeRate[21]={7,8,8,6,6,5,5,5,5,5,5,5,5,6,6,6,6,6,6,4,4};
inline constexpr int Chance[21]={0,5,0,10,15,5,5,5,5,5,5,5,5,5,5,5,5,5,5,0,0};
inline double OriginalWear(const Player& p,int completed,std::uint64_t seed) {
    const auto k=NewProgression::Key(p,completed+1);
    return std::clamp(1+.22*NewProgression::Z(seed,k,std::max(0,completed+1-p.exp),50),.45,1.6);
}
inline bool Selected(const Player& p,int completed,std::uint64_t seed) {
    if(!seed||completed<0||completed>=30||p.pos<0||p.pos>=19||p.pos==2||p.id<0||p.poid<0)return false;
    if(p.pos==0)return OriginalWear(p,completed,seed)<.80;
    auto k=NewProgression::Key(p,completed+1);
    const auto x=NewProgression::Mix(k^NewProgression::Mix(seed)^NewProgression::Mix(760281));
    return static_cast<double>(x>>11)/9007199254740992.<Chance[p.pos]/100.;
}
inline int AdjustScore(const Player& p,int completed,std::uint64_t seed,int nativeScore,int effective,int phase,int plpl,bool healthy,int minAge,int rate) {
    if(!healthy||!seed||p.team<0||p.team>=32||p.pos<0||p.pos>=19||p.pos==2||p.ovr<12||p.ovr>99||
       p.age<18||p.age>60||p.exp<0||p.exp>31||effective!=std::max(p.exp,p.age-24)||effective>=18||phase!=2||plpl<0||plpl>=87||
       minAge!=MinimumAge[p.pos]||rate!=AgeRate[p.pos]||p.age<minAge||nativeScore<0||nativeScore>45)return nativeScore;
    const int delta=(p.age-minAge+1)*rate, factor=100-delta;
    if(factor<0||factor*p.ovr/100!=nativeScore||!Selected(p,completed,seed))return nativeScore;
    const int adjusted=(10000-65*delta)*p.ovr/10000;
    return adjusted>45?adjusted:nativeScore;
}
} // namespace
