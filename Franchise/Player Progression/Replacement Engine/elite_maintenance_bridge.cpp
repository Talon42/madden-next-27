// Research-only fixed-state sensitivity and companion verification. Never loaded by game.
#include "DEMaintenanceCandidate.h"
#include <cstddef>
#include <cstdint>
#include <algorithm>
using namespace NewProgression;
extern "C" {
__declspec(dllexport) uint64_t EM_Check(const unsigned char* b,size_t n,uint64_t h) {
  for(size_t i=0;i<n;++i){h^=b[i];h*=1099511628211ull;} return h;
}
__declspec(dllexport) uint64_t EM_Mix(uint64_t h){return Mix(h);}
__declspec(dllexport) int EM_Age(int* rows,int n,int year,uint64_t seed,int arm){
 for(int i=0;i<n;++i){
  int* r=rows+28*i; Player p{}; p.id=r[0];p.poid=r[1];p.team=r[2];p.pos=r[3];p.age=r[4]+1;p.exp=r[5]+1;p.ovr=r[6];p.depth=r[8];std::copy(r+9,r+28,p.traits.begin());
  Age(p,year,seed,true,65);
  if(arm!=0&&(p.pos==0||p.pos==10||p.pos==11)){
   const auto k=Key(p,year+1);
   const double wear=std::clamp(1+.22*Z(seed,k,std::max(0,year+1-p.exp),50),.45,1.6);
   // Smooth rating ramp; no artificial ceilings, retirement, or awareness loss.
   const double rating=std::clamp((p.ovr-84)/8.,0.,1.);
   const double qbSlope=arm==1?.65:arm==2?1.3:0.;
   const double deSlope=arm==1?.45:arm==2?.90:0.;
   if(p.pos==0){
    const double loss=wear*rating*std::min(arm==1?2.0:4.0,qbSlope*std::max(0,p.age-28));
    p.traits[8]=clampRating(p.traits[8]-SR(loss,U(seed,k,year,101)));
   }else{
    // Test prime mobility/technical aging earlier, rather than raising existing post-30 slope.
    const double loss=wear*rating*std::min(arm==1?1.5:3.0,deSlope*std::max(0,p.age-25));
    p.traits[12]=clampRating(p.traits[12]-SR(loss,U(seed,k,year,102)));
    const double str=wear*rating*std::min(arm==1?1.0:2.0,deSlope*.6*std::max(0,p.age-25));
    p.traits[0]=clampRating(p.traits[0]-SR(str,U(seed,k,year,103)));
   }
  }
  std::copy(p.traits.begin(),p.traits.end(),r+9);
 }
 return 0;
}
__declspec(dllexport) int EM_DEPenalty(const State* states,int n,int arm,int* penalty) {
 for(int i=0;i<n;++i){
  const auto& s=states[i]; int v=0;
  if(s.pos==10||s.pos==11){
   if(arm==1)v=s.score<=-.95?1:0; // mirror existing positive DE proxy threshold
   if(arm==2)v=(s.score<=-.55?1:0)+(s.score<=-1.4?1:0);
  }
  penalty[i]=v;
 }
 return 0;
}
__declspec(dllexport) int EM_Book(int* rows,State* states,int n,int stage,uint64_t seed,int arm){
 for(int i=0;i<n;++i){int* r=rows+28*i;Player p{};p.id=r[0];p.poid=r[1];p.team=r[2];p.pos=r[3];p.age=r[4];p.exp=r[5];p.ovr=r[6];p.depth=r[8];std::copy(r+9,r+28,p.traits.begin());
  if(!BookGrade(p,states[i],stage,0.,0.,seed,false,true,true,arm))return i+1;
  std::copy(p.traits.begin(),p.traits.end(),r+9);
 }
 return 0;
}
}
