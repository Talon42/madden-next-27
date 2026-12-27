#pragma once
#include <cstdint>
namespace LogoMipMath {
// BGRA DWORD with straight RGB or already-premultiplied RGB; alpha is always coverage.
inline unsigned Channel(std::uint32_t p,unsigned c){return (p>>(8*c))&255u;}
inline std::uint32_t Average(const std::uint32_t* p,unsigned n,bool premultiplied) {
    if(!n||n>4)return 0;
    unsigned sumA=0,weighted[3]{};
    for(unsigned i=0;i<n;++i){
        const unsigned a=Channel(p[i],3);sumA+=a;
        for(unsigned c=0;c<3;++c)weighted[c]+=Channel(p[i],c)*(premultiplied?1u:a);
    }
    const unsigned outA=(sumA+n/2)/n;std::uint32_t out=outA<<24;
    const unsigned denom=premultiplied?n:sumA;
    if(denom)for(unsigned c=0;c<3;++c)out|=((weighted[c]+denom/2)/denom)<<(c*8);
    return out;
}
inline void Downsample(const std::uint32_t* src,unsigned w,unsigned h,std::uint32_t* dst,bool premultiplied) {
    const unsigned nextW=w>1?w/2:1,nextH=h>1?h/2:1;
    for(unsigned y=0;y<nextH;++y)for(unsigned x=0;x<nextW;++x){
        std::uint32_t p[4]{};unsigned n=0;
        for(unsigned yy=0;yy<(h>1?2u:1u);++yy)for(unsigned xx=0;xx<(w>1?2u:1u);++xx)p[n++]=src[(2*y+yy)*w+2*x+xx];
        dst[y*nextW+x]=Average(p,n,premultiplied);
    }
}
// Straight alpha filtering interpolates RGB as well as alpha: fill transparent texels
// immediately adjacent to visible coverage to avoid dark/colored halos. Alpha remains zero.
inline void BleedTransparent(const std::uint32_t* src,std::uint32_t* dst,unsigned w,unsigned h) {
    for(unsigned y=0;y<h;++y)for(unsigned x=0;x<w;++x){
        const unsigned i=y*w+x;const std::uint32_t p=src[i];dst[i]=p;
        if(p>>24)continue;
        unsigned bestA=0,bestD=3;std::uint32_t best=0;
        for(int dy=-1;dy<=1;++dy)for(int dx=-1;dx<=1;++dx){
            const int nx=int(x)+dx,ny=int(y)+dy;if(nx<0||ny<0||nx>=int(w)||ny>=int(h))continue;
            const auto q=src[unsigned(ny)*w+unsigned(nx)];const unsigned a=q>>24,d=unsigned(dx*dx+dy*dy);
            // Prefer nearest visible neighbor, then highest alpha.
            if(a&&(d<bestD||(d==bestD&&a>bestA))){bestD=d;bestA=a;best=q;}
        }
        if(bestA)dst[i]=best&0xffffffu;
    }
}
inline unsigned LevelCount(unsigned w,unsigned h){unsigned n=1;while(w>1||h>1){w=w>1?w/2:1;h=h>1?h/2:1;++n;}return n;}
inline std::size_t Bytes(unsigned w,unsigned h){std::size_t n=0;for(;;){n+=std::size_t(w)*h*4;if(w==1&&h==1)return n;w=w>1?w/2:1;h=h>1?h/2:1;}}
}
