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
using namespace PortraitCenter;
struct Fixture {
 alignas(4) uint8_t ctx[0xe0]{};std::vector<unsigned> scene;uintptr_t vals[4]{},globals[4]{},base=0;
 alignas(4) uint8_t bank[16]{},libs[4*36]{},cache[2655*8]{},resource[0x2c]{},groups[16]{},textures[36]{};uintptr_t registry=0;
 static uintptr_t A(void* p){return reinterpret_cast<uintptr_t>(p);}static void W(uintptr_t p,unsigned v){memcpy(reinterpret_cast<void*>(p),&v,4);}static void H(uintptr_t p,uint16_t v){memcpy(reinterpret_cast<void*>(p),&v,2);}
 void Init(const PortraitRoutes::Route& r,bool clone=false){scene.assign((clone?759923:r.size+3)/4+1,0);base=A(scene.data());uintptr_t c=A(ctx),row=c+0xcc;W(c+0x44,1);W(c+0x48,row);H(row+4,uint16_t(r.group));H(row+6,uint16_t(r.member));W(row+16,base);for(unsigned i=0;i<4;i++)globals[i]=A(&vals[i]);vals[0]=vals[1]=c;vals[2]=vals[3]=0;
  W(base,clone?1421:r.objects);W(base+4,base+(clone?0xafd00:r.objectOffset));W(base+8,clone?779:r.descriptors);W(base+12,base+(clone?0xb6e00:r.descriptorOffset));if(clone){W(base+16,190);W(base+20,base+0xb92fc);}
  registry=A(bank);W(A(bank)+0xc,A(libs));H(A(libs)+3*36+0x1e,2655);W(A(libs)+3*36+0x20,A(cache));W(A(resource)+0x10,1);W(A(resource)+0x14,A(textures));W(A(resource)+0x24,A(groups));H(A(textures)+0x14,256);H(A(textures)+0x16,256);
 }
 uint8_t* Q(const PortraitRoutes::Entry& e,uint16_t member=1224){uint8_t* q=reinterpret_cast<uint8_t*>(base+e.offset);memset(q,0,76);q[0]=3;q[1]=0x40;H(A(q)+4,member);H(A(q)+6,3);memset(q+8,255,4);memset(q+12,55,4);memset(q+16,0,4);memset(q+20,255,16);memcpy(q+36,e.variant?alternate:common,16);memset(q+52,0x55,24);W(A(cache)+8*member+4,A(resource));return q;}
 bool Test(uint8_t* q,bool expected=true,uintptr_t ip=Caller,const void* res=nullptr){uint8_t before[76],copy[76]{};memcpy(before,q,76);Info info{};NativeReadMemo::Scope memory;bool ok=Select(q,res?res:resource,ip,copy,info,globals,A(&registry));assert(ok==expected);if(ok)assert(TextureKindFor(q)==TextureKind::Portrait);assert(!memcmp(q,before,76));if(ok){for(unsigned i=0;i<76;i++)if(i<36||i>=52||(i-36)%4>1)assert(copy[i]==before[i]);unsigned d=Variant(before)?28:24;for(unsigned j=0;j<4;j++){assert(U16(copy+36+j*4)==U16(before+36+j*4)+d);assert(U16(copy+38+j*4)==U16(before+38+j*4));}assert(U16(copy+44)-U16(copy+36)==U16(before+44)-U16(before+36));}return ok;}
};
int main(){Fixture f;unsigned n=0,alt=0,gameplay=0;const PortraitRoutes::Route* clone=nullptr;for(const auto& r:PortraitRoutes::routes){f.Init(r);for(unsigned i=r.first;i<r.first+r.count;i++){auto& e=PortraitRoutes::entries[i];auto* q=f.Q(e);f.Test(q);n++;alt+=e.variant;gameplay+=r.group==11;f.Test(q,false,Caller-1);q[6]=4;f.Test(q,false);q[6]=3;f.H(f.A(f.textures)+0x14,128);f.Test(q,false);f.H(f.A(f.textures)+0x14,256);f.Test(q,false,Caller,f.groups);auto uv=q[36];q[36]++;f.Test(q,false);q[36]=uv;f.Test(q);}
 if(r.group==16&&r.member==7)clone=&r;assert(!(r.group==11&&(r.member==56||r.member==74)));}
 assert(n==169&&alt==1&&clone);printf("PASS %u exact native route quads (%u actual player portraits in group11, alternate=%u); stock state/caller/geometry guards.\n",n,gameplay,alt);
 f.Init(*clone,true);auto e=PortraitRoutes::entries[clone->first];uint8_t* q=f.Q(e);f.Test(q);f.W(f.base+20,f.base+0xb92f8);f.Test(q,false);f.W(f.base+20,f.base+0xb92fc);f.Test(q);unsigned allowed=0,denied=0;for(unsigned m=0;m<2655;m++){q=f.Q(e,uint16_t(m));const bool ok=AllowedMember(m);f.Test(q,ok);if(ok)allowed++;else denied++;}assert(allowed==2381&&denied==274);printf("PASS actual clone16/7 copied portrait and all %u editable / %u protected raw slots.\n",allowed,denied);
 q=f.Q(e);f.H(f.A(q)+2,1);f.Test(q,false);f.H(f.A(q)+2,0);f.W(f.A(f.resource)+0x28,1);f.Test(q,false);f.W(f.A(f.resource)+0x28,0);f.W(f.A(f.resource)+0x10,2);f.Test(q,false);f.W(f.A(f.resource)+0x10,1);f.H(f.A(f.groups)+8,1);f.Test(q,false);f.H(f.A(f.groups)+8,0);f.Test(q);q[0]|=8;f.Test(q,false);q[0]&=~8;f.W(f.A(f.cache)+1224*8+4,f.A(f.groups));f.Test(q,false);f.W(f.A(f.cache)+1224*8+4,f.A(f.resource));f.Test(q);puts("PASS alternate surface, texture index, wrong identity/registry, stock HD dimensions and exact 4 native X words only; source descriptor never changed.");
}