// Offline low-rated development diagnostic only.
#include "ReplacementModel.h"
using namespace NewProgression;
extern "C" __declspec(dllexport) int LM_Inspect(const State* states,int n,std::uint64_t seed,double* out){
 for(int i=0;i<n;++i){
  const auto& s=states[i];double raw=PairRaw(s,65);
  if(raw>0.)raw*=1-std::pow(std::clamp((s.ovr+.055*raw-50)/50.,0.,1.),14);
  auto allocation=(raw>0&&s.pos<19)?PairedAllocation(s.pos,65):Allocation(s.pos,true,65);
  Traits target=s.base;double* row=out+i*41;row[0]=raw;
  for(int j=0;j<19;++j){row[1+j]=0;row[20+j]=0;}
  for(int j=0;j<static_cast<int>(allocation.size());++j){
   if(allocation[j].share==0.)continue;
   int t=allocation[j].trait;double amount=raw*allocation[j].share;
   if(amount>0.)amount*=std::clamp((100-target[t])/14.,0.,1.);
   row[1+t]+=amount;
   int pts=SR(amount,U(seed,s.key,s.year,30+j));target[t]+=pts;row[20+t]+=pts;
  }
  row[39]=s.performance;row[40]=s.work;
 }
 return 0;
}
