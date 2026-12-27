#pragma once
#include <cstdint>
#include <cstring>

// The original random call is preserved; only these three phrase indices change.
namespace StableFeelings {
constexpr unsigned ReturnRva[3]={0x1569d1,0x156a7b,0x156bce};
inline unsigned RatingBin(unsigned ovr) {
    return ovr<60?5:ovr<70?4:ovr<76?3:ovr<82?2:ovr<90?1:0;
}
inline unsigned MoraleBin(unsigned m) {
    return m<25?4:m<50?3:m<70?2:m<85?1:0;
}
inline uint32_t Mix(uint32_t x) {
    x^=x>>16; x*=0x7feb352du; x^=x>>15; x*=0x846ca68bu; return x^(x>>16);
}
inline unsigned Pick(unsigned raw, unsigned stream, unsigned count, unsigned id,
                     unsigned branch, unsigned team, unsigned ovr, unsigned morale) {
    if(stream || id>=0x7fffu || branch>2 || team>1023 || ovr>100 || morale>100 ||
       (branch<2 ? count!=5 : (count<1 || count>9)) || raw>=count)
        return raw;
    const unsigned r=team==1009?7:RatingBin(ovr), m=team==1009?6:MoraleBin(morale);
    return Mix(id ^ Mix(team+0x1c51u) ^ Mix((branch<<16)|(r<<8)|m))%count;
}
inline unsigned Read32(const unsigned char* p) {
    unsigned v; std::memcpy(&v,p,4); return v;
}
inline unsigned PickFrame(unsigned raw, unsigned id, const unsigned char* frame, uint32_t image) {
    const unsigned pc=Read32(frame);
    unsigned branch=3;
    for(unsigned j=0;j<3;j++) if(pc==image+ReturnRva[j]) branch=j;
    if(branch==3) return raw;
    const unsigned delta=branch==2?0x18:0;
    return Pick(raw,Read32(frame+4),Read32(frame+8),id,branch,
        Read32(frame+0x20+delta),Read32(frame+0x28+delta),Read32(frame+0x24+delta));
}
}
