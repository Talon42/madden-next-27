// Research-only 64-bit C ABI: uses the exact same model as the x86 runtime.
// No Madden process, native tables, or save hooks are involved.
#include "../Source/ReplacementModel.h"
#include <cstring>
using namespace NewProgression;
namespace {
constexpr int Width=28;
Player Read(const int* r){
    Player p{};p.id=r[0];p.poid=r[1];p.team=r[2];p.pos=r[3];p.age=r[4];
    p.exp=r[5];p.ovr=r[6];p.tendency=r[7];p.depth=r[8];
    std::copy(r+9,r+Width,p.traits.begin());return p;
}
void Write(int* r,const Player& p){std::copy(p.traits.begin(),p.traits.end(),r+9);}
bool Valid(const Player& p){return p.pos>=0&&p.pos<21&&p.pos!=2&&p.age>=18&&p.age<80&&p.exp>=0&&p.exp<=40;}
}
extern "C" {
__declspec(dllexport) int RP_StateSize(){return sizeof(State);}
__declspec(dllexport) int RP_Start(int* r,unsigned char* states,double* learning,int n,int year,std::uint64_t seed){
    for(int i=0;i<n;++i){auto p=Read(r+i*Width);if(!Valid(p))return i+1;
        auto s=Start(p,year,seed);Write(r+i*Width,p);
        learning[i]=Learning(seed,s.key,year,p.exp);
        std::memcpy(states+i*sizeof(State),&s,sizeof s);}
    return 0;
}
__declspec(dllexport) int RP_Book(int* r,unsigned char* states,const double* load,const double* grade,
                                  int* bonus,int n,int stage,std::uint64_t seed,int role,int feedback,int expandedSkills){
    for(int i=0;i<n;++i){auto p=Read(r+i*Width);if(!Valid(p))return i+1;
        State s{};std::memcpy(&s,states+i*sizeof(State),sizeof s);
        if(!BookGrade(p,s,stage,load[i],grade[i],seed,role!=0,feedback!=0,expandedSkills!=0,expandedSkills>1?expandedSkills:0))return i+1;
        Write(r+i*Width,p);bonus[i]=s.performance;
        std::memcpy(states+i*sizeof(State),&s,sizeof s);}
    return 0;
}
__declspec(dllexport) int RP_BookObserved(int* r,unsigned char* states,const double* load,const double* grade,const double* use,
                                  int* bonus,int n,int stage,std::uint64_t seed,int role,int feedback,int expandedSkills){
    if(!use)return -1;
    for(int i=0;i<n;++i){auto p=Read(r+i*Width);if(!Valid(p)||!std::isfinite(use[i])||use[i]<0.||use[i]>1.)return i+1;
        State s{};std::memcpy(&s,states+i*sizeof(State),sizeof s);
        if(!BookGrade(p,s,stage,load[i],grade[i],seed,role!=0,feedback!=0,expandedSkills!=0,expandedSkills>1?expandedSkills:0,use[i]))return i+1;
        Write(r+i*Width,p);bonus[i]=s.performance;
        std::memcpy(states+i*sizeof(State),&s,sizeof s);}
    return 0;
}
__declspec(dllexport) int RP_BookProduction(int* r,unsigned char* states,const double* load,const double* grade,const double* use,const double* production,
                                  int* bonus,int n,int stage,std::uint64_t seed,int role,int feedback,int expandedSkills){
    if(!use||!production)return -1;
    for(int i=0;i<n;++i){auto p=Read(r+i*Width);if(!Valid(p)||!std::isfinite(use[i])||use[i]<0.||use[i]>1.||!std::isfinite(production[i])||production[i]<-1.||production[i]>1.)return i+1;
        State s{};std::memcpy(&s,states+i*sizeof(State),sizeof s);
        if(!BookGrade(p,s,stage,load[i],grade[i],seed,role!=0,feedback!=0,expandedSkills!=0,expandedSkills>1?expandedSkills:0,use[i],production[i]))return i+1;
        Write(r+i*Width,p);bonus[i]=s.performance;
        std::memcpy(states+i*sizeof(State),&s,sizeof s);}
    return 0;
}
__declspec(dllexport) int RP_AgeCal(int* r,int n,int year,std::uint64_t seed,int nflAge,int calibration){
    for(int i=0;i<n;++i){auto p=Read(r+i*Width);if(!Valid(p))return i+1;
        ++p.age;++p.exp;Age(p,year,seed,nflAge!=0,calibration);Write(r+i*Width,p);}
    return 0;
}
__declspec(dllexport) int RP_AgeWithPerformance(int* r,const unsigned char* states,const unsigned char* valid,int n,int year,std::uint64_t seed,int nflAge,int calibration){
    for(int i=0;i<n;++i){auto p=Read(r+i*Width);if(!Valid(p))return i+1;
        State s{};const State* prior=nullptr;
        if(valid[i]){std::memcpy(&s,states+i*sizeof(State),sizeof s);prior=&s;}
        ++p.age;++p.exp;Age(p,year,seed,nflAge!=0,calibration,prior);Write(r+i*Width,p);}
    return 0;
}
__declspec(dllexport) int RP_FormulaOverall(const int* r,int* output,int n){
 for(int i=0;i<n;++i){auto p=Read(r+i*Width);if(!Valid(p))return i+1;output[i]=PhaseOVR(p);}return 0;
}
__declspec(dllexport) int RP_Age(int* r,int n,int year,std::uint64_t seed,int nflAge){
    for(int i=0;i<n;++i){auto p=Read(r+i*Width);if(!Valid(p))return i+1;
        ++p.age;++p.exp;Age(p,year,seed,nflAge!=0);Write(r+i*Width,p);}
    return 0;
}
}
