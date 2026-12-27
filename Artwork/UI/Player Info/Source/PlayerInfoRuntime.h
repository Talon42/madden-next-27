#pragma once
namespace PlayerInfoCircle {
struct Route { unsigned group,member,size,objects,objectOffset,descriptors,descriptorOffset,quad,descriptor,text; };
constexpr Route Routes[]={
    {3,23,624533,1185,48,628,454688,436948,461816,483256},
    {4,1,631464,1222,48,645,455564,435024,462092,483284},
    {6,2,624533,1185,48,628,454688,436948,461816,483256},
    {7,8,624533,1185,48,628,454688,436948,461816,483256},
    {7,14,719178,1416,48,775,515664,469736,522936,546832},
    {9,12,624533,1185,48,628,454688,436948,461816,483256},
    {10,2,624533,1185,48,628,454688,436948,461816,483256},
    {16,7,719178,1416,48,775,515664,469736,522936,546832},
    {22,9,521924,1028,48,410,381012,379148,385896,404260},
};
struct Lookup {const Route* routes[26][84]{};constexpr Lookup(){for(const auto& r:Routes)routes[r.group][r.member]=&r;}};constexpr Lookup Map{};
struct Owner{const Route* route=nullptr;uintptr_t base=0;bool clone=false;};
Owner Locate(const uint8_t* p,const uintptr_t (&globals)[4]){
    Owner out{};const auto w=reinterpret_cast<uintptr_t>(p);uintptr_t ctxs[4]{};
    __try{for(unsigned j=0;j<4;++j){
      if(!Safe(globals[j],4))continue;const auto ctx=U32(globals[j]);if(!ctx||!Safe(ctx+0x44,8))continue;
      bool repeat=false;for(unsigned k=0;k<j;k++)if(ctxs[k]==ctx)repeat=true;if(repeat)continue;ctxs[j]=ctx;
      const auto n=U32(ctx+0x44),rows=U32(ctx+0x48);if(!n||n>224||!Safe(rows,n*20))continue;
      for(unsigned i=0;i<n;++i){const auto row=rows+i*20,gm=U32(row+4),g=gm&65535,m=gm>>16;if(g>=26||m>=84)continue;
        const auto* r=Map.routes[g][m];if(!r)continue;
        const auto base=U32(row+16);if(!base||w<base||w-base!=r->quad||!Safe(base,24))continue;
        const bool exact=U32(base)==r->objects&&U32(base+4)==base+r->objectOffset&&U32(base+8)==r->descriptors&&U32(base+12)==base+r->descriptorOffset;
        const bool clone=g==16&&m==7&&U32(base)==1421&&U32(base+4)==base+0xafd00&&U32(base+8)==779&&U32(base+12)==base+0xb6e00&&U32(base+16)==190&&U32(base+20)==base+0xb92fc;
        if(!exact&&!clone)continue;if(out.route&&(out.route!=r||out.base!=base))return {};out={r,base,clone};
      }
    }}__except(EXCEPTION_EXECUTE_HANDLER){return {};}return out;
}
bool Select(const void* quad,const void* resource,uintptr_t ip,const uintptr_t (&globals)[4]=ButtonTrial::VmGlobals,uintptr_t regGlobal=RegistryGlobal){
    if(ip!=Caller||!quad||!Safe(reinterpret_cast<uintptr_t>(quad),116))return false;const auto* p=static_cast<const uint8_t*>(quad);
    __try{
      if(!(p[0]&2)||(p[0]&8)||U16(p+4)!=132||U16(p+6)!=11||U32(reinterpret_cast<uintptr_t>(p)+8)!=0xffffffffu||
           memcmp(p+36,HeaderCircle::UV,16)||memcmp(p+52,HeaderCircle::XY,24))return false;
      const auto own=Locate(p,globals);if(!own.route)return false;const auto& r=*own.route;
      const auto* widget=p+76;if(widget[2]!=12||widget[3]!=1||U16(widget+4)!=0xffff)return false;
      const auto desc=U32(reinterpret_cast<uintptr_t>(widget)+32);
      if(desc!=own.base+(own.clone?756328:r.descriptor)||!Safe(desc,12)||U32(desc)!=1||U32(desc+4)!=1)return false;
      const auto tx=U32(desc+8);
      // Clone retains the original primitive and relocates descriptor table. Limit exact live
      // descriptor to an owned one-character buffer; no external/foreign string accepted.
      if((!own.clone&&tx!=own.base+r.text)||(own.clone&&(tx<own.base||tx-own.base>=759922))||!Safe(tx,2))return false;
      const auto* txt=reinterpret_cast<const char*>(tx);if(txt[0]!='i'||txt[1])return false;
      return HeaderCircle::ResourceMatch(p,resource,regGlobal);
    }__except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
}
