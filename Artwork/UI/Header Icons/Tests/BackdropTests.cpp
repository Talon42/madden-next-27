#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <wincrypt.h>
#include <tlhelp32.h>
#include <detours.h>
#include <intrin.h>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <cassert>
#include <vector>
void Log(const char*,...){}
#include "NativeReadMemo.h"
namespace TextureLab {
  namespace FlyoutHoverDraw { struct NativeScope{NativeScope(const void*,uintptr_t,bool(*)(const void*,uintptr_t)){} }; }
 namespace HeaderCircleArt { struct NativeScope{NativeScope(bool,bool=false){} }; }
}
 #include "ButtonTrialRuntime.h"
#include "PortraitCenterRuntime.h"
namespace BD=PortraitCenter::HeaderBackdrop;namespace BR=PortraitCenter::HeaderBackdropRoutes;
struct Fixture{
 alignas(4) uint8_t ctx[0xe0]{};std::vector<unsigned> scene;uintptr_t vals[4]{},globals[4]{},base=0;
 alignas(4) uint8_t bank[16]{},libs[12*36]{},cache[170*8]{},resource[0x2c]{},groups[16]{},textures[36]{};uintptr_t registry=0;
 static uintptr_t A(void* p){return reinterpret_cast<uintptr_t>(p);}static void W(uintptr_t p,unsigned v){memcpy(reinterpret_cast<void*>(p),&v,4);}static void H(uintptr_t p,uint16_t v){memcpy(reinterpret_cast<void*>(p),&v,2);}
 void Init(const BR::Route& r){scene.assign((r.size+3)/4+1,0);base=A(scene.data());uintptr_t c=A(ctx),row=c+0xcc;W(c+0x44,1);W(c+0x48,row);H(row+4,r.group);H(row+6,r.member);W(row+16,base);for(unsigned i=0;i<4;i++)globals[i]=A(&vals[i]);vals[0]=vals[1]=c;vals[2]=vals[3]=0;W(base,r.objects);W(base+4,base+r.objectOffset);W(base+8,r.descriptors);W(base+12,base+r.descriptorOffset);registry=A(bank);W(A(bank)+0xc,A(libs));H(A(libs)+11*36+0x1e,170);W(A(libs)+11*36+0x20,A(cache));W(A(resource)+0x10,1);W(A(resource)+0x14,A(textures));W(A(resource)+0x24,A(groups));H(A(textures)+0x14,8);H(A(textures)+0x16,32);W(A(cache)+139*8+4,A(resource));}
 uint8_t* Q(const BR::Route& r,unsigned role,unsigned rgba){uint8_t* q=reinterpret_cast<uint8_t*>(base+r.first+role*76);memset(q,0,76);q[0]=3;q[1]=0x40;H(A(q)+4,139);H(A(q)+6,11);memset(q+8,255,8);for(unsigned i=0;i<4;i++)W(A(q)+20+i*4,rgba);memcpy(q+36,BR::OldUV[role&1],16);memcpy(q+52,BR::OldXY[role],24);return q;}
 void Test(uint8_t* q,unsigned role,bool expect,uintptr_t ip=PortraitCenter::Caller,const void* res=nullptr){uint8_t before[76],copy[76]{};memcpy(before,q,76);BD::Info info{};NativeReadMemo::Scope memory;const bool ok=BD::Select(q,res?res:resource,ip,copy,info,globals,A(&registry));assert(ok==expect);if(ok)assert(PortraitCenter::TextureKindFor(q)==PortraitCenter::TextureKind::Backdrop);assert(!memcmp(q,before,76));if(ok){assert(info.own.role==role&&!memcmp(before,copy,36));assert(!memcmp(copy+36,BR::NewUV[role],16));assert(!memcmp(copy+52,BR::NewXY[role],24));}}
};
int main(){Fixture f;unsigned count=0,state=0;for(const auto& r:BR::routes){f.Init(r);for(unsigned role=0;role<4;role++){for(unsigned c:{0xff2828b4u,0xff000000u,0x802828b4u,0xffeeeeeeu,0x00000000u}){auto* q=f.Q(r,role,c);f.Test(q,role,true);state++;}auto* q=f.Q(r,role,0xff2828b4);f.Test(q,role,false,PortraitCenter::Caller-1);f.Test(q,role,false,PortraitCenter::Caller,f.groups);q[4]=141;f.Test(q,role,false);q[4]=139;q[52]++;f.Test(q,role,false);q[52]--;q[36]++;f.Test(q,role,false);q[36]--;f.H(f.A(f.textures)+0x14,32);f.Test(q,role,false);f.H(f.A(f.textures)+0x14,8);f.W(f.A(f.cache)+139*8+4,f.A(f.groups));f.Test(q,role,false);f.W(f.A(f.cache)+139*8+4,f.A(f.resource));f.Test(q,role,true);count++;}}
 assert(count==400&&state==2000);assert(sizeof(BR::routes)/sizeof(BR::routes[0])==100);assert(BR::NewXY[0][3]==BR::NewXY[3][6]&&BR::NewXY[2][3]==BR::NewXY[1][6]);assert(BR::NewXY[2][0]-BR::NewXY[3][0]==15);for(unsigned r=0;r<4;r++)for(unsigned i=0;i<4;i++){assert(BR::NewUV[r][2*i]==48);const auto y=BR::NewXY[r][3*i+1];assert(y==278||y==598);assert(BR::NewUV[r][2*i+1]==(y==278?22:160));}
 printf("PASS %u exact FR139 cap roles / %u native tint-alpha states; RGB/alpha/resource/state immutable, source unchanged, 4 aligned halves join exactly, 15-unit divider, UV opaque column1, wrong member/UV/geometry/resource/caller fallback.\n",count,state);
}