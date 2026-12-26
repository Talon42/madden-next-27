#include "../Source/PortraitBound.h"
#include <cassert>
#include <cstdio>
using namespace PortraitBound;
int main(){
    unsigned char header[16]={'T','E','R','F',16,0,0,0,0,0,0,0,0,0,0x5f,0x0a};
    assert(Header(header,16));
    for(unsigned i=0;i<16;++i){auto old=header[i];header[i]^=1;
       if(i<8||i>=14)assert(!Header(header,16));
       header[i]=old;}
    assert(!Header(header,15));
    unsigned char patch[sizeof StockCode]{};assert(Patch(StockCode,sizeof StockCode,patch));
    assert(U32(patch+FirstImmediate)==Max&&U32(patch+SecondImmediate)==Max);
    for(unsigned i=0;i<sizeof StockCode;++i)if(i<FirstImmediate||(i>=FirstImmediate+4&&i<SecondImmediate)||i>=SecondImmediate+4)assert(patch[i]==StockCode[i]);
    unsigned char bad[sizeof StockCode];std::memcpy(bad,StockCode,sizeof bad);
    for(unsigned i=0;i<sizeof bad;++i){bad[i]^=1;assert(!Patch(bad,sizeof bad,patch));bad[i]^=1;}
    for(unsigned logical=0;logical<8192;++logical){
        const unsigned raw=NativeRaw(logical,Max);
        assert(raw==(logical+1>2654?2654:logical+1));
        if(logical<1910)assert(raw==NativeRaw(logical,StockMax));
    }
    assert(NativeRaw(0,Max)==1&&NativeRaw(2653,Max)==2654&&NativeRaw(2654,Max)==2654);
    std::puts("PASS exact archive header and native-equivalent bound arithmetic, all native signature corruptions, 8192 PSXP values, generic sentinel and max raw preserved.");
}
