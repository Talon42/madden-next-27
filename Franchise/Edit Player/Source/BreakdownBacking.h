#pragma once
#include <cstdint>
#include <cstring>
namespace BreakdownBacking {
constexpr unsigned Size=123844,Fill=0xc27c,Owner=0x6584,Ref=0x29e4;
constexpr uint8_t Expected[76]={
  0,0,0,0,255,255,255,255,255,255,255,255,0,0,0,0,0,0,0,0,0,0,0,255,0,0,0,255,0,0,0,255,0,0,0,255,
  0,0,0,0,0,1,0,0,0,1,0,1,0,0,0,1,112,255,208,255,0,0,16,12,208,255,0,0,16,12,240,0,0,0,112,255,240,0,0,0
};
inline uint32_t Read32(const uint8_t* p){uint32_t x;std::memcpy(&x,p,4);return x;}
inline bool Patch(uint8_t* p,size_t n){
 if(!p||n!=Size||Read32(p+0x350)!=Owner||Read32(p+Ref-4)!=Owner||Read32(p+Ref)!=Fill||
    Read32(p+Owner+8)!=0x43450000u||Read32(p+Owner+12)!=0x43f40000u||
    std::memcmp(p+Fill,Expected,76))return false;
 // The earlier FB removal already hides the truly orphaned outline, and
 // its remaining blank left slot is the only row whose fill is removed.
 constexpr unsigned strips[]={0xc2c8,0xc314,0xc360,0xc3ac};
 for(auto at:strips)for(unsigned v=0;v<4;++v)if(p[at+23+4*v]!=0)return false;
 for(unsigned v=0;v<4;++v)p[Fill+23+4*v]=0;
 return true;
}
}
