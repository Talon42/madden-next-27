#include "../Source/TeamRatingScale.h"
#include <cstdio>
#include <cstdlib>
#include <cstddef>
int main() {
    using namespace TeamRating;
    auto check=[](bool v){if(!v)std::abort();};
    check(WeightSum()==100);
    check(Scale(0)==0 && Scale(9900)==99);
    check(Scale(7939)==71 && Scale(8801)==93 && Scale(9019)==98 && Scale(9020)==99);
    unsigned last=0;
    for(unsigned i=0;i<=9900;++i){auto v=Scale(i);check(v>=last&&v<=99);last=v;}
    std::array<unsigned,Slots.size()> r{{90,88,97,89,82,86,88,87,90,75,89,98,95,74,85,78,98,82,86,87,76,87}};
    unsigned out=0;
    check(Score(r,out)&&out==93);
    r[0]=95;r[1]=91;r[9]=83;r[13]=84;r[15]=86;r[17]=85;
    check(Score(r,out)&&out==99);
    r[0]=999;check(!Score(r,out));
    std::puts("Team rating calibration tests passed");
}
