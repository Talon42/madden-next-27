#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
namespace SimAllocation {
// Exact native slot rows and intervening rushing context descriptors.
inline constexpr unsigned DataRva=0x494524, BuilderRva=0x81cb, InfluenceRva=0x7f75;
inline constexpr std::array<unsigned char,96> Stock={
  0x00,0x03,0x00,0x1d,0xff,0xff,0x00,0x03,0x01,0x1b,0xff,0xff,
  0x00,0x04,0x00,0x08,0xff,0xff,0x00,0x01,0x00,0x08,0xff,0xff,
  0x01,0x03,0x02,0x0f,0xff,0xff,0x00,0x02,0x00,0x07,0xff,0xff,
  0x01,0x03,0x03,0x05,0xff,0xff,0x01,0x03,0x04,0x03,0xff,0xff,
  0x0b,0x00,0x00,0x00,0xd4,0x00,0x00,0x00,0x03,0x00,0x00,0x00,
  0xd2,0x00,0x00,0x00,0x02,0x00,0x00,0x00,0xd3,0x00,0x00,0x00,
  0x00,0x01,0x00,0x15,0xff,0xff,0x02,0x01,0x01,0x0d,0xff,0xff,
  0x00,0x02,0x00,0x08,0xff,0xff,0x00,0x00,0x00,0x05,0xff,0xff};
inline constexpr std::array<unsigned char,49> Builder={
  0x68,0x0c,0x45,0x89,0x00,0x6a,0x08,0x57,0x8d,0x4e,0x30,0x51,0x68,0x24,0x45,0x89,
  0x00,0x55,0xe8,0xfe,0xfc,0xff,0xff,0x68,0x54,0x45,0x89,0x00,0x6a,0x04,0x57,0x8d,
  0x96,0xa8,0x00,0x00,0x00,0x52,0x68,0x6c,0x45,0x89,0x00,0x55,0xe8,0xe4,0xfc,0xff,0xff};
inline constexpr std::array<unsigned char,43> InfluenceStock={
  0x8b,0xc8,0x2b,0x4c,0xfa,0x04,0x0f,0xaf,0x4c,0x24,0x3c,0xb8,0x67,0x66,0x66,0x66,
  0xf7,0xe9,0x0f,0xb6,0x4d,0x02,0xc1,0xfa,0x03,0x8b,0xc2,0xc1,0xe8,0x1f,0x03,0xc2,
  0x03,0xc1,0x8b,0x4c,0x24,0x18,0x89,0x03,0x8b,0x03,0x33};
inline constexpr unsigned InfluenceSpan=11;
inline constexpr unsigned KickRoleRva=0x62e4,KickRoleCall=23,KickFormationRva=0x494458;
inline constexpr std::array<unsigned char,28> KickRoleStock={
    0x8b,0x95,0x64,0x4a,0x00,0x00,0x6a,0x00,0xbe,0x04,0x00,0x00,0x00,0x55,
    0x33,0xff,0xbb,0x15,0x00,0x00,0x00,0x8b,0xce,0xe8,0xd0,0xda,0xff,0xff};
inline constexpr std::array<unsigned char,6> KickFormation={0x15,0x00,0x15,0x01,0x04,0x01};
inline constexpr unsigned SecondaryReturnPct=30;
inline constexpr unsigned PositionCacheRva=0x3d1c,RushPlayerRva=0x86aa,PassPositionRva=0x6016;
// Cached native package player: +0 PGID, +4 position, +8 trait hydration flag.
inline constexpr std::array<unsigned char,16> PositionCacheStock={
    0x89,0x46,0xf8,0xc6,0x06,0x00,0x0f,0xb6,0x0b,0x83,0xc4,0x04,0x89,0x4e,0xfc,0x47};
inline constexpr std::array<unsigned char,11> RushPlayerStock={0x8b,0x6c,0x24,0x44,0x89,0x44,0x24,0x2c,0x83,0xc1,0x63};
inline constexpr std::array<unsigned char,16> PassPositionStock={
    0x83,0x7b,0x04,0x04,0x0f,0xbf,0x7b,0x0e,0x75,0x04,0x8d,0x7c,0x3f,0x80,0x85,0xff};
constexpr int QbRushGain(int gain,unsigned pos){return pos==0&&gain>0?(gain*7+4)/8:gain;}
constexpr int ReceiverGain(int gain,unsigned pos,int field){
    if(gain<=0||field<=-30)return gain;
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    if(pos==4)return gain+(gain>=10?3:1);
#else
    if(pos==4)return gain+(gain>=10?2:1);
#endif
    if(pos==1&&gain>=3)return gain-1;
    return gain;
}
inline constexpr unsigned ReceiverRoleRva=0x4050,SelectorRva=0x4000;
inline constexpr std::array<unsigned char,85> SelectorStock={0x53,0x55,0x8b,0x6c,0x24,0x18,0x56,0x57,0x8b,0xf0,0xa1,0x10,0x6a,0x8e,0x00,0x68,0x00,0x01,0x00,0x00,0x50,0xe8,0x06,0x46,0x29,0x00,0x8b,0x16,0x83,0xc4,0x08,0x33,0xc9,0x3b,0xc2,0x7e,0x09,0x8b,0x54,0x8e,0x04,0x41,0x3b,0xc2,0x7f,0xf7,0x8b,0x54,0x24,0x1c,0x8b,0x44,0x24,0x14,0x8d,0x0c,0x49,0x0f,0xb6,0x7c,0x4d,0x02,0x0f,0xb6,0x5c,0x4d,0x01,0x8d,0x74,0x4d,0x00,0x0f,0xb6,0x0e,0x52,0x8b,0x54,0x24,0x1c,0x50,0xe8,0x7b,0xfd,0xff,0xff};
inline constexpr std::array<unsigned,6> PassSelectorReturns={0x4fb1,0x4ff3,0x500b,0x503f,0x507b,0x509c};
inline constexpr unsigned RusherDataRva=DataRva+72;
inline constexpr std::array<unsigned,2> RushSelectorReturns={0xa5dc,0xa639};
struct OffensiveSlot { unsigned formation,pos,depth; };
constexpr auto FullbackReplacementOrder(bool passing,bool preferTE) {
    constexpr OffensiveSlot rb2{2,1,1}, rb3{2,1,2}, rb1{0,1,0}, te2{3,4,1}, te1{0,4,0};
    if(!passing) return std::array<OffensiveSlot,5>{rb2,rb3,rb1,rb1,rb1};
    if(preferTE) return std::array<OffensiveSlot,5>{te2,rb2,te1,rb1,rb3};
    return std::array<OffensiveSlot,5>{rb2,te2,rb1,te1,rb3};
}
template<class Pointer,class TrySlot>
Pointer FullbackReplacement(bool passing,bool preferTE,TrySlot attempt) {
    const auto order=FullbackReplacementOrder(passing,preferTE);
    for(unsigned i=0;i<(passing?order.size():3);++i)
        if(auto p=attempt(order[i])) return p;
    return {};
}

// Isolated native HB1 role rotation; use only the existing native draw.
// The last floor((c0+1)/20) draws (5% of the actual HB1 bucket) can be reallocated.
constexpr bool RushSelectionReturn(unsigned rva){for(auto x:RushSelectorReturns)if(rva==x)return true;return false;}
constexpr bool ValidRushingCutoffs(const std::array<unsigned,4>& c){
    return c[0]<256&&c[0]<=c[1]&&c[1]<=c[2]&&c[2]<=c[3]&&c[3]==256;
}
constexpr unsigned HBRushAlternateDepth(unsigned draw,const std::array<unsigned,4>& c){
    if(!ValidRushingCutoffs(c)||draw>255||draw>c[0])return 0;
    const unsigned transfer=(c[0]+1)/20,first=c[0]+1-transfer;
    if(draw<first)return 0;
    return ((draw-first)%3==2)?1u:2u;
}
// `lookup` uses the same native sim package, club and offense side as the original selection.
template<class Pointer,class TrySlot,class Valid>
Pointer ResolveHBRushAlternate(unsigned prefer,TrySlot lookup,Valid valid){
    if(prefer!=1&&prefer!=2)return {};
    auto* primary=lookup(OffensiveSlot{0,1,0});
    if(!primary||!valid(primary,primary,true))return {};
    for(unsigned depth:{prefer,3u-prefer}){
        auto* alt=lookup(OffensiveSlot{2,1,depth});
        if(alt&&valid(alt,primary,false))return alt;
    }
    return {};
}
constexpr bool PassSelectionReturn(unsigned rva){for(auto x:PassSelectorReturns)if(rva==x)return true;return false;}
inline constexpr std::array<unsigned char,5> ReceiverRoleStock={0xe8,0x7b,0xfd,0xff,0xff};
// Formation 2 has a second HB and a third HB slot. Require the observed
// consecutive package entries before adding a secondary receiving look-up.
inline constexpr std::array<unsigned char,12> SecondaryHBFormation={20,0,0,1,1,1,1,2,3,2,3,3};
inline constexpr unsigned SecondaryTEFormationRva=0x494442;
inline constexpr std::array<unsigned char,12> SecondaryTEFormation={0,1,19,0,4,1,3,0,3,1,4,0};
inline constexpr unsigned TertiaryHBReceivePct=12, SecondaryHBReceivePct=23, SecondaryTEReceivePct=24;
constexpr unsigned AlternateReceiveDepth(unsigned pos,unsigned draw,bool available){
    if(!available)return 0;
    if(pos==1)return draw<TertiaryHBReceivePct?2:draw<TertiaryHBReceivePct+SecondaryHBReceivePct?1:0;
    if(pos==4)return draw<SecondaryTEReceivePct?1:0;
    return 0;
}
constexpr auto ReceiverRedirect(std::uint32_t site,std::uint32_t target){
    auto a=ReceiverRoleStock;const auto rel=target-(site+5);
    for(unsigned i=0;i<4;++i)a[1+i]=static_cast<unsigned char>(rel>>(8*i));
    return a;
}
constexpr auto KickRedirect(std::uint32_t site,std::uint32_t target){
    auto a=KickRoleStock;const auto rel=target-(site+5);
    for(unsigned i=0;i<4;++i)a[KickRoleCall+1+i]=static_cast<unsigned char>(rel>>(8*i));
    return a;
}
// At the native 0..255 draw, preserve the original cumulative table and RNG.
// A quality score uses raw hydrated 0..255 traits, not blocking-driven OVR.
inline constexpr unsigned AdaptiveDrawRva=0x401a,AdaptiveDrawSpan=7,HydrateRva=0x3e40,LookupRva=0x3dd0,RawTraitsRva=0x49aaa0;
inline constexpr std::array<unsigned char,7> AdaptiveDrawStock={0x8b,0x16,0x83,0xc4,0x08,0x33,0xc9};
inline constexpr std::array<unsigned char,16> HydrateStock={0x81,0xec,0xb0,0x01,0x00,0x00,0x8b,0x03,0x56,0xba,0x50,0x4c,0x47,0x41,0x89,0x44};
inline constexpr std::array<unsigned char,16> LookupStock={0x69,0xd2,0x1c,0x25,0x00,0x00,0x55,0x56,0x8b,0x74,0x24,0x0c,0x8b,0xe9,0x6b,0xc9};
inline constexpr char RawTraits[]="PSTRPAGIPSPDPACCPAWRPCTHPCARPTHPPTHAPKPRPKACPBTKPTAKPPBKPRBKPJMPPKRTPIMPPINJPSTAPTGHPMOR";
constexpr int Clamp(int x,int lo,int hi){return x<lo?lo:x>hi?hi:x;}
constexpr int RoundSigned(int n,int d){return n<0?-((-n+d/2)/d):(n+d/2)/d;}
constexpr int ReceivingQuality(int cth,int awr,int spd){return 6*cth+3*awr+spd;}
template<std::size_t N> constexpr int QualityCurve(int quality,const std::array<int,N>& ratings,const std::array<int,N>& values){
    const int x=99*quality;
    if(x<=ratings[0]*2550)return values[0];
    for(unsigned i=1;i<N;++i)if(x<=ratings[i]*2550)return values[i-1]+RoundSigned((x-ratings[i-1]*2550)*(values[i]-values[i-1]),(ratings[i]-ratings[i-1])*2550);
    return values[N-1];
}
constexpr int AdaptiveShift(int te,int wr1,int wr2){
    // Consider both WRs. A strong tandem limits even an elite TE's positive share.
    const int best=wr1>wr2?wr1:wr2,other=wr1>wr2?wr2:wr1;
    const int combined=RoundSigned(7*best+3*other,10);
    const int relative=RoundSigned(3*(99*(te-combined)+7*2550),2550);
    const int absolute=QualityCurve(te,std::array<int,5>{78,82,84,86,88},std::array<int,5>{0,8,15,24,30});
    const int tandem=Clamp(30-Clamp(RoundSigned(2*(99*other-80*2550),2550),0,26),4,30);
    return Clamp(relative,-8,absolute<tandem?absolute:tandem);
}
constexpr int AdaptiveTECap(int te,int wr1,int wr2){
    const int other=wr1<wr2?wr1:wr2;
    const int absolute=QualityCurve(te,std::array<int,6>{78,82,84,86,88,90},std::array<int,6>{52,65,73,84,90,92});
    return Clamp(absolute-Clamp(RoundSigned(2*(99*other-82*2550),2550),0,34),20,92);
}
constexpr unsigned RemapReceivingDraw(unsigned draw,const std::array<unsigned,8>& c,int te,int wr1,int wr2){
    if(draw>255||te<0||te>2550||wr1<0||wr1>2550||wr2<0||wr2>2550||c.back()!=256)return draw;
    for(unsigned i=1;i<c.size();++i)if(c[i]<c[i-1]||c[i]>256)return draw;
    // Native uses inclusive cutoffs. The first three positions are WR1, WR2, TE1.
    const int a=int(c[0])+1,b=int(c[1])-int(c[0]),t=int(c[2])-int(c[1]);
    if(a<=1||b<=1||t<=0||draw>c[2])return draw;
    int shift=AdaptiveShift(te,wr1,wr2);
    if(t+shift>AdaptiveTECap(te,wr1,wr2))shift=AdaptiveTECap(te,wr1,wr2)-t;
    shift=Clamp(shift,1-t,a+b-2);
    if(!shift)return draw;
    // Preserve every other receiver, WR1/WR2 relative opportunity and total probability.
    const int from1=Clamp(RoundSigned(shift*a,a+b),shift>0?shift-(b-1):shift,shift>0?a-1:0);
    const int aa=a-from1,bb=b-(shift-from1);
    if(aa<1||bb<1)return draw;
    const unsigned dest=draw<unsigned(aa)?0u:draw<unsigned(aa+bb)?1u:2u;
    const unsigned old=draw<=c[0]?0u:draw<=c[1]?1u:2u;
    if(dest==old)return draw;
    return dest==0?0u:dest==1?c[0]+1:c[1]+1;
}
constexpr auto AdaptiveJump(std::uint32_t site,std::uint32_t target){
    auto a=AdaptiveDrawStock;const auto rel=target-(site+5);a[0]=0xe9;
    for(unsigned i=0;i<4;++i)a[i+1]=static_cast<unsigned char>(rel>>(8*i));
    a[5]=0x90;a[6]=0x90;return a;
}
// Defensive pressure credit: native DT selection gives a small chance to a
// real safety instead. No changes to coverage/tackle/INT selectors or LB weights.
inline constexpr unsigned SafetyPressureRva=0x9428,SafetyPressureSpan=9;
inline constexpr std::array<unsigned char,14> SafetyPressureStock={0xe8,0x98,0xb7,0xff,0xff,0x83,0xc4,0x04,0x8b,0xce,0x89,0x44,0x24,0x18};
constexpr unsigned SafetyPressureRole(unsigned draw){return draw<6?17:draw<12?18:12;}
constexpr auto SafetyPressureJump(std::uint32_t site,std::uint32_t target){
    std::array<unsigned char,SafetyPressureSpan> a{};const auto rel=target-(site+5);a[0]=0xe9;
    for(unsigned i=0;i<4;++i)a[i+1]=static_cast<unsigned char>(rel>>(8*i));
    for(unsigned i=5;i<a.size();++i)a[i]=0x90;return a;
}
constexpr bool SecondaryReturn(unsigned draw,bool available){return draw<SecondaryReturnPct&&available;}

#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
inline constexpr std::array<unsigned char,8> ReceiverWeights={33,23,16,20,10,1,3,1};
#else
inline constexpr std::array<unsigned char,8> ReceiverWeights={36,26,11,19,10,1,3,1};
#endif
// One extra QB base tick offsets the mature population's weaker rushing
// mobility without raising the QB gain formula or reshuffling the RB split.
inline constexpr unsigned PriorQbRushWeight=10,MatureQbRushWeight=11;
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
inline constexpr std::array<unsigned char,4> RusherWeights={21,13,1,MatureQbRushWeight};
#else
inline constexpr std::array<unsigned char,4> RusherWeights={21,13,1,PriorQbRushWeight};
#endif
constexpr int RushContextWeight(int raw,int anchor,int base){
    const int weight=base+(raw-anchor)*4/20;
    return weight>0?weight:0;
}
constexpr auto Candidate(){
    auto r=Stock;
    for(unsigned i=0;i<ReceiverWeights.size();++i)r[i*6+3]=ReceiverWeights[i];
    for(unsigned i=0;i<RusherWeights.size();++i)r[72+i*6+3]=RusherWeights[i];
    return r;
}
// Stock pressure descriptors and four personnel tables, VA 0x894584..0x89462D.
inline constexpr std::array<unsigned char,170> PressureTail={
    0x00,0x00,0x00,0x00,0xc8,0x00,0x00,0x00,0x03,0x00,0x00,0x00,0xda,0x00,0x00,0x00,
    0x02,0x00,0x00,0x00,0xda,0x00,0x00,0x00,0x00,0x0a,0x00,0x11,0xff,0xff,0x00,0x0b,
    0x00,0x11,0xff,0xff,0x00,0x0c,0x00,0x0b,0xff,0xff,0x00,0x0c,0x01,0x0a,0xff,0xff,
    0x00,0x0d,0x00,0x11,0xff,0xff,0x00,0x0f,0x00,0x11,0xff,0xff,0x00,0x0a,0x00,0x12,
    0xff,0xff,0x00,0x0b,0x00,0x12,0xff,0xff,0x00,0x0c,0x00,0x0e,0xff,0xff,0x00,0x0d,
    0x00,0x0c,0xff,0xff,0x00,0x0f,0x00,0x0c,0xff,0xff,0x01,0x0e,0x00,0x05,0xff,0xff,
    0x01,0x0e,0x01,0x05,0xff,0xff,0x00,0x00,0x00,0x00,0x00,0x00,0xd8,0x00,0x00,0x00,
    0x0c,0x00,0x00,0x00,0xba,0x00,0x00,0x00,0x02,0x00,0x00,0x00,0xdc,0x00,0x00,0x00,
    0x00,0x0a,0x00,0x0b,0xff,0xff,0x00,0x0b,0x00,0x0b,0xff,0xff,0x00,0x0c,0x00,0x09,
    0xff,0xff,0x00,0x0c,0x01,0x09,0xff,0xff,0x00,0x0a,0x00,0x0b,0xff,0xff,0x00,0x0b,
    0x00,0x0b,0xff,0xff,0x00,0x0c,0x00,0x09,0xff,0xff
};
constexpr auto ProfileStock(){
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    std::array<unsigned char,Stock.size()+PressureTail.size()> r{};
    for(unsigned i=0;i<Stock.size();++i)r[i]=Stock[i];
    for(unsigned i=0;i<PressureTail.size();++i)r[Stock.size()+i]=PressureTail[i];
    return r;
#else
    return Stock;
#endif
}
constexpr auto ProfileCandidate(){
    auto r=ProfileStock();
    const auto initial=Candidate();
    for(unsigned i=0;i<initial.size();++i)r[i]=initial[i];
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    // Four verified pressure/DL pools. Change weights only: DT -8,
    // DE +4, outside LB stock. MLB and coverage/tackle tables untouched.
    constexpr std::array<unsigned,4> start={0x49459c,0x4945c0,0x494604,0x49461c};
    constexpr std::array<unsigned,4> count={6,7,4,3};
    for(unsigned p=0;p<start.size();++p)for(unsigned j=0;j<count[p];++j){
        const unsigned off=start[p]-DataRva+6*j;
        const auto pos=r[off+1];
        if(pos==12)r[off+3]=static_cast<unsigned char>(r[off+3]-8);
        else if(pos==10||pos==11)r[off+3]=static_cast<unsigned char>(r[off+3]+4);
    }
#endif
    return r;
}
constexpr auto Redirect(std::uint32_t site,std::uint32_t target){
    auto a=InfluenceStock;
    const auto rel=target-(site+5);
    a[0]=0xe9;for(unsigned i=0;i<4;++i)a[1+i]=static_cast<unsigned char>(rel>>(8*i));
    for(unsigned i=5;i<InfluenceSpan;++i)a[i]=0x90;
    return a;
}
// These offsets refer to the position byte (second byte) of the native row.
enum class Pool { Other, Receiver, Pressure, Defense };
constexpr Pool Classify(unsigned rva,unsigned pos,unsigned context){
    if(rva>=0x494525&&rva<0x494554&&pos==3&&context<2)return Pool::Receiver;
    if(rva>=0x49459d&&rva<0x49462e)return Pool::Pressure;
    if(rva>=0x494649&&rva<0x494744)return Pool::Defense;
    return Pool::Other;
}
constexpr int FloorDiv(int a,int n){return a>=0?a/n:-((-a+n-1)/n);}
constexpr int Scale(int v,Pool p){
    return p==Pool::Pressure?FloorDiv(v*7,4):
        (p==Pool::Receiver||p==Pool::Defense)?FloorDiv(v*3,2):v;
}
constexpr int Weight(int trait,int anchor,int n,int base,Pool p){
    const int w=base+Scale((trait-anchor)*n,p)/20;
    return w>0?w:0;
}
}
