#pragma once
#include "UiFontRoutes.generated.h"
namespace UiFontPolicy {
constexpr unsigned FontCount=19, CacheBytes=64*1024*1024, MaxSceneBytes=2*1024*1024;
constexpr unsigned WidgetReturn=0x6dd611, DrawReturn=0x6c60d7;
constexpr bool Font(unsigned i,unsigned group){return i<FontCount&&group==1;}
constexpr bool Region(UiFontRoutes::Rule r,unsigned widget,unsigned desc){
    return r.size&&r.size<=MaxSceneBytes&&r.objects&&r.descriptors&&
           r.descriptorOffset>=48&&r.descriptorOffset<=r.size&&
           r.descriptors<=(r.size-r.descriptorOffset)/12&&
           widget>=48+r.objects*20&&widget<r.descriptorOffset&&r.descriptorOffset-widget>=36&&
           desc>=r.descriptorOffset&&(desc-r.descriptorOffset)%12==0&&(desc-r.descriptorOffset)/12<r.descriptors;
}
constexpr bool Text(UiFontRoutes::Rule r,unsigned offset,unsigned length){
    return length&&offset>=r.descriptorOffset+r.descriptors*12&&offset<r.size&&length<r.size-offset;
}
constexpr bool Draw(int expected,bool badge,unsigned primitive,unsigned count,unsigned stride,unsigned ip){
    return expected>=0&&unsigned(expected)<FontCount&&!badge&&primitive==4&&count&&count<=2048&&count%2==0&&
           stride==32&&ip==DrawReturn;
}
constexpr bool IsPow2(unsigned n){return n&&(n&(n-1u))==0;}
constexpr bool Format(unsigned w,unsigned h,unsigned wantW,unsigned wantH,unsigned levels,unsigned bpp){
    return w==wantW&&h==wantH&&IsPow2(w)&&IsPow2(h)&&w<=512&&h<=256&&levels==1&&(bpp==1||bpp==2||bpp==4);
}
constexpr bool Pitch(unsigned w,unsigned bpp,int pitch){
    return w<=2048&&(bpp==1||bpp==2||bpp==4)&&pitch>0&&unsigned(pitch)>=w*bpp&&unsigned(pitch)<=65536;
}
constexpr bool Create(unsigned w,unsigned h,unsigned maxW,unsigned maxH,unsigned maxAspect,bool squareOnly){
    return IsPow2(w)&&IsPow2(h)&&w<=2048&&h<=1024&&w<=maxW&&h<=maxH&&
           (!squareOnly||w==h)&&(!maxAspect||((w>=h?w/h:h/w)<=maxAspect));
}
template<class Run,class Emit>
bool Decode(const Run* runs,unsigned count,unsigned w,unsigned h,bool flip,Emit emit){
    if(!runs||!count||!w||!h||w>2048||h>1024)return false;
    const unsigned area=w*h;
    if(count>area)return false;
    unsigned i=0;
    for(unsigned ri=0;ri<count;++ri){
        const auto& r=runs[ri];
        if(!r.n||r.n>area-i)return false;
        for(unsigned j=0;j<r.n;++j,++i)emit(i%w,flip?h-1-i/w:i/w,r.a);
    }
    return i==area;
}
struct Rect {unsigned x,y,w,h;};
inline bool AliasFree(const float* uv,unsigned w,unsigned h,bool flip,const Rect* rect,unsigned count){
    float left=float(w)+1,right=-1,top=float(h)+1,bottom=-1;
    for(unsigned i=0;i<3;++i){
        const float u=uv[i*2],v=uv[i*2+1];
        if(!(u>=0&&u<=1&&v>=0&&v<=1))return false;
        const float x=u*float(w),y=(flip?1.f-v:v)*float(h);
        if(x<left)left=x;
        if(x>right)right=x;
        if(y<top)top=y;
        if(y>bottom)bottom=y;
    }
    constexpr float ep=.015625f;
    for(unsigned j=0;j<count;++j){
        const auto& a=rect[j];
        if(right>float(a.x)+ep&&left<float(a.x+a.w)-ep&&bottom>float(a.y)+ep&&top<float(a.y+a.h)-ep)
            return false;
    }
    return true;
}
}
