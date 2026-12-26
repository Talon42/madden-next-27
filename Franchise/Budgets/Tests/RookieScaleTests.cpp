#include "../Source/RookieScale.h"
#include <cassert>
#include <initializer_list>
int main(){
    const auto base=RookieScale::Price(1,301200000u,10000);
    assert(base.total==5727 && base.bonus==3468);
    for(auto cap : {301200000u,319271968u,680983360u,1630000000u,2147483647u}){
        auto prev=RookieScale::Price(1,cap,10000);
        assert(prev.total && prev.bonus%4==0);
        for(unsigned i=2;i<=224;++i){
            const auto now=RookieScale::Price(i,cap,10000);
            assert(now.total && now.total<=prev.total && now.bonus<=prev.bonus && now.bonus<now.total);
            prev=now;
        }
    }
    const auto first=RookieScale::Price(1,319271968u,10000);
    assert(first.total==6071 && first.bonus==3676);
    assert(!RookieScale::Price(0,319271968u,10000).total);
    assert(!RookieScale::Price(225,319271968u,10000).total);
}
