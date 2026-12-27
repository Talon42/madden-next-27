#pragma once
#include "TabBackingGeometry.h"
#include "TabBackingRoutes.generated.h"
// Include in namespace ButtonTrial, after QuadResource and before DrawWithContext.
// Reuses the existing 0x6DE950 validated untextured quad hook, no new detour.
namespace TabBacking {
struct Owner {const TabBackingRoutes::Route* route=nullptr;uintptr_t base=0;};
inline uint32_t Read32(uintptr_t p){return *reinterpret_cast<const uint32_t*>(p);}
inline bool Shape(uintptr_t b,const TabBackingRoutes::Route& r){
    if(Read32(b)==r.objects&&Read32(b+4)==b+r.objectOffset&&Read32(b+8)==r.descriptors&&Read32(b+12)==b+r.descriptorOffset)return true;
    // Exact live Team Management edit clone shape already independently verified by UiFontTrial.
    return r.group==16&&r.member==7&&Read32(b)==1421&&Read32(b+4)==b+0xafd00&&Read32(b+8)==779&&Read32(b+12)==b+0xb6e00&&Read32(b+16)==190&&Read32(b+20)==b+0xb92fc;
}
inline Owner Locate(const uint8_t* p,int role,const uintptr_t (&globals)[4]=VmGlobals){
    Owner out{};const auto w=reinterpret_cast<uintptr_t>(p);uintptr_t ctxs[4]{};
    __try{
        for(unsigned gi=0;gi<4;++gi){
            if(!ReadSpan(reinterpret_cast<const void*>(globals[gi]),4))continue;
            const auto ctx=Read32(globals[gi]);if(!ctx||!ReadSpan(reinterpret_cast<const void*>(ctx+0x44),8))continue;
            bool repeat=false;for(unsigned j=0;j<gi;++j)if(ctxs[j]==ctx)repeat=true;if(repeat)continue;ctxs[gi]=ctx;
            const auto n=Read32(ctx+0x44),rows=Read32(ctx+0x48);if(!n||n>224||!ReadSpan(reinterpret_cast<const void*>(rows),20*n))continue;
            for(unsigned i=0;i<n;++i){
                const auto row=rows+20*i,gm=Read32(row+4);const auto* r=TabBackingRoutes::Get(gm&65535,gm>>16);if(!r)continue;
                const auto base=Read32(row+16);if(!base||w<base||w-base!=r->first+76u*unsigned(role)||!ReadSpan(reinterpret_cast<const void*>(base),24))continue;
                if(!Shape(base,*r))continue;
                const auto props=base+r->ownerOffset;
                if(!ReadSpan(reinterpret_cast<const void*>(props),124))continue;
                // The same raw template appears in unrelated non-tab UI; the exact
                // owner object, rotated180 and its two relocated draw references, pin it.
                if(Read32(props+36)!=0x43340000u||Read32(props+116)!=base+r->first||Read32(props+120)!=base+r->first+76)continue;
                if(out.route&&(out.route!=r||out.base!=base))return {};
                out={r,base};
            }
        }
    }__except(EXCEPTION_EXECUTE_HANDLER){return {};}
    return out;
}
inline bool Select(const void* quad,uintptr_t ip,uint8_t (&local)[76]){
    if(!NativeCaller(ip)||!quad)return false;
    __try{
        const auto* p=static_cast<const uint8_t*>(quad);
        const int role=TabBackingGeometry::Match(p);if(role<0||!QuadResource(p))return false;
        if(!ReadSpan(p,76)||!Locate(p,role).route)return false;
        return TabBackingGeometry::Apply(p,role,local);
    }__except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
}
