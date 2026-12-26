#pragma once
#include <array>
#include <cstdint>
namespace SimOpportunity {
inline constexpr unsigned Context=0x8e6a20, GateRva=0x78bc, DrawRva=0x78ee;
inline constexpr int RunShift=4;
inline constexpr std::array<unsigned char,25> ClampStock={0x83,0xff,0x19,0x7d,0x07,0xbf,0x19,0,0,0,0xeb,0x0d,0x81,0xff,0xe6,0,0,0,0x7e,0x05,0xbf,0xe6,0,0,0};
inline constexpr std::array<unsigned char,33> DrawPathStock={0x8b,0x0d,0x10,0x6a,0x8e,0,0x68,0,1,0,0,0x51,0xe8,0x3a,0x0d,0x29,0,0x8b,0x8e,0x6c,0x4a,0,0,0x33,0xd2,0x83,0xc4,0x08,0x3b,0xc7,0x0f,0x9c,0xc2};
inline constexpr std::array<unsigned char,5> DrawStock={0x83,0xc4,0x08,0x3b,0xc7};
constexpr int ClampRun(int x){return x<25?25:x>230?230:x;}
constexpr bool ValidRaw(int raw){return raw>=-4096&&raw<=4096;}
constexpr int NewRaw(int raw){return ValidRaw(raw)?raw-RunShift:raw;}
constexpr bool Converted(unsigned draw,int raw){return draw<256&&draw>=unsigned(ClampRun(NewRaw(raw)))&&draw<unsigned(ClampRun(raw));}
constexpr int Slot(unsigned draw,const std::array<unsigned,8>& c){
 if(draw>255||c[7]!=256||c[0]>256)return -1;
 for(unsigned j=1;j<8;++j)if(c[j]<c[j-1]||c[j]>256)return -1;
 for(unsigned j=0;j<8;++j)if(draw<=c[j])return int(j);
 return -1;
}
constexpr unsigned Group(int slot){
 return slot==0||slot==1||slot==4||slot==6||slot==7?0u:slot==2?1u:slot==3?2u:slot==5?3u:4u;
}
constexpr std::array<unsigned char,5> Jump(std::uint32_t from,std::uint32_t to){
 std::array<unsigned char,5>a{0xe9,0,0,0,0};auto rel=to-(from+5);
 for(unsigned i=0;i<4;++i)a[i+1]=static_cast<unsigned char>(rel>>(8*i));return a;
}
}
