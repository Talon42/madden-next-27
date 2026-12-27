#include <cassert>
#include <cstdio>
#include <random>
#include "../Source/JerseyNumbers.h"
using namespace JerseyNumbers;
int main(){unsigned cases=0;unsigned expected[]={20,60,60,60,60,30,30,30,30,30,70,70,40,70,70,70,50,50,50,60,60};
for(unsigned p=0;p<21;++p){unsigned count=0;Mask m{};for(unsigned n=0;n<128;++n){bool l=Legal(p,n);count+=l;if(n<100)assert(l==(Weights[Group(p)][n]>0));}assert(count==expected[p]);for(unsigned d=0;d<AvailableWeight(p,m);++d){unsigned n=Choose(p,m,d);assert(Legal(p,n));++cases;}for(unsigned n=0;n<100;++n){Set(m,n);assert(Occupied(m,n));Clear(m,n);assert(!Occupied(m,n));}for(unsigned n=0;n<100;++n)Set(m,n);assert(!AvailableWeight(p,m));assert(Choose(p,m,0)==Invalid);for(unsigned n=0;n<100;++n){if(!Legal(p,n))continue;Clear(m,n);assert(AvailableWeight(p,m)>0);assert(Choose(p,m,0)==n);Set(m,n);++cases;}}
std::mt19937 rng(27);for(unsigned t=0;t<10000;++t){Mask m{};for(unsigned n=0;n<100;++n)if(rng()%2)Set(m,n);for(unsigned p=0;p<21;++p){unsigned sum=AvailableWeight(p,m);if(sum){const auto n=Choose(p,m,rng()%sum);assert(Legal(p,n)&&!Occupied(m,n));}const unsigned current=rng()%100;auto list=MakeList(p,p,current,m);assert(list.count<=100);for(unsigned i=0;i<list.count;++i){unsigned n=list.numbers[i];assert((Legal(p,n)&&!Occupied(m,n))||n==current);if(i)assert(n>list.numbers[i-1]);}++cases;}}
for(unsigned p=0;p<21;++p)for(unsigned q=0;q<21;++q)for(unsigned n=0;n<128;++n){assert(LegalChange(p,n,q,n)==(p==q||Legal(q,n)));++cases;}Mask m{};Set(m,0);assert(Occupied(m,0)&&!PreservePreferred(0,m));assert(PreservePreferred(99,m)&&!PreservePreferred(Unset,m));assert(!Legal(21,0));std::printf("PASS %u jersey legal/occupancy/draw/list/change cases\n",cases);}
