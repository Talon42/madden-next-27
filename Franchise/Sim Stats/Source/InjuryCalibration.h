// Pure, testable arithmetic shared with the guarded quick-sim injury trace.
#pragma once
namespace SimInjuryCalibration {
constexpr unsigned BasePercent[22]={0,10,0,45,45,30,0,10,0,30,57,57,50,40,40,40,70,55,55,0,0,0};

constexpr unsigned PromotionBasisPoints(unsigned pos,unsigned pinj) {
    if(pos>=22||pinj>99)return 0;
    int factor=140-static_cast<int>(pinj);
    if(factor<40)factor=40;
    if(factor>120)factor=120;
    const auto bp=BasePercent[pos]*100u*static_cast<unsigned>(factor)/80u;
    return bp>8000?8000:bp;
}
constexpr bool IsShortDraw(unsigned nativeClass,unsigned draw) {
    return (nativeClass==1&&draw<6650)||(nativeClass==2&&draw>=6650&&draw<8600);
}
constexpr bool ShouldPromote(unsigned nativeClass,unsigned draw,unsigned bp) {
    if(!IsShortDraw(nativeClass,draw)||bp>8000)return false;
    const auto rank=nativeClass==1?draw:draw-6650;
    const auto width=nativeClass==1?6650u:1950u;
    return rank*10000u<width*bp;
}
constexpr bool ExtendedRole(unsigned pos) {
    return pos==4||pos==10||pos==11||pos==12||pos==16||pos==17||pos==18;
}
constexpr unsigned DurationCode(unsigned code,unsigned pos,bool promoted) {
    if(!promoted||code<24||code>103)return code;
    // Existing 1-2 week remap; in targeted runtime roles only, use the
    // original roll's upper half to keep one more week (25/50/25%
    // one/two/three weeks if the original 24..103 codes are uniform).
    // No extra RNG, no extension of native unpromoted or downgraded cases.
    return 24+(code-24)%40+(ExtendedRole(pos)&&code>=64?20u:0u);
}
}
