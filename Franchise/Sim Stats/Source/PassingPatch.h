#pragma once
#include <array>
#include <algorithm>
#include <cstdint>

namespace SimPassing {
inline constexpr unsigned CompletionRva=0x9a5c;
inline constexpr unsigned CompletionGateRva=0x9b04;
inline constexpr unsigned InterceptionRva=0x9dd0;
inline constexpr unsigned DeflectionGateRva=0x9f1d;
inline constexpr unsigned CompletionOffset=0x18, InterceptionOffset=0x1e, DeflectionOffset=0x18;
inline constexpr unsigned char CompletionBase=43, CompletionTrial=52;
inline constexpr unsigned char InterceptionBase=10, InterceptionPrior=2, InterceptionLong=0;
inline constexpr unsigned char InterceptionMature=2, DeflectionBase=100, DeflectionMature=96;
inline constexpr int MatureRedZonePenalty=4, OriginalRedZonePenalty=8;
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
inline constexpr unsigned char InterceptionTrial=InterceptionMature, DeflectionTrial=DeflectionMature;
inline constexpr int RedZonePenalty=MatureRedZonePenalty;
#elif defined(MADDEN_SIM_LONG_PASS_TRIAL)
inline constexpr unsigned char InterceptionTrial=InterceptionLong, DeflectionTrial=DeflectionBase;
inline constexpr int RedZonePenalty=OriginalRedZonePenalty;
#else
inline constexpr unsigned char InterceptionTrial=InterceptionPrior, DeflectionTrial=DeflectionBase;
inline constexpr int RedZonePenalty=OriginalRedZonePenalty;
#endif
inline constexpr std::array<unsigned char,39> CompletionStock={
    0xb8,0x4f,0xec,0xc4,0x4e,0xf7,0xe9,0x8b,0x4c,0x24,0x34,0xc1,0xfa,0x04,
    0x8b,0xc2,0xc1,0xe8,0x1f,0x03,0xc2,0x8d,0x7c,0x01,0x2b,0x8b,0x86,0x90,
    0x4a,0x00,0x00,0x85,0xc0,0x0f,0x84,0x81,0x00,0x00,0x00
};
inline constexpr std::array<unsigned char,25> CompletionGate={
    0x8b,0x15,0x10,0x6a,0x8e,0x00,0x6a,0x64,0x52,0xe8,0x0e,0xeb,0x28,0x00,
    0x83,0xc4,0x08,0x3b,0xc7,0x0f,0x8d,0xbd,0x00,0x00,0x00
};
inline constexpr std::array<unsigned char,47> InterceptionStock={
    0xb8,0x67,0x66,0x66,0x66,0xf7,0xe9,0x8b,0x0d,0x10,0x6a,0x8e,0x00,
    0xc1,0xfa,0x05,0x8b,0xc2,0xc1,0xe8,0x1f,0x68,0x00,0x01,0x00,0x00,
    0x51,0x8d,0x7c,0x02,0x0a,0xe8,0x2c,0xe8,0x28,0x00,0x83,0xc4,0x08,
    0x3b,0xc7,0x0f,0x8d,0x1e,0x01,0x00,0x00
};
inline constexpr std::array<unsigned char,33> DeflectionGate={
    0x8b,0x0d,0x10,0x6a,0x8e,0x00,0x68,0x00,0x01,0x00,0x00,0x51,0xe8,
    0xf2,0xe6,0x28,0x00,0x83,0xc4,0x08,0x6a,0x00,0x83,0xc7,0x64,0x6a,
    0x00,0x3b,0xc7,0x6a,0x00,0x8b,0xc6
};
inline constexpr auto CompletionCandidate() {auto a=CompletionStock;a[CompletionOffset]=CompletionTrial;return a;}
inline constexpr auto InterceptionCandidate() {auto a=InterceptionStock;a[InterceptionOffset]=InterceptionTrial;return a;}
inline constexpr auto DeflectionCandidate() {auto a=DeflectionGate;a[DeflectionOffset]=DeflectionTrial;return a;}
static_assert(CompletionStock[CompletionOffset]==CompletionBase &&
              InterceptionStock[InterceptionOffset]==InterceptionBase &&
              DeflectionGate[DeflectionOffset]==DeflectionBase);
inline constexpr unsigned LateGateRva=0x9b15, EarlyGainRva=0x6142;
inline constexpr unsigned LateGateOffset=17, LateGateSpan=8, EarlyGainOffset=14,EarlyGainSpan=6;
inline constexpr int LateCompletionPenalty=10, EarlyGainBoost=2;
inline constexpr std::array<unsigned char,35> EarlyGainStock={
  0x8b,0x74,0x24,0x10,0x8b,0x7c,0x24,0x18,0x8b,0x6c,0x24,0x28,0x6a,0x00,0x03,0xf7,
  0x53,0x56,0x8b,0xc5,0x89,0x74,0x24,0x1c,0xe8,0x51,0xef,0xff,0xff,0x83,0xc4,0x0c,
  0x83,0xf8,0x01
};
template<std::size_t N> constexpr auto RedirectSpan(std::array<unsigned char,N> a,unsigned offset,unsigned span,std::uint32_t site,std::uint32_t target){
    const auto rel=target-(site+5);a[offset]=0xe9;
    for(unsigned i=0;i<4;++i)a[offset+1+i]=static_cast<unsigned char>(rel>>(8*i));
    for(unsigned i=5;i<span;++i)a[offset+i]=0x90;return a;
}
inline constexpr int ContextCompletion(int threshold,int down){return threshold-(down>=2&&down<=3?LateCompletionPenalty:0);}
inline constexpr int ContextGain(int yards,int down,int field){return yards+(yards>0&&down>=0&&down<=1&&field>=-30?EarlyGainBoost:0);}
inline constexpr int FieldCompletionWithPenalty(int threshold,int down,int field,int penalty){
    int t=ContextCompletion(threshold,down);
    return t+(field<=-30?-penalty:(down>=0&&down<=1?4:0));
}
inline constexpr int FieldCompletion(int threshold,int down,int field){
    return FieldCompletionWithPenalty(threshold,down,field,RedZonePenalty);
}
inline constexpr int FieldGain(int yards,int down,int field){
    return yards+(yards>0&&down>=0&&down<=1&&field>-30?(yards<15?2:(yards<30?1:0)):0);
}
inline constexpr int LongGain(int yards,int down,int field){
    const int g=FieldGain(yards,down,field);
    return (field>-30&&g>15)?g-(g-13)/5:g;
}
inline constexpr int LateFieldCompletion(int threshold,int down,int field){
    return FieldCompletion(threshold,down,field)-(down==2?3:down==3?12:0);
}
inline constexpr int MidLongGain(int yards,int down,int field){
    const int g=FieldGain(yards,down,field);
    return (field>-30&&g>15)?g-(g-9)/12:g;
}



inline constexpr double Gate(int threshold,int range) {
    return static_cast<double>(std::clamp(threshold,0,range))/range;
}
inline constexpr double InterceptionProbability(int completionThreshold,int interceptionThreshold) {
    return (1-Gate(completionThreshold,100))*Gate(interceptionThreshold,256);
}
// Native second 0..255 draw follows a failed completion AND interception;
// the signed threshold is the original interception threshold plus its own constant.
inline constexpr double DeflectionProbability(int completionThreshold,int interceptionThreshold,int deflectionConstant) {
    return (1-Gate(completionThreshold,100))*(1-Gate(interceptionThreshold,256))*
           Gate(interceptionThreshold+deflectionConstant,256);
}
}
