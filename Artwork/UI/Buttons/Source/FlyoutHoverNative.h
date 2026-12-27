#pragma once
namespace FlyoutHoverNative {
struct Route {unsigned group,member,size,objects,descriptors,descriptorOffset,firstWidget;};
constexpr Route Routes[]={
  {0,8,34959,64,80,22040,18776},
  {3,13,51380,92,120,30820,27436},
  {9,24,36066,64,90,22060,18796},
};
inline uint32_t U(uintptr_t p){uint32_t v=0;memcpy(&v,reinterpret_cast<const void*>(p),4);return v;}
constexpr bool Offset(const Route& r,unsigned off){
    for(unsigned row=0;row<10;row++)for(unsigned quad=0;quad<4;quad++)
        if(off==r.firstWidget+344*row-304+76*quad)return true;
    return false;
}
inline bool Select(const void* quad,uintptr_t ip,const uintptr_t (&globals)[4]=VmGlobals){
    if(!NativeCaller(ip)||!ReadSpan(quad,76))return false;
    const auto* p=static_cast<const uint8_t*>(quad);if(!QuadResource(p))return false;
    const auto w=reinterpret_cast<uintptr_t>(p);uintptr_t seenCtx[4]{},owner=0;
    __try{
      for(unsigned i=0;i<4;++i){if(!ReadSpan(reinterpret_cast<const void*>(globals[i]),4))continue;
        const auto ctx=U(globals[i]);bool dup=false;for(unsigned k=0;k<i;k++)if(seenCtx[k]==ctx)dup=true;seenCtx[i]=ctx;
        if(!ctx||dup||!ReadSpan(reinterpret_cast<const void*>(ctx+0x44),8))continue;
        const auto n=U(ctx+0x44),rows=U(ctx+0x48);if(!n||n>224||!ReadSpan(reinterpret_cast<const void*>(rows),20*n))continue;
        for(unsigned j=0;j<n;j++){const auto row=rows+20*j,gm=U(row+4),g=gm&65535,m=gm>>16;
          for(const auto& r:Routes){if(r.group!=g||r.member!=m)continue;const auto base=U(row+16);
            if(!base||w<base||w-base>=r.size||!Offset(r,unsigned(w-base))||!ReadSpan(reinterpret_cast<const void*>(base),16))continue;
            if(U(base)!=r.objects||U(base+4)!=base+48||U(base+8)!=r.descriptors||U(base+12)!=base+r.descriptorOffset)continue;
            if(owner&&owner!=base)return false;owner=base;
          }
        }
      }
    }__except(EXCEPTION_EXECUTE_HANDLER){return false;}
    return owner!=0;
}
inline bool Verify(const void* p,uintptr_t ip){return Select(p,ip);}
}
