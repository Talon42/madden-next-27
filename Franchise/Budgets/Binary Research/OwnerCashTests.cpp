#include "OwnerCashMath.h"
#include <cassert>
#include <cstring>

using namespace OwnerCashMath;
static_assert(SeasonNet(0,0,50000,50000)==0);
static_assert(SeasonNet(2617,2373,50000,50000)==244);
static_assert(SeasonNet(12,13,50000,50000)==-1);
static_assert(SeasonNet(12,13,50000,46000)==0);
static_assert(SeasonNet(10,13,50000,46000)==-1);
static_assert(SeasonNet(49435,4993,50000,50000)==44442);
static_assert(SeasonNet(4993,49435,50000,50000)==-44442);
static_assert(SeasonNet(0,0,0,50000)==0);
static_assert(SeasonNet(62000,10100,50000,52000)==51496);
static_assert(MagnitudeDollars(INT32_MIN,50000)==107374182400000ULL);
static_assert(MagnitudeDollars(1498+39092+44442+45700,50000)==6536600000ULL);
int main(){
    char text[40]{};
    assert(!FormatWide(text,85899,50000)); // stock amount still fits
    assert(FormatWide(text,85900,50000)&&std::strcmp(text,"$4.295B")==0);
    assert(FormatWide(text,130732,50000)&&std::strcmp(text,"$6.536B")==0);
    assert(FormatWide(text,-130732,50000)&&std::strcmp(text,"$- 6.536B")==0);
    assert(FormatWide(text,620000,50000)&&std::strcmp(text,"$31.000B")==0);
    assert(FormatWide(text,130732,52000)&&std::strcmp(text,"$6.798B")==0);
    std::puts("Owner cash: normal, negative, mixed units, Year 4 and late bounds passed.");
}
