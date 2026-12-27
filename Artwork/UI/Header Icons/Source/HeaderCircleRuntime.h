#pragma once
// Included inside PortraitCenter, using the existing guarded 6DF250 render hook.
#include "HeaderCircleRoutes.generated.h"
#include "HeaderIconRoutes.generated.h"
namespace HeaderCircle {
struct Owner {const HeaderCircleRoutes::Route* route=nullptr;uintptr_t base=0;unsigned offset=0,index=0;};
bool enabled=false;
uint8_t reports[26][84]{};
struct Lookup{const HeaderCircleRoutes::Route* map[26][84]{};constexpr Lookup(){for(const auto& r:HeaderCircleRoutes::routes)if(r.group<26&&r.member<84)map[r.group][r.member]=&r;}};
constexpr Lookup Map{};
Owner Locate(const uint8_t* p,const uintptr_t (&globals)[4]){
    Owner out{};const auto w=reinterpret_cast<uintptr_t>(p);uintptr_t contexts[4]{};
    __try{for(unsigned j=0;j<4;++j){if(!Safe(globals[j],4))continue;const auto ctx=U32(globals[j]);if(!ctx||!Safe(ctx+0x44,8))continue;bool repeat=false;for(unsigned k=0;k<j;k++)if(contexts[k]==ctx)repeat=true;if(repeat)continue;contexts[j]=ctx;
      const auto n=U32(ctx+0x44),rows=U32(ctx+0x48);if(!n||n>224||!Safe(rows,n*20))continue;
      for(unsigned i=0;i<n;++i){const auto row=rows+20*i,gm=U32(row+4),g=gm&65535,m=gm>>16;if(g>=26||m>=84)continue;const auto* r=Map.map[g][m];if(!r)continue;
        const auto base=U32(row+16);if(!base||w<base||w-base>=r->size||!Safe(base,16))continue;
        if(U32(base)!=r->objects||U32(base+4)!=base+r->objectOffset||U32(base+8)!=r->descriptors||U32(base+12)!=base+r->descriptorOffset)continue;
        const unsigned off=unsigned(w-base);for(unsigned k=r->begin;k<r->begin+r->count;k++){if(HeaderCircleRoutes::offsets[k].quad!=off)continue;if(out.route&&(out.route!=r||out.base!=base))return {};out={r,base,off,k};break;}
      }
    }}__except(EXCEPTION_EXECUTE_HANDLER){return {};}
    return out;
}
constexpr uint16_t UV[]={0,0,256,0,256,256,0,256};
constexpr int16_t XY[]={0,0,0,512,0,0,512,512,0,0,512,0};
// Native 6D9C50 resource cache identity for actual FRONT_END group 11 member 132.
bool ResourceMatch(const uint8_t* p,const void* resource,uintptr_t regGlobal,unsigned member=132,unsigned dim=32){
    const auto r=reinterpret_cast<uintptr_t>(resource);if(!r||!Safe(regGlobal,4)||!Safe(r,0x2c)||U16(p+2)!=0||U16(p+4)!=member||U16(p+6)!=11)return false;
    __try{auto bank=U32(regGlobal);if(!Safe(bank,16))return false;auto libs=U32(bank+0xc);if(!Safe(libs,12*36))return false;auto lib=libs+11*36;
      unsigned count=U16(reinterpret_cast<const uint8_t*>(lib+0x1e));auto cache=U32(lib+0x20);if(count!=170||!Safe(cache+member*8,8)||U32(cache+member*8+4)!=r)return false;
      if(U32(r+0x28)||U32(r+0x10)!=1)return false;auto textures=U32(r+0x14),groups=U32(r+0x24);if(!Safe(groups,16)||U16(reinterpret_cast<const uint8_t*>(groups+8))!=0||!Safe(textures,36))return false;
      return U16(reinterpret_cast<const uint8_t*>(textures+0x14))==dim&&U16(reinterpret_cast<const uint8_t*>(textures+0x16))==dim;
    }__except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
// Current label is the *exact same destination descriptor/buffer* originally used for 'i'.
// Native type5 method3 writes its actual current NUL-terminated label into that buffer.
char CurrentLabel(const uint8_t* p,const Owner& own){
    const auto w=reinterpret_cast<uintptr_t>(p)+76;if(!own.route||!Safe(w,40))return 0;
    __try{
      const auto* widget=reinterpret_cast<const uint8_t*>(w);if(widget[2]!=12||widget[3]!=1||U16(widget+4)!=0xffff)return 0;
      const auto desc=U32(w+32);if(desc!=own.base+HeaderCircleRoutes::offsets[own.index].descriptor||!Safe(desc,12)||U32(desc)!=1||U32(desc+4)!=1)return 0;
      const auto tx=U32(desc+8);if(tx!=own.base+HeaderCircleRoutes::offsets[own.index].text||!Safe(tx,2))return 0;
      const auto* text=reinterpret_cast<const char*>(tx);return text[1]?0:text[0];
    }__except(EXCEPTION_EXECUTE_HANDLER){return 0;}
}
struct Info{Owner own{};unsigned reason=0;char label=0;int dx=0;};
bool Select(const void* quad,const void* resource,uintptr_t ip,uint8_t (&copy)[76],Info& info,const uintptr_t (&globals)[4]=ButtonTrial::VmGlobals,uintptr_t regGlobal=RegistryGlobal){
    info={};if(ip!=Caller||!quad)return false;auto* p=static_cast<const uint8_t*>(quad);
    __try{
      if(!(p[0]&2)||(p[0]&8)||U16(p+4)!=132||U16(p+6)!=11)return false;
      if(!Safe(reinterpret_cast<uintptr_t>(p),76)||U32(reinterpret_cast<uintptr_t>(p)+8)!=0xffffffffu||memcmp(p+36,UV,sizeof UV)||memcmp(p+52,XY,sizeof XY))return false;
      info.own=Locate(p,globals);if(!info.own.route)return false;
      info.label=CurrentLabel(p,info.own);if(info.label!='?'&&info.label!='X'){info.reason=1;return false;}
      if(!ResourceMatch(p,resource,regGlobal)){info.reason=2;return false;}
      // Screenshot-calibrated native local shifts at verified512 units. The circle's size,
      // Y, color, alpha, UV and source widget/interaction bounds do not change.
      info.dx=info.label=='?'?-10:-17;memcpy(copy,p,76);for(unsigned i=0;i<4;i++){int16_t x=0;memcpy(&x,p+52+i*6,2);x=int16_t(x+info.dx);memcpy(copy+52+i*6,&x,2);}info.reason=info.label=='?'?3:4;return true;
    }__except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
void Report(const Info& info,bool changed){if(!info.own.route||!info.reason)return;const auto& r=*info.own.route;const auto b=uint8_t(1u<<info.reason);if(reports[r.group][r.member]&b)return;reports[r.group][r.member]|=b;Log("HeaderCircle: route %u/%u offset=%x label=%c shift=%d %s.",r.group,r.member,info.own.offset,info.label?info.label:'-',info.dx,changed?"exact native circle alignment applied":"stock retained (guard)");}
bool VerifyArchive(){constexpr uint8_t exact[]={0xe1,0x70,0x29,0x4e,0x2a,0xfb,0xcd,0x38,0x5f,0xff,0x7e,0x51,0x3e,0x24,0x7c,0x66,0x4d,0xda,0x4a,0x70,0x28,0x6c,0x96,0x13,0xcd,0xed,0xe4,0x67,0x2d,0xb5,0x07,0xc5};return ButtonTrial::ArchiveExact(L"data0\\UIS_LIB_FRONT_END.dat",6404288,exact);}
}
namespace HeaderIcon {
struct Owner{const HeaderIconRoutes::Route* route=nullptr;uintptr_t base=0;unsigned offset=0;};
struct Lookup{const HeaderIconRoutes::Route* map[26][84]{};constexpr Lookup(){for(const auto& r:HeaderIconRoutes::routes)if(r.group<26&&r.member<84)map[r.group][r.member]=&r;}};
constexpr Lookup Map{};
uint8_t reports[26][84]{};
Owner Locate(const uint8_t* p,const uintptr_t (&globals)[4]){
    Owner out{};const auto w=reinterpret_cast<uintptr_t>(p);uintptr_t contexts[4]{};
    __try{for(unsigned j=0;j<4;++j){if(!Safe(globals[j],4))continue;const auto ctx=U32(globals[j]);if(!ctx||!Safe(ctx+0x44,8))continue;bool repeat=false;for(unsigned k=0;k<j;k++)if(contexts[k]==ctx)repeat=true;if(repeat)continue;contexts[j]=ctx;
      const auto n=U32(ctx+0x44),rows=U32(ctx+0x48);if(!n||n>224||!Safe(rows,n*20))continue;
      for(unsigned i=0;i<n;++i){const auto row=rows+20*i,gm=U32(row+4),g=gm&65535,m=gm>>16;if(g>=26||m>=84)continue;const auto* r=Map.map[g][m];if(!r)continue;
        const auto base=U32(row+16);if(!base||w<base||w-base>=r->size||!Safe(base,16))continue;
        if(U32(base)!=r->objects||U32(base+4)!=base+r->objectOffset||U32(base+8)!=r->descriptors||U32(base+12)!=base+r->descriptorOffset)continue;
        const unsigned off=unsigned(w-base);if(!HeaderIconRoutes::Has(*r,off))continue;if(out.route&&(out.route!=r||out.base!=base))return {};out={r,base,off};
      }
    }}__except(EXCEPTION_EXECUTE_HANDLER){return {};}
    return out;
}
constexpr int16_t XY[]={128,32,0,384,32,0,384,288,0,128,288,0};
constexpr uint32_t BlackOpaque=0xff000000u;
struct Info{Owner own{};unsigned member=0,reason=0;};
bool Select(const void* quad,const void* resource,const uint32_t* transform,uintptr_t ip,uint8_t (&copy)[76],Info& info,const uintptr_t (&globals)[4]=ButtonTrial::VmGlobals,uintptr_t regGlobal=RegistryGlobal){
    info={};if(ip!=Caller||!quad)return false;auto* p=static_cast<const uint8_t*>(quad);
    __try{
      if(!(p[0]&2)||(p[0]&8)||U16(p+6)!=11)return false;const auto member=U16(p+4);if(member<134||member>138)return false;
      // Exact opaque black observed on hovered User Profile. No change to white normal,
      // partial tints/gradients, translucent/disabled alpha or unknown native state.
      if(!Safe(reinterpret_cast<uintptr_t>(p),76)||U32(reinterpret_cast<uintptr_t>(p)+8)!=0xffffffffu||memcmp(p+36,HeaderCircle::UV,16)||memcmp(p+52,XY,24))return false;
      for(unsigned i=0;i<4;i++)if(U32(reinterpret_cast<uintptr_t>(p)+20+i*4)!=BlackOpaque)return false;
      info.own=Locate(p,globals);if(!info.own.route)return false;info.member=member;
      if(!transform)transform=ButtonTrial::NativeTransform();
      if(!Safe(reinterpret_cast<uintptr_t>(transform),32)||!ModernButtonVectors::IsIdentity(transform)){info.reason=1;return false;}
      if(!HeaderCircle::ResourceMatch(p,resource,regGlobal,member,64)){info.reason=2;return false;}
      memcpy(copy,p,76);for(unsigned i=0;i<4;++i)memset(copy+20+i*4,255,3);info.reason=3;return true;
    }__except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
void Report(const Info& info,bool changed){if(!info.own.route||!info.reason)return;const auto& r=*info.own.route;const uint8_t bit=uint8_t(1u<<(info.member-134));if(reports[r.group][r.member]&bit)return;reports[r.group][r.member]|=bit;Log("HeaderIcon: route %u/%u member=%u offset=%x %s.",r.group,r.member,info.member,info.own.offset,changed?"opaque native hover black replaced by source-preserving white tint":"stock retained (guard)");}
}