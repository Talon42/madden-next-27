#pragma once
#include <cstdint>
#include <cstring>
namespace TeamManagementBacking {
constexpr unsigned Body=0x7c9fc, Fade=0x7ca48, Owner=0x5ad20;
constexpr uint8_t Expected[2][76]={
  {0,0,0,0,255,255,255,255,255,255,255,255,0,0,0,0,0,0,0,0,0,0,0,170,0,0,0,170,0,0,0,170,0,0,0,170,0,0,0,0,0,1,0,0,0,1,0,1,0,0,0,1,112,254,232,255,0,0,152,70,232,255,0,0,152,70,40,1,0,0,112,254,40,1,0,0},
  {0,0,0,0,255,255,255,255,255,255,255,255,0,0,0,0,0,0,0,0,0,0,0,27,0,0,0,170,0,0,0,170,0,0,0,27,0,0,0,0,0,1,0,0,0,1,0,1,0,0,0,1,160,251,232,255,0,0,112,254,232,255,0,0,112,254,40,1,0,0,160,251,40,1,0,0}
};
inline uint32_t Read32(const uint8_t* p){uint32_t x;std::memcpy(&x,p,4);return x;}
inline bool Patch(uint8_t* p,size_t n){
 if(!p||n<Fade+76||Read32(p)!=1421||Read32(p+4)!=0xafd00||Read32(p+8)!=779||Read32(p+12)!=0xb6e00||Read32(p+16)!=190||Read32(p+20)!=0xb92fc)return false;
 if(Read32(p+Owner+36)!=0x43340000u||Read32(p+Owner+116)!=Body||Read32(p+Owner+120)!=Fade||
 std::memcmp(p+Body,Expected[0],76)||std::memcmp(p+Fade,Expected[1],76))return false;
 // Existing 180-degree child continues to follow its native dynamic marker.
 // Expand only solid body's X range, and collapse the old fade outside the viewport.
 constexpr int16_t x[2][4]={{-18072,18072,18072,-18072},{-18072,-18072,-18072,-18072}};
 for(unsigned r=0;r<2;++r)for(unsigned i=0;i<4;++i)std::memcpy(p+(r?Fade:Body)+52+6*i,&x[r][i],2);
 return true;
}
}
