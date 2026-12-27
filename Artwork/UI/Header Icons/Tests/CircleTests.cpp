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
#include "Standalone Header Fixtures.h"
namespace HC=PortraitCenter::HeaderCircle;namespace HR=PortraitCenter::HeaderCircleRoutes;namespace HI=PortraitCenter::HeaderIcon;namespace IR=PortraitCenter::HeaderIconRoutes;
struct Fixture {
 alignas(4) uint8_t ctx[0xe0]{};std::vector<unsigned> scene;uintptr_t vals[4]{},globals[4]{},base=0;
 alignas(4) uint8_t bank[16]{},libs[12*36]{},cache[170*8]{},resource[0x2c]{},groups[16]{},textures[36]{};uintptr_t registry=0;
 static uintptr_t A(void* p){return reinterpret_cast<uintptr_t>(p);}static void W(uintptr_t p,unsigned v){memcpy(reinterpret_cast<void*>(p),&v,4);}static void H(uintptr_t p,uint16_t v){memcpy(reinterpret_cast<void*>(p),&v,2);}
 void Init(const HR::Route& r){scene.assign((r.size+3)/4+1,0);base=A(scene.data());uintptr_t c=A(ctx),row=c+0xcc;W(c+0x44,1);W(c+0x48,row);H(row+4,r.group);H(row+6,r.member);W(row+16,base);for(unsigned i=0;i<4;i++)globals[i]=A(&vals[i]);vals[0]=vals[1]=c;vals[2]=vals[3]=0;
  W(base,r.objects);W(base+4,base+r.objectOffset);W(base+8,r.descriptors);W(base+12,base+r.descriptorOffset);
  registry=A(bank);W(A(bank)+0xc,A(libs));H(A(libs)+11*36+0x1e,170);W(A(libs)+11*36+0x20,A(cache));W(A(resource)+0x10,1);W(A(resource)+0x14,A(textures));W(A(resource)+0x24,A(groups));H(A(textures)+0x14,32);H(A(textures)+0x16,32);W(A(cache)+132*8+4,A(resource));
 }
 uint8_t* Q(const HR::Entry& e,char label){uint8_t* q=reinterpret_cast<uint8_t*>(base+e.quad);memset(q,0,116);q[0]=3;q[1]=0x40;H(A(q)+4,132);H(A(q)+6,11);memset(q+8,255,4);memset(q+12,55,4);memset(q+20,255,16);memcpy(q+36,HC::UV,16);memcpy(q+52,HC::XY,24);q[76]=1;q[78]=12;q[79]=1;H(A(q)+80,0xffff);W(A(q)+108,base+e.descriptor);W(base+e.descriptor,1);W(base+e.descriptor+4,1);W(base+e.descriptor+8,base+e.text);*reinterpret_cast<char*>(base+e.text)=label;*reinterpret_cast<char*>(base+e.text+1)=0;return q;}
 bool Test(uint8_t* q,bool expected,int shift=0,uintptr_t ip=PortraitCenter::Caller,const void* res=nullptr){uint8_t before[116],copy[76]{};memcpy(before,q,116);HC::Info info{};NativeReadMemo::Scope memory;bool ok=HC::Select(q,res?res:resource,ip,copy,info,globals,A(&registry));assert(ok==expected);if(ok)assert(PortraitCenter::TextureKindFor(q)==PortraitCenter::TextureKind::Circle);assert(!memcmp(q,before,116));if(ok){assert(info.dx==shift);for(unsigned i=0;i<76;i++)if(i<52||(i-52)%6>1)assert(copy[i]==before[i]);for(unsigned j=0;j<4;j++){int16_t a,b;memcpy(&a,before+52+j*6,2);memcpy(&b,copy+52+j*6,2);assert(b==a+shift);}assert(q[76]==1);}return ok;}
};
struct IconFixture:Fixture{
 void InitIcon(const IR::Route& r){scene.assign((r.size+3)/4+1,0);base=A(scene.data());uintptr_t c=A(ctx),row=c+0xcc;W(c+0x44,1);W(c+0x48,row);H(row+4,r.group);H(row+6,r.member);W(row+16,base);for(unsigned i=0;i<4;i++)globals[i]=A(&vals[i]);vals[0]=vals[1]=c;vals[2]=vals[3]=0;W(base,r.objects);W(base+4,base+r.objectOffset);W(base+8,r.descriptors);W(base+12,base+r.descriptorOffset);registry=A(bank);W(A(bank)+0xc,A(libs));H(A(libs)+11*36+0x1e,170);W(A(libs)+11*36+0x20,A(cache));W(A(resource)+0x10,1);W(A(resource)+0x14,A(textures));W(A(resource)+0x24,A(groups));H(A(textures)+0x14,64);H(A(textures)+0x16,64);}
 uint8_t* QI(unsigned offset,unsigned member){uint8_t* q=reinterpret_cast<uint8_t*>(base+offset);memset(q,0,76);q[0]=3;q[1]=0x40;H(A(q)+4,uint16_t(member));H(A(q)+6,11);memset(q+8,255,4);memset(q+12,255,4);for(unsigned v=0;v<4;v++)W(A(q)+20+v*4,0xff000000);memcpy(q+36,HC::UV,16);memcpy(q+52,HI::XY,24);W(A(cache)+member*8+4,A(resource));return q;}
 uint32_t transform[8]{0x3f800000,0x3f800000,0x3f800000,0x3f800000,0,0,0,0};
 bool TI(uint8_t* q,bool expected,uintptr_t ip=PortraitCenter::Caller,const void* res=nullptr){uint8_t before[76],copy[76]{};memcpy(before,q,76);HI::Info info{};NativeReadMemo::Scope memory;bool ok=HI::Select(q,res?res:resource,transform,ip,copy,info,globals,A(&registry));assert(ok==expected);if(ok)assert(PortraitCenter::TextureKindFor(q)==PortraitCenter::TextureKind::Icon);assert(!memcmp(q,before,76));if(ok){for(unsigned i=0;i<76;i++)if(i<20||i>=36||(i-20)%4==3)assert(copy[i]==before[i]);else assert(copy[i]==255);}return ok;}
};
int main(){Fixture f;unsigned n=0;for(auto& r:HR::routes){f.Init(r);for(unsigned i=r.begin;i<r.begin+r.count;i++){auto& e=HR::offsets[i];auto* q=f.Q(e,'?');f.Test(q,true,-10);q=f.Q(e,'X');f.Test(q,true,-17);q=f.Q(e,'i');f.Test(q,false);q=f.Q(e,'Y');f.Test(q,false);q=f.Q(e,'x');f.Test(q,false);q=f.Q(e,'?');f.Test(q,true,-10);f.Test(q,false,0,PortraitCenter::Caller-1);f.Test(q,false,0,PortraitCenter::Caller,f.groups);
  f.W(f.A(q)+108,f.base+e.descriptor+4);f.Test(q,false);f.W(f.A(q)+108,f.base+e.descriptor);f.W(f.base+e.descriptor+8,f.base+e.text+4);f.Test(q,false);f.W(f.base+e.descriptor+8,f.base+e.text);f.W(f.base+e.descriptor+4,2);f.Test(q,false);f.W(f.base+e.descriptor+4,1);*reinterpret_cast<char*>(f.base+e.text+1)='X';f.Test(q,false);*reinterpret_cast<char*>(f.base+e.text+1)=0;f.H(f.A(f.textures)+0x14,64);f.Test(q,false);f.H(f.A(f.textures)+0x14,32);q[78]=11;f.Test(q,false);q[78]=12;q[52]=1;f.Test(q,false);q[52]=0;f.Test(q,true,-10);++n;}}
 assert(n==324);assert(sizeof(HR::routes)/sizeof(HR::routes[0])==100);printf("PASS %u exact toolbar circle route offsets across %zu routes: dynamic '?' and 'X' X-only alignment; i/Y/x retained, descriptor and data identity/length/NUL verified; resource/caller/geometry/font mismatch fallback.\n",n,sizeof(HR::routes)/sizeof(HR::routes[0]));
 unsigned excluded=0;for(const auto& a:StandaloneHeaderFixtures::Cases){HR::Route r{uint16_t(a.group),uint16_t(a.member),a.size,a.objects,a.objectOffset,a.descriptors,a.descriptorOffset,0,0};HR::Entry e{a.quad,a.descriptor,a.text};f.Init(r);auto* q=f.Q(e,'?');f.Test(q,false);q=f.Q(e,'X');f.Test(q,false);q=f.Q(e,'i');f.Test(q,false);++excluded;}assert(excluded==19);printf("PASS 19 exact standalone info/help routes remain stock even with ?/X label\n");
 unsigned iCount=0;for(const auto& a:PortraitCenter::PlayerInfoCircle::Routes){
    HR::Route r{uint16_t(a.group),uint16_t(a.member),a.size,a.objects,a.objectOffset,a.descriptors,a.descriptorOffset,0,0}; HR::Entry e{a.quad,a.descriptor,a.text};f.Init(r); auto* q=f.Q(e,'i');
    const auto select=[&](uintptr_t caller=PortraitCenter::Caller){NativeReadMemo::Scope memory;return PortraitCenter::PlayerInfoCircle::Select(q,f.resource,caller,f.globals,f.A(&f.registry));};
    assert(select());assert(PortraitCenter::TextureKindFor(q)==PortraitCenter::TextureKind::Circle);f.Q(e,'?');assert(!select());f.Q(e,'X');assert(!select());f.Q(e,'i');assert(!select(PortraitCenter::Caller-1));q[52]=1;assert(!select());q[52]=0;assert(select());assert(PortraitCenter::TextureKindFor(q)==PortraitCenter::TextureKind::Circle);f.W(f.A(q)+108,f.base+e.descriptor+4);assert(!select());f.W(f.A(q)+108,f.base+e.descriptor);assert(select());assert(PortraitCenter::TextureKindFor(q)==PortraitCenter::TextureKind::Circle);++iCount;
    if(a.group==16&&a.member==7){HR::Route clone{16,7,759923,1421,0xafd00,779,0xb6e00,0,0};HR::Entry ce{a.quad,756328,a.text};f.Init(clone);f.W(f.base+16,190);f.W(f.base+20,f.base+0xb92fc);q=f.Q(ce,'i');assert(select());assert(PortraitCenter::TextureKindFor(q)==PortraitCenter::TextureKind::Circle);f.W(f.base+16,189);assert(!select());}
  }assert(iCount==9);puts("PASS 9 exact standalone player-info i routes + actual live clone descriptor; wrong label, route, resource/geometry rejected, stock geometry untouched");
 IconFixture z;unsigned nquad=0,okstates=0;
 for(const auto& rr:IR::routes){z.InitIcon(rr);for(unsigned j=rr.begin;j<rr.begin+rr.count;j++){for(unsigned m=134;m<=138;m++){auto* q=z.QI(IR::offsets[j],m);z.TI(q,true);okstates++;z.TI(q,false,PortraitCenter::Caller-1);z.TI(q,false,PortraitCenter::Caller,z.groups);q[23]=160;z.TI(q,false);q[23]=255;q[20]=1;z.TI(q,false);q[20]=0;memset(q+20,255,16);z.TI(q,false);q=z.QI(IR::offsets[j],m);z.transform[3]=0x3f000000;z.TI(q,false);z.transform[3]=0x3f800000;z.H(z.A(z.textures)+0x14,32);z.TI(q,false);z.H(z.A(z.textures)+0x14,64);z.H(z.A(q)+4,132);z.TI(q,false);z.H(z.A(q)+4,uint16_t(m));z.TI(q,true);}
 ++nquad;}}
 assert(nquad==180&&okstates==900);printf("PASS %u exact icon quads / %u asset variants, opaque all-black current state restored RGB only. White normal, dim alpha, partial colors, nonidentity alpha transform, wrong member, resource/caller/dimensions unchanged.\n",nquad,okstates);
}
