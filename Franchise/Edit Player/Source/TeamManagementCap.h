#pragma once
#include <cstdint>
#include <cstring>
namespace TeamManagementCap {
constexpr unsigned Cap=0x7ca94,Owner=0x5ad20,Body=0x7c9fc,Fade=0x7ca48;
constexpr uint8_t Expected[76]={3,0,0,0,29,0,6,0,255,255,255,255,0,0,0,0,0,0,0,0,180,40,40,255,180,40,40,255,180,40,40,255,180,40,40,255,125,0,73,0,194,0,73,0,194,0,183,0,128,0,183,0,209,255,24,1,0,0,104,255,24,1,0,0,104,255,0,0,0,0,209,255,0,0,0,0};
constexpr int16_t BodyX[4]={-18072,18072,18072,-18072};
inline uint32_t Word(const uint8_t* p){uint32_t x;std::memcpy(&x,p,4);return x;}
inline int16_t Half(const uint8_t* p){int16_t x;std::memcpy(&x,p,2);return x;}
inline bool Patch(uint8_t* p,size_t n){
 if(!p||n<Cap+76||Word(p)!=1421||Word(p+4)!=0xafd00||Word(p+8)!=779||Word(p+12)!=0xb6e00||Word(p+16)!=190||Word(p+20)!=0xb92fc)return false;
 if(Word(p+Owner+36)!=0x43340000u||Word(p+Owner+116)!=Body||Word(p+Owner+120)!=Fade||Word(p+Owner+128)!=Cap||std::memcmp(p+Cap,Expected,76))return false;
 // Only hide the old end decoration if the same owner's full-width body and
 // collapsed fade are already active. Preserve the underlying cap/hit graph.
 for(unsigned i=0;i<4;++i)if(Half(p+Body+52+6*i)!=BodyX[i]||Half(p+Fade+52+6*i)!=-18072)return false;
 for(unsigned i=0;i<4;++i)p[Cap+23+4*i]=0;
 return true;
}
}
