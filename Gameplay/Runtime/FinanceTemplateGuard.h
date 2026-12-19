#pragma once
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <wincrypt.h>
#include <array>
#include <cstdint>
#include <cstring>
#include <vector>
namespace FinanceTemplateGuard {
struct Span {const unsigned char* data=nullptr; size_t size=0;};
constexpr std::array<const char*,10> names{{"DROS","FAPL","OTIS","OWMI","PLAY","PLRS","PSTA","RFPL","RFST","SIOF"}};
inline uint32_t Word(const unsigned char* p) {
    uint32_t x;std::memcpy(&x,p,4);return x;
}
inline unsigned Short(const unsigned char* p) {return p[0]|static_cast<unsigned>(p[1])<<8;}
inline bool Inside(size_t size,size_t start,size_t n) {return start<=size&&n<=size-start;}
inline bool Collect(const unsigned char* b,size_t size,std::array<Span,names.size()>& spans) {
    spans={};
    if(!b||!Inside(size,0,16)||std::memcmp(b,"TERF",4))return false;
    const size_t hdr=Word(b+4);
    const unsigned count=Short(b+14);
    if(count<4||count>1024||!Inside(size,hdr,8+8*count)||std::memcmp(b+hdr,"DIR1",4))return false;
    const size_t relative=Word(b+hdr+4);
    if(relative>size-hdr)return false;
    const size_t data=hdr+relative;
    if(data<hdr+8+8*count||!Inside(size,data,8)||std::memcmp(b+data,"DATA",4)||Word(b+data+4)!=size-data)return false;
    size_t last=data+8,offset=0,length=0;
    for(unsigned i=0;i<count;++i) {
        const auto* slot=b+hdr+8+8*i;
        const size_t rel=Word(slot),len=Word(slot+4);
        if(rel>size-data)return false;
        const size_t start=data+rel;
        if(start<last||start%64||!Inside(size,start,len))return false;
        if(i==3){offset=start;length=len;}
        last=start+len;
    }
    if(length<28)return false;
    const unsigned char* db=b+offset;
    if(std::memcmp(db,"DB\0\x08",4)||Word(db+8)!=length)return false;
    const unsigned tables=Word(db+16);
    if(!tables||tables>4096||!Inside(length,24,8*tables+4))return false;
    const size_t dirEnd=24+8*tables;
    size_t prev=dirEnd;
    for(unsigned i=0;i<tables;++i) {
        const auto* entry=db+24+8*i;
        const size_t rel=Word(entry+4),next=i+1<tables?Word(entry+12):length-4-dirEnd;
        if(rel>length-dirEnd||next>length-dirEnd||next<rel)return false;
        const size_t start=dirEnd+rel,end=dirEnd+next;
        if(start<prev||end-start<40||!Inside(length,end,4))return false;
        for(size_t k=0;k<names.size();++k)if(!std::memcmp(entry,names[k],4)) {
            if(spans[k].data)return false;
            // Start points to previous table's checksum. Exclude it;
            // include this table's own checksum.
            spans[k]={db+start+4,end-start};
        }
        prev=end;
    }
    for(auto s:spans)if(!s.data||!s.size)return false;
    return true;
}
inline bool Matches(const unsigned char* data,size_t length) {
    std::array<Span,names.size()> spans{};
    if(!Collect(data,length,spans))return false;
    // Reference: previously approved full template 3ce6...a48d.
    // Hash exact ten widened table bodies in the names order, not unrelated archives.
    constexpr unsigned char expected[]={0xf0,0x2c,0x3d,0x2d,0x53,0x30,0xef,0x14,0xe2,0xe6,0xb0,0xdf,0xc3,0xe3,0xb7,0x8e,0xd9,0x04,0xe2,0x14,0x4b,0xc3,0x2e,0x14,0xc7,0x4d,0x25,0x4e,0x26,0x83,0x49,0xe2};
    HCRYPTPROV provider=0;
    HCRYPTHASH hash=0;
    bool okay=CryptAcquireContextW(&provider,nullptr,nullptr,PROV_RSA_AES,CRYPT_VERIFYCONTEXT)&&CryptCreateHash(provider,CALG_SHA_256,0,0,&hash);
    if(okay)for(auto s:spans)if(!CryptHashData(hash,s.data,static_cast<DWORD>(s.size),0)){okay=false;break;}
    unsigned char result[32]{};
    DWORD n=sizeof result;
    okay=okay&&CryptGetHashParam(hash,HP_HASHVAL,result,&n,0)&&n==sizeof result&&!std::memcmp(expected,result,sizeof expected);
    if(hash)CryptDestroyHash(hash);
    if(provider)CryptReleaseContext(provider,0);
    return okay;
}
inline bool MatchesFile(const wchar_t* name) {
    const HANDLE file=CreateFileW(name,GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_FLAG_SEQUENTIAL_SCAN,nullptr);
    if(file==INVALID_HANDLE_VALUE)return false;
    LARGE_INTEGER size{};
    bool okay=false;
    if(GetFileSizeEx(file,&size)&&size.QuadPart>=16&&size.QuadPart<=64*1024*1024) {
        try {
            std::vector<unsigned char> bytes(static_cast<size_t>(size.QuadPart));
            DWORD got=0;
            okay=ReadFile(file,bytes.data(),static_cast<DWORD>(bytes.size()),&got,nullptr)&&got==bytes.size()&&Matches(bytes.data(),bytes.size());
        }catch(const std::bad_alloc&) {}
    }
    CloseHandle(file);
    return okay;
}
}
