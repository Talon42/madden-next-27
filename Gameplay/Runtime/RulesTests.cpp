#include "../Touchbacks/TouchbackRule.h"
#include <type_traits>
using Touchbacks::TouchbackSpot;
constexpr auto P30=0x41f00000U,N30=0xc1f00000U,P15=0x41700000U,N15=0xc1700000U;
constexpr auto Tee30=0xc1a00000U,Tee35=0xc1700000U;
static_assert(TouchbackSpot(35,0,Tee30,1,0x140,P30)==P15);
static_assert(TouchbackSpot(35,0,Tee35,1,0x144,N30)==N15);
static_assert(TouchbackSpot(20,0,Tee35,1,0x140,N30)==N30);
static_assert(TouchbackSpot(35,4,Tee35,1,0x140,N30)==N30);
static_assert(TouchbackSpot(35,0,N30,1,0x140,N30)==N30);
static_assert(TouchbackSpot(35,0,Tee35,1,0x40,N30)==N30);
static_assert(TouchbackSpot(35,0,Tee35,1,0x1c0,N30)==N30);
static_assert(TouchbackSpot(35,0,Tee35,2,0x140,N30)==N30);
static_assert(TouchbackSpot(35,0,Tee35,1,0x140,0xc1e80000U)==0xc1e80000U);
int main() { return 0; }
