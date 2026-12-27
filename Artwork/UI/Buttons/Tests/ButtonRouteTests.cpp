#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <wincrypt.h>
#include <tlhelp32.h>
#include <detours.h>
#include <intrin.h>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <cassert>
#include <vector>
void Log(const char*,...){}
#include "NativeReadMemo.h"
namespace TextureLab {
namespace FlyoutHoverDraw { struct NativeScope{NativeScope(const void*,uintptr_t,bool(*)(const void*,uintptr_t)){} }; } }
#include "ButtonTrialRuntime.h"
namespace {
using namespace ButtonTrial;using namespace ModernButtonVectors;
struct Fixture {alignas(4) uint8_t ctx[0xcc+20]{};std::vector<unsigned> scene;uintptr_t globalValues[4]{},globals[4]{};uintptr_t base=0;const ButtonRoutes::Route* route=nullptr;
  static void U(uintptr_t p,unsigned x){memcpy(reinterpret_cast<void*>(p),&x,4);}static void H(uintptr_t p,unsigned short x){memcpy(reinterpret_cast<void*>(p),&x,2);}
  void Init(const ButtonRoutes::Route& r){route=&r;scene.assign((r.size+3)/4,0);base=reinterpret_cast<uintptr_t>(scene.data());const auto c=reinterpret_cast<uintptr_t>(ctx),row=c+0xcc;
   U(c+0x44,1);U(c+0x48,row);H(row+4,r.group);H(row+6,r.member);U(row+16,base);for(unsigned i=0;i<4;++i)globals[i]=reinterpret_cast<uintptr_t>(&globalValues[i]);globalValues[0]=c;globalValues[1]=c;globalValues[2]=globalValues[3]=0;
   U(base,r.objects);U(base+4,base+r.objectOffset);U(base+8,r.descriptors);U(base+12,base+r.descriptorOffset);
   for(unsigned i=r.begin;i<r.begin+r.count;++i){const auto& e=ButtonRoutes::entries[i];auto* q=reinterpret_cast<uint8_t*>(base+e.offset);memcpy(q,Pattern[e.role],76);q[1]|=0x40;memset(q+12,0xff,4);q[16]=17;q[18]=19;q[36]=55;q[52]^=0x30;q[74]=0x55;}
  }
};
uint32_t identity[8]={0x3f800000,0x3f800000,0x3f800000,0x3f800000,0,0,0,0};
void OnlyRGB(const uint8_t* before,const uint8_t* after){for(unsigned k=0;k<76;++k)if(k<20||k>=36||(k-20)%4==3)assert(before[k]==after[k]);}
void SetAlpha(uint8_t* q,uint8_t a){for(unsigned i=0;i<4;++i)q[23+4*i]=a;}
void SetGray(uint8_t* q,uint8_t a){for(unsigned i=0;i<4;++i)memset(q+20+4*i,a,3);}
}
int main(){
 using namespace ButtonTrial;Fixture vm;unsigned routes=0,quads=0,excluded=0;
 for(const auto& r:ButtonRoutes::routes){vm.Init(r);
  for(unsigned i=r.begin;i<r.begin+r.count;++i){const auto& e=ButtonRoutes::entries[i];const auto* q=reinterpret_cast<const uint8_t*>(vm.base+e.offset);uint8_t local[76]{};DrawInfo info{};const bool allow=!(r.group==11&&(r.member==56||r.member==74));
   bool ok=Select(q,identity,Caller,local,info,vm.globals);assert(ok==allow);if(!allow){++excluded;continue;}
   assert(info.owner.route==&r&&info.owner.role==e.role&&info.state==5);OnlyRGB(q,local);assert(memcmp(q,local,76));assert(local[20]==(e.role==0||e.role==4?218:132));++quads;
   // Wrong caller or wrong header never accepted, even with matching exact descriptor address.
   assert(!Select(q,identity,Caller+1,local,info,vm.globals));Fixture::U(vm.base+12,vm.base+r.descriptorOffset+4);assert(!Select(q,identity,Caller,local,info,vm.globals));Fixture::U(vm.base+12,vm.base+r.descriptorOffset);
  }
  if(Route(r.group,r.member))++routes;
 }
 assert(routes==239&&quads==4807&&excluded==22);printf("PASS %u permitted exact routes, %u dynamically mutated verified descriptors, %u excluded gameplay descriptors\\n",routes,quads,excluded);
 const auto* popup=Route(12,20);assert(popup&&popup->count==44);vm.Init(*popup);
 const auto e=ButtonRoutes::entries[popup->begin];assert(e.role==0);auto* family=reinterpret_cast<uint8_t*>(vm.base+e.offset);const unsigned n=ButtonRoutes::Role(*popup,e.offset+304)==4?7:4;
 // Native alpha/edge state fixtures; entire family observes one primary state.
 uint8_t local[76]{};DrawInfo info{};unsigned cases=0;
 for(unsigned st=0;st<4;++st){
  memcpy(family,Pattern,n*76);for(unsigned j=0;j<n;++j){family[j*76+1]|=0x40;memset(family+j*76+12,0xff,4);family[j*76+16]=0x12;family[j*76+52]^=0x23;}
  if(st==1)SetAlpha(family,215);if(st==2)SetGray(family+2*76,255);if(st==3)SetAlpha(family,80);
  const unsigned state=st==0?5:st==3?7:6;
  uint8_t snapshot[7*76]{};memcpy(snapshot,family,n*76);
  for(unsigned j=0;j<n;++j){const auto* q=family+j*76;assert(Select(q,identity,Caller,local,info,vm.globals)&&info.state==state);OnlyRGB(q,local);assert(local[20]==((j==0||j==4)?(state==6?247:218):(state==6?184:132)));++cases;}
  assert(!memcmp(snapshot,family,n*76));
 }
 uint32_t tint[8];memcpy(tint,identity,32);tint[3]=0x3f000000;assert(Select(family,tint,Caller,local,info,vm.globals)&&!info.identity);OnlyRGB(family,local);
 // Exact route offset is necessary; mutable geometry is permitted, resource/palette changes are not.
 assert(!Select(family+4,identity,Caller,local,info,vm.globals)&&info.owner.role<0);assert(!Select(reinterpret_cast<void*>(0x1000),identity,Caller,local,info,vm.globals));
 family[0]|=2;assert(!Select(family,identity,Caller,local,info,vm.globals));family[0]&=~2;
 family[8]=0;assert(!Select(family,identity,Caller,local,info,vm.globals));family[8]=0xff;
 family[20]=12;assert(!Select(family,identity,Caller,local,info,vm.globals)&&info.state==4);
 assert(!Select(family,nullptr,Caller,local,info,vm.globals));
 family[0]|=2;LARGE_INTEGER freq{},a{},b{},c{};QueryPerformanceFrequency(&freq);volatile unsigned result=0;constexpr unsigned loops=100000;
 QueryPerformanceCounter(&a);for(unsigned i=0;i<loops;++i)result+=Locate(family,vm.globals).role>=0?1u:0u;QueryPerformanceCounter(&b);
 for(unsigned i=0;i<loops;++i)result+=Select(family,identity,Caller,local,info,vm.globals)?1u:0u;QueryPerformanceCounter(&c);
 assert(result==loops);const double oldMs=1000.0*double(b.QuadPart-a.QuadPart)/double(freq.QuadPart),newMs=1000.0*double(c.QuadPart-b.QuadPart)/double(freq.QuadPart);printf("PERF 100k unrelated resource quads: previous route lookup alone %.3fms, new early resource reject %.3fms\n",oldMs,newMs);
 printf("PASS %u coherent normal/active edge and disabled-alpha cases; exact current geometry/UV/cache preservation, unknown color/material rejected, native tint unchanged\\n",cases);
}


