#include "../Source/OwnerCashMath.h"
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
    assert(!FormatWide(text,19999,50000)); // $999.95M remains stock
    assert(!FormatBillions(text,999999999ULL));
    assert(FormatWide(text,20000,50000)&&std::strcmp(text,"$1.00B")==0);
    assert(FormatWide(text,213221,10000)&&std::strcmp(text,"$2.13B")==0);
    assert(FormatBillions(text,1994999999ULL)&&std::strcmp(text,"$1.99B")==0);
    assert(FormatBillions(text,1995000000ULL)&&std::strcmp(text,"$2.00B")==0);
    assert(FormatWide(text,85899,50000)&&std::strcmp(text,"$4.29B")==0);
    assert(FormatWide(text,85900,50000)&&std::strcmp(text,"$4.30B")==0);
    assert(FormatWide(text,130732,50000)&&std::strcmp(text,"$6.54B")==0);
    assert(FormatWide(text,-130732,50000)&&std::strcmp(text,"$- 6.54B")==0);
    assert(FormatWide(text,620000,50000)&&std::strcmp(text,"$31.00B")==0);
    assert(FormatWide(text,130732,52000)&&std::strcmp(text,"$6.80B")==0);
    assert(FormatWide(text,INT32_MIN,50000)&&std::strcmp(text,"$- 107374.18B")==0);
    assert(!FormatWide(text,20000,0));
    assert(!FormatWide(text,20000,0xffffffffu));
    std::puts("Owner cash: normal, negative, mixed units, Year 4 and late bounds passed.");
}
