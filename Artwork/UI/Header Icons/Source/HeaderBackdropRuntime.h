#pragma once
#include "HeaderBackdropRoutes.generated.h"
namespace HeaderBackdrop {
struct Owner{const HeaderBackdropRoutes::Route* route=nullptr;uintptr_t base=0;unsigned offset=0,role=0;};
struct Lookup{const HeaderBackdropRoutes::Route* map[26][84]{};constexpr Lookup(){for(const auto& r:HeaderBackdropRoutes::routes)if(r.group<26&&r.member<84)map[r.group][r.member]=&r;}};
constexpr Lookup Map{};
uint8_t reports[26][84]{};
Owner Locate(const uint8_t* p,const uintptr_t (&globals)[4]){
    Owner out{};const auto w=reinterpret_cast<uintptr_t>(p);uintptr_t contexts[4]{};
    __try{for(unsigned j=0;j<4;++j){if(!Safe(globals[j],4))continue;const auto ctx=U32(globals[j]);if(!ctx||!Safe(ctx+0x44,8))continue;bool repeat=false;for(unsigned k=0;k<j;k++)if(contexts[k]==ctx)repeat=true;if(repeat)continue;contexts[j]=ctx;
      const auto n=U32(ctx+0x44),rows=U32(ctx+0x48);if(!n||n>224||!Safe(rows,n*20))continue;
      for(unsigned i=0;i<n;++i){const auto row=rows+20*i,gm=U32(row+4),g=gm&65535,m=gm>>16;if(g>=26||m>=84)continue;const auto* r=Map.map[g][m];if(!r)continue;
        const auto base=U32(row+16);if(!base||w<base||w-base>=r->size)continue;
        const unsigned off=unsigned(w-base);if(off<r->first||(off-r->first)%76||(off-r->first)/76>=4||!Safe(base,16))continue;
        if(U32(base)!=r->objects||U32(base+4)!=base+r->objectOffset||U32(base+8)!=r->descriptors||U32(base+12)!=base+r->descriptorOffset)continue;
        const unsigned role=(off-r->first)/76;if(out.route&&(out.route!=r||out.base!=base))return {};out={r,base,off,role};
      }
    }}__except(EXCEPTION_EXECUTE_HANDLER){return {};}
    return out;
}
// Native FR139 two cap quadrilateral orientations. Do not alter actual alpha, tint,
// flags, resource/cache, or the native current transform. Geometry only in a renderer-local copy.
// Existing texture FR139: native single slot0 8x32. Exact registry entry pointer, not guessed texture.
bool ResourceMatch(const uint8_t* p,const void* resource,uintptr_t regGlobal){
    const auto r=reinterpret_cast<uintptr_t>(resource);if(!r||!Safe(regGlobal,4)||!Safe(r,0x2c)||U16(p+2)!=0||U16(p+4)!=139||U16(p+6)!=11)return false;
    __try{auto bank=U32(regGlobal);if(!Safe(bank,16))return false;auto libs=U32(bank+0xc);if(!Safe(libs,12*36))return false;auto lib=libs+11*36;
      unsigned count=U16(reinterpret_cast<const uint8_t*>(lib+0x1e));auto cache=U32(lib+0x20);if(count!=170||!Safe(cache+139*8,8)||U32(cache+139*8+4)!=r)return false;
      if(U32(r+0x28)||U32(r+0x10)!=1)return false;auto textures=U32(r+0x14),groups=U32(r+0x24);if(!Safe(groups,16)||U16(reinterpret_cast<const uint8_t*>(groups+8))!=0||!Safe(textures,36))return false;
      return U16(reinterpret_cast<const uint8_t*>(textures+0x14))==8&&U16(reinterpret_cast<const uint8_t*>(textures+0x16))==32;
    }__except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
struct Info{Owner own{};unsigned reason=0;};
bool Select(const void* quad,const void* resource,uintptr_t ip,uint8_t (&copy)[76],Info& info,const uintptr_t (&globals)[4]=ButtonTrial::VmGlobals,uintptr_t regGlobal=RegistryGlobal){
    info={};if(ip!=Caller||!quad)return false;auto* p=static_cast<const uint8_t*>(quad);
    __try{
      if(!(p[0]&2)||(p[0]&8)||U16(p+4)!=139||U16(p+6)!=11)return false;
      if(!Safe(reinterpret_cast<uintptr_t>(p),76)||U32(reinterpret_cast<uintptr_t>(p)+8)!=0xffffffffu)return false;
      info.own=Locate(p,globals);if(!info.own.route)return false;const auto role=info.own.role,orient=role&1u;
      if(memcmp(p+36,HeaderBackdropRoutes::OldUV[orient],16)||memcmp(p+52,HeaderBackdropRoutes::OldXY[role],24)){info.reason=1;return false;}
      if(!ResourceMatch(p,resource,regGlobal)){info.reason=2;return false;}
      // The existing texture's opaque column1 is sampled at its texel center U=48.
      // V22..160 matched actual FILE gradient via native bilinear model. Two half-quads
      // tile each cell exactly, retain 3px divider and actual native tint/state.
      memcpy(copy,p,76);memcpy(copy+36,HeaderBackdropRoutes::NewUV[role],16);memcpy(copy+52,HeaderBackdropRoutes::NewXY[role],24);info.reason=3;return true;
    }__except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
void Report(const Info& info,bool changed){if(!info.own.route||!info.reason)return;const auto& r=*info.own.route;uint8_t bit=changed?uint8_t(1u<<info.own.role):uint8_t(1u<<(info.reason+4));if(reports[r.group][r.member]&bit)return;reports[r.group][r.member]|=bit;Log("HeaderBackdrop: route %u/%u offset=%x role=%u %s.",r.group,r.member,info.own.offset,info.own.role,changed?"native opaque gradient cell aligned":"stock retained (guard)");}
}