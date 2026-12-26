#pragma once
#include <cstdint>
#include <array>
namespace CoachPersonality {
constexpr std::uint32_t RetiredRva=0x310d48, CreatedRva=0x321542, SqlRva=0x2b5eb0;
constexpr std::array<unsigned char,5> RetiredStock={0xe8,0x63,0x51,0xfa,0xff};
constexpr std::array<unsigned char,5> CreatedStock={0xe8,0x69,0x49,0xf9,0xff};
// Separate deterministic pseudo-random stream. No draws from the game RNG.
constexpr std::uint32_t Mix(std::uint32_t x) {
    x^=x>>16; x*=0x7feb352du; x^=x>>15; x*=0x846ca68bu; return x^(x>>16);
}
constexpr int PassShare(std::uint32_t id,const char* name) {
    std::uint32_t h=0x4e455854u^id;
    if(name)for(unsigned i=0;i<17&&name[i];++i)h=(h^static_cast<unsigned char>(name[i]))*16777619u;
    const auto a=Mix(h^0x89b4e721u)%18, b=Mix(h^0x5cd93a7fu)%18;
    return 48+static_cast<int>((a+b+1)/2);
}
constexpr int Aggression(std::uint32_t id,const char* name) {
    std::uint32_t h=0x434f5441u^id;
    if(name)for(unsigned i=0;i<17&&name[i];++i)h=(h^static_cast<unsigned char>(name[i]))*16777619u;
    const auto a=Mix(h^0xa172ed51u)%46,b=Mix(h^0x619ca347u)%46;
    return 45+static_cast<int>((a+b+1)/2);
}
// Independent bounded RB1 slider distribution: no change to the native carry weights.
constexpr int CarryShare(std::uint32_t id,const char* name) {
    std::uint32_t h=0x43524254u^id;
    if(name)for(unsigned i=0;i<17&&name[i];++i)h=(h^static_cast<unsigned char>(name[i]))*16777619u;
    const auto a=Mix(h^0x71a2d3f5u)%46,b=Mix(h^0xc49e806bu)%46;
    return 55+static_cast<int>((a+b+1)/2);
}
// Native fictional INSERT omits CRBT. Append one byte-valued argument without
// replacing any native field. The original 24-dword caller stack is unchanged.
#define COACH_CREATED_QUERY_COLUMNS "insert into 'HCOC' set 'DICC' = \x85 and 'ANLC' = \x88 and 'YTOC' = \x85 and 'SPOC' = \x85 and 'DIGT' = \x85 and 'FTLC' = \x85 and 'RTLC' = \x85 and 'DIPC' = \x85 and 'DIDC' = \x85 and 'YTDC' = \x82 and 'PRFC' = \x82 and 'AFFC' = \x82 and 'ADFC' = \x82 and 'PDFC' = \x82 and 'RFFC' = \x82 and 'RRFC' = \x82 and 'XEFC' = \x82 and 'ATOC' = \x82 and 'RTOC' = \x82 and 'ATDC' = \x82 and 'RTDC' = \x82 and 'DSHC' = \x85"
constexpr char CreatedQueryStock[]=COACH_CREATED_QUERY_COLUMNS "\n";
constexpr char CreatedQueryCarry[]=COACH_CREATED_QUERY_COLUMNS " and 'TBRC' = \x82\n";
#undef COACH_CREATED_QUERY_COLUMNS
constexpr unsigned ArgumentCount(const char* query) {
    unsigned count=0;
    for(unsigned i=0;query[i];++i) {
        const auto c=static_cast<unsigned char>(query[i]);
        if(c==0x82 || c==0x85 || c==0x88)++count;
    }
    return count;
}
static_assert(ArgumentCount(CreatedQueryStock)==22);
static_assert(ArgumentCount(CreatedQueryCarry)==23);
constexpr std::array<unsigned char,5> Redirect(std::uint32_t site,std::uint32_t target) {
    const std::uint32_t rel=target-(site+5);
    return {0xe8,static_cast<unsigned char>(rel),static_cast<unsigned char>(rel>>8),
        static_cast<unsigned char>(rel>>16),static_cast<unsigned char>(rel>>24)};
}
}
