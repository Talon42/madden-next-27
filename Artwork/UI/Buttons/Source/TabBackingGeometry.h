#pragma once
#include <cstdint>
#include <cstring>
namespace TabBackingGeometry {
constexpr unsigned Size=76;
constexpr int16_t Full=18072;
constexpr int16_t OldXY[2][12]={{-400,-24,0,18072,-24,0,18072,296,0,-400,296,0},{-1120,-24,0,-400,-24,0,-400,296,0,-1120,296,0}};
constexpr uint8_t Colors[2][16]={{0,0,0,170,0,0,0,170,0,0,0,170,0,0,0,170},{0,0,0,27,0,0,0,170,0,0,0,170,0,0,0,27}};
constexpr uint16_t UV[8]={0,0,256,0,256,256,0,256};
inline int Match(const uint8_t* p){
  if(!p||(p[0]&2)||std::memcmp(p+36,UV,16))return -1;
  for(int r=0;r<2;++r)if(!std::memcmp(p+52,OldXY[r],24)&&!std::memcmp(p+20,Colors[r],16))return r;
  return -1;
}
inline bool Apply(const uint8_t* p,int role,uint8_t (&out)[Size]){
  if(role<0||role>1||Match(p)!=role)return false;
  std::memcpy(out,p,Size);
  // Child has native 180-degree Z rotation and a moving end marker.
  // Extend existing solid body in both directions; collapse only the old
  // gradient to the far off-screen edge so it cannot double-darken the body.
  const int16_t x[2][4]={{-Full,Full,Full,-Full},{-Full,-Full,-Full,-Full}};
  for(unsigned i=0;i<4;++i)std::memcpy(out+52+6*i,&x[role][i],2);
  return true;
}
}
