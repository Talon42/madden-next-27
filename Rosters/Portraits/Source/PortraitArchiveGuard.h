#pragma once
#include "PortraitBound.h"
#include <windows.h>
#include <wincrypt.h>
#include <array>
namespace PortraitBound {
constexpr bool Editable(unsigned raw){return raw<Count&&(EditableBitmap[raw>>3]&(1u<<(raw&7)))!=0;}
struct Span{unsigned begin,end;};
using Spans=std::array<Span,SpanCount>;
inline bool Layout(const unsigned char* prefix,std::size_t n,Spans& spans){
    if(!Header(prefix,n)||n!=PrefixBytes||
       std::memcmp(prefix+16,"DIR1",4)||U32(prefix+20)!=21248||
       std::memcmp(prefix+21264,"COMP",4)||U32(prefix+21268)!=21248||
       std::memcmp(prefix+DataOffset,"DATA",4)||U32(prefix+DataOffset+4)!=DataBytes||
       DataOffset+DataBytes!=ArchiveBytes||Editable(0)||Editable(1)||Editable(1916))return false;
    unsigned prior=8,used=0,editable=0;
    for(unsigned i=0;i<Count;++i){
        const unsigned offset=U32(prefix+24+8*i),stored=U32(prefix+28+8*i);
        const unsigned codec=U32(prefix+21272+8*i),unpacked=U32(prefix+21276+8*i);
        if(offset<prior||!stored||offset>DataBytes||stored>DataBytes-offset)return false;
        prior=offset+stored;
        if(!Editable(i))continue;
        // Fixed 256x256 indexed MMAP pixel and 256-color palette geometry
        // for exactly the authenticated modern slots; metadata untouched.
        if(codec!=0||stored!=66684||unpacked!=stored||used+2>SpanCount||66656>stored)return false;
        const unsigned base=DataOffset+offset;
        spans[used++]={base+64,base+65600};
        spans[used++]={base+65632,base+66656};
        ++editable;
    }
    return prior==DataBytes&&used==SpanCount&&editable==EditableCount;
}
inline unsigned MaskChunk(unsigned char* data,unsigned n,unsigned base,const Spans& spans,unsigned& index){
    const unsigned end=base+n;unsigned masked=0;
    while(index<SpanCount&&spans[index].end<=base)++index;
    while(index<SpanCount&&spans[index].begin<end){
        const auto& s=spans[index];const unsigned lo=s.begin>base?s.begin:base,hi=s.end<end?s.end:end;
        if(hi>lo){std::memset(data+lo-base,0,hi-lo);masked+=hi-lo;}
        if(s.end<=end)++index;else break;
    }
    return masked;
}
inline bool DigestMatch(HCRYPTPROV provider,const unsigned char* data,DWORD n,const unsigned char* expected){
    HCRYPTHASH hash=0;unsigned char result[32]{};DWORD length=sizeof result;
    bool ok=CryptCreateHash(provider,CALG_SHA_256,0,0,&hash)&&CryptHashData(hash,data,n,0)&&
      CryptGetHashParam(hash,HP_HASHVAL,result,&length,0)&&length==sizeof result&&!std::memcmp(result,expected,sizeof result);
    if(hash)CryptDestroyHash(hash);return ok;
}
template<class Reader> bool VerifyMaskedArchive(std::uint64_t size,Reader read){
    if(size!=ArchiveBytes)return false;
    unsigned char prefix[PrefixBytes]{};
    DWORD loaded=0;
    while(loaded<PrefixBytes){
        DWORD got=0;if(!read(prefix+loaded,PrefixBytes-loaded,&got)||!got||got>PrefixBytes-loaded)return false;
        loaded+=got;
    }
    HCRYPTPROV provider=0;HCRYPTHASH hash=0;
    if(!CryptAcquireContextW(&provider,nullptr,nullptr,PROV_RSA_AES,CRYPT_VERIFYCONTEXT))return false;
    Spans spans{};
    bool ok=DigestMatch(provider,prefix,PrefixBytes,PrefixHash)&&Layout(prefix,PrefixBytes,spans)&&
      CryptCreateHash(provider,CALG_SHA_256,0,0,&hash)&&CryptHashData(hash,prefix,PrefixBytes,0);
    unsigned char chunk[65536]{},digest[32]{};
    unsigned total=PrefixBytes,index=0,masked=0;
    if(ok)for(;;){
        DWORD got=0;
        if(!read(chunk,sizeof chunk,&got)||got>sizeof chunk){ok=false;break;}
        if(!got)break;
        if(got>ArchiveBytes-total){ok=false;break;}
        masked+=MaskChunk(chunk,got,total,spans,index);
        total+=got;
        if(!CryptHashData(hash,chunk,got,0)){ok=false;break;}
    }
    DWORD digestSize=sizeof digest;
    ok=ok&&total==ArchiveBytes&&masked==MaskedBytes&&index==SpanCount&&
      CryptGetHashParam(hash,HP_HASHVAL,digest,&digestSize,0)&&digestSize==sizeof digest&&!std::memcmp(digest,MaskedHash,sizeof digest);
    if(hash)CryptDestroyHash(hash);CryptReleaseContext(provider,0);return ok;
}
}
