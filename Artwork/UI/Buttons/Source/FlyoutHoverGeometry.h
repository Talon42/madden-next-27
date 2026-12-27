#pragma once
namespace FlyoutHoverGeometry {
// Read-only first-stage color test; inspect 4 rendered vertices, no native VM or D3D queries.
inline bool MaybeRed(const void* raw,unsigned stride){
    if(!raw||stride!=32)return false;const auto* v=static_cast<const uint8_t*>(raw);
    for(unsigned off=8;off<=28;++off){
        uint32_t c=0;memcpy(&c,v+off,4);if(c!=0xffb42828u)continue;
        bool all=true;for(unsigned i=1;i<4;++i){memcpy(&c,v+i*stride+off,4);if(c!=0xffb42828u){all=false;break;}}
        if(all)return true;
    }return false;
}

inline bool Apply(const void* raw,unsigned stride,unsigned colorOffset,uint8_t (&copy)[128]){
    if(!raw||stride!=32||colorOffset<8||colorOffset>28)return false;
    const auto* v=static_cast<const uint8_t*>(raw);float x[4]{},y[4]{};
    float x0=16384.f,x1=-16384.f,y0=16384.f,y1=-16384.f;
    for(unsigned i=0;i<4;++i){
      memcpy(x+i,v+i*stride,4);memcpy(y+i,v+i*stride+4,4);
      if(!(x[i]>-16384&&x[i]<16384&&y[i]>-16384&&y[i]<16384))return false;
      uint32_t c=0;memcpy(&c,v+i*stride+colorOffset,4);if(c!=0xffb42828u)return false;
      if(x[i]<x0)x0=x[i];if(x[i]>x1)x1=x[i];if(y[i]<y0)y0=y[i];if(y[i]>y1)y1=y[i];
    }
    const float w=x1-x0,h=y1-y0;
    // Native hovered fill is 15 logical px tall and roughly168 wide.
    // Different aspect/display scales are permitted, never horizontal separator strips.
    if(!(h>=8.f&&h<=128.f&&w>=80.f&&w/h>=8.f&&w/h<=22.f))return false;
    unsigned corners=0;
    for(unsigned i=0;i<4;++i){
      const bool loX=x[i]-x0<.025f,hiX=x1-x[i]<.025f,loY=y[i]-y0<.025f,hiY=y1-y[i]<.025f;
      if(loX==hiX||loY==hiY)return false;const unsigned c=unsigned(hiX)+2*unsigned(hiY),mask=1u<<c;
      if(corners&mask)return false;corners|=mask;
    }
    if(corners!=15)return false;
    memcpy(copy,v,128);const float shift=h/15.f;
    for(unsigned i=0;i<4;++i){const float yy=y[i]-shift;memcpy(copy+i*stride+4,&yy,4);}
    return true;
}
}
