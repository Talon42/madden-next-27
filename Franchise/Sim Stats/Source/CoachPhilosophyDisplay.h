#pragma once
#include <cstddef>
namespace CoachPhilosophyDisplay {
// Display bins only; these are not playbook families, specific calls or new ratings.
constexpr bool Valid(int x){return x>=0&&x<=100;}
constexpr int Tier(int x,int low,int high){return x<=low?0:x>=high?2:1;}
constexpr const char* Offense(int pass,int aggression){
    constexpr const char* labels[3][3]={{"  Ball Control","  Run Heavy","  Aggressive Run"},{"  Controlled Mix","  Balanced Offense","  Aggressive Mix"},{"  Controlled Pass","  Pass Heavy","  Aggressive Pass"}};
    return Valid(pass)&&Valid(aggression)?labels[Tier(pass,54,60)][Tier(aggression,59,70)]:nullptr;
}
constexpr const char* Defense(int pass,int pressure){
    constexpr const char* labels[3][3]={{"  Run Contain","  Run Stopping","  Run Pressure"},{"  Contain Defense","  Balanced Defense","  Pressure Defense"},{"  Coverage Defense","  Pass Focus","  Pass Pressure"}};
    return Valid(pass)&&Valid(pressure)?labels[Tier(pass,46,55)][Tier(pressure,44,56)]:nullptr;
}
constexpr unsigned Length(const char* s){unsigned n=0;while(s&&s[n])++n;return n;}
constexpr bool Eligible(int sqlResult,int ot,int oa,int dt,int da,unsigned cap){
    const char* o=Offense(ot,oa);const char* d=Defense(dt,da);
    return sqlResult==0&&o&&d&&cap<=1024&&cap>Length(o)&&cap>Length(d);
}
}


