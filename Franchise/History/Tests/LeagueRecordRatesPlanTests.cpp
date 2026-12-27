#include "../Source/LeagueRecordRatesPlan.h"
#include <vector>
#include <cassert>
#include <cstdio>
int main(){using namespace LeagueRecordRates;
    static_assert(Count==8);
    std::vector<unsigned char> image(0x4d9000,0xa5);
    Copy(image.data(),false); auto original=image;
    assert(Matches(image.data())&&!Matches(image.data(),true));
    unsigned cases=0;for(const auto&e:Edits)for(unsigned n=0;n<e.length;++n){image[e.rva+n]^=0x80;assert(!Matches(image.data()));image[e.rva+n]^=0x80;++cases;}
    Copy(image.data(),true);assert(Matches(image.data(),true)&&!Matches(image.data()));
    unsigned changed=0;for(size_t i=0;i<image.size();++i)if(image[i]!=original[i])++changed;
    assert(changed==25);Copy(image.data(),false);assert(image==original);
    std::printf("PASS exact signature plan %u negative cases, %u changed bytes, byte-exact rollback\n",cases,changed);
}
