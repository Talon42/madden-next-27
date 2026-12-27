#include "ButtonVectors.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <initializer_list>
using namespace ModernButtonVectors;
int main(){
 unsigned char bank[7*Size];std::memcpy(bank,Pattern,sizeof bank);
 const auto read=[&](const void* p,unsigned n){auto a=(std::uintptr_t)p,b=(std::uintptr_t)bank;return a>=b&&n<=sizeof bank&&a-b<=sizeof bank-n;};
 unsigned checks=0;
 for(int r=0;r<7;++r){const auto p=bank+r*Size;assert(Classify(p,read)==r);++checks;
  for(bool identity:{false,true}){unsigned char out[Size]{};const bool ok=Recolor(p,r,identity,out);assert(ok==(identity||r==0||r==4));++checks;if(ok){for(unsigned i=0;i<Size;++i)if(i<ColorOffset||i>=ColorOffset+16||(i-ColorOffset)%4==3){assert(out[i]==p[i]);++checks;}}}
 }
 // Exact full-neighbor scope: lonely gray quad and corruption are not buttons.
 const auto lonely=[&](const void* p,unsigned len){return p==bank&&len<=Size;};assert(Classify(bank,lonely)<0);++checks;
 for(unsigned i=0;i<4*Size;++i){bank[i]^=1;for(unsigned r=0;r<7;++r){assert(Classify(bank+r*Size,read)<0);++checks;}bank[i]^=1;}
 for(unsigned i=4*Size;i<7*Size;++i){bank[i]^=1;for(unsigned r=4;r<7;++r){assert(Classify(bank+r*Size,read)<0);++checks;}bank[i]^=1;}
 for(unsigned i=0;i<7;++i)std::memset(bank+i*Size+12,0xff,4); for(unsigned i=0;i<7;++i){assert(Classify(bank+i*Size,read)==(int)i);unsigned char out[Size]{};assert(Recolor(bank+i*Size,i,true,out));assert(!std::memcmp(out+12,bank+i*Size+12,4));checks+=3;}
 std::uint32_t t[]={0x3f800000,0x3f800000,0x3f800000,0x3f800000,0,0,0,0};assert(IsIdentity(t));++checks;for(auto& x:t){x^=1;assert(!IsIdentity(t));x^=1;++checks;}
 std::printf("PASS %u exact template/neighbor/geometry/alpha/state cases\n",checks);
}


