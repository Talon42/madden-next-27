#pragma once
// MaddenMods.NEXT stores data only. No executable content, paths, or settings.
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace NextBundle {
constexpr std::size_t MaxBytes=4u*1024u*1024u;
struct Span { const unsigned char* data=nullptr; std::size_t size=0; };
inline std::uint32_t Word(const unsigned char* p){
    return std::uint32_t(p[0]) | (std::uint32_t(p[1])<<8) |
           (std::uint32_t(p[2])<<16) | (std::uint32_t(p[3])<<24);
}
inline std::uint32_t Crc(const unsigned char* p,std::size_t n){
    std::uint32_t c=0xffffffffu;
    for(std::size_t i=0;i<n;++i){
        c^=p[i];
        for(unsigned b=0;b<8;++b)c=(c>>1)^(0xedb88320u&(0u-(c&1u)));
    }
    return c^0xffffffffu;
}
// File: 16-byte header (MNXT, version, section count, body CRC32), then
// sections in strictly ascending tag order, each a 4-byte tag, length, data.
inline bool Find(const unsigned char* p,std::size_t n,const char (&tag)[5],Span& out){
    out={};
    if(!p||n<16||n>MaxBytes||std::memcmp(p,"MNXT",4)||Word(p+4)!=1)return false;
    const auto count=Word(p+8);
    if(!count||count>64||Word(p+12)!=Crc(p+16,n-16))return false;
    std::size_t at=16;
    const unsigned char* prior=nullptr;
    Span match;
    for(std::uint32_t i=0;i<count;++i){
        if(n-at<8)return false;
        const auto* key=p+at;
        for(unsigned j=0;j<4;++j)
            if(!((key[j]>='A'&&key[j]<='Z')||(key[j]>='0'&&key[j]<='9')))return false;
        if(prior&&std::memcmp(prior,key,4)>=0)return false;
        prior=key;
        const auto size=Word(key+4);
        at+=8;
        if(size==0||size>n-at)return false;
        if(!std::memcmp(key,tag,4))match={p+at,size};
        at+=size;
    }
    if(at!=n)return false;
    out=match;
    return true;
}
inline bool OwnerData(Span s){
    if(!s.data||s.size<8||Word(s.data)!=0x324c534f)return false;
    const auto count=Word(s.data+4);
    constexpr std::size_t row=16404;
    if(count==0||count>32||s.size!=8+row*count)return false;
    for(std::uint32_t i=0;i<count;++i){
        const auto* p=s.data+8+row*i;
        if(!p[0]||!std::memchr(p,0,16)||Word(p+16)<1||Word(p+16)>4)return false;
    }
    return true;
}
}
