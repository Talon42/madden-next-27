#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace RookieCoachManagementScene {
constexpr std::size_t Size=789875;
constexpr unsigned char Hash[32]={
    0xba,0xbd,0xa1,0x0e,0x30,0xce,0x76,0x89,0xfc,0x49,0xae,0x3c,0xff,0xd1,0x25,0xf4,
    0x08,0x76,0xf2,0x81,0x92,0x20,0x8a,0x8f,0x89,0xbc,0x7b,0xf7,0xe0,0xfb,0xfa,0x02};
constexpr std::size_t ChildDescriptor=0xce0c,Children=0x1e8c8;
constexpr std::uint32_t ChildIds[8]={832,933,1034,1135,1236,1337,1438,1539};
constexpr unsigned Removed=933,Fill=832;
constexpr std::size_t FillY=0x5694c,RemovedY=0x663fc;
constexpr std::size_t RemovedCallback=0xc0427,Callsite=0xc0af4;
constexpr unsigned char CallbackPrefix[]={0x41,0x41,0x57,0xec,0x9a,0x03,0x00,0xfc,0xff,0x43,0xf4,0xa1,0x0b,0x00,0x42};
constexpr unsigned char Caller[]={0x41,0x10,0xfd,0xff,0xff,0xff,0x1a,0x43,0x27,0x04,0x0c,0x00,0x42,0x42};
constexpr unsigned char HiddenWrite[]={0x41,0x10,0x0a,0x00,0x00,0x80,0x55,0xa8,0x00,0x00,0x00,0xfb,0xff,
    0x55,0x8c,0x00,0x00,0x00,0xfa,0xff,0x10,0xfb,0xff,0xff,0xff,0x1a,0x10,0x03,0x00,0x00,0x00,0x0b,0x42,0x42,0x42,0x42};
inline std::uint32_t U(const unsigned char* b,std::size_t at){std::uint32_t x;std::memcpy(&x,b+at,4);return x;}
inline void W(unsigned char* b,std::size_t at,std::uint32_t v){std::memcpy(b+at,&v,4);}
inline bool Route(unsigned group,unsigned scene){return (group==16&&scene==21)||(group==15&&scene==25);}
inline bool Patch(unsigned char* b,std::size_t n){
    // This is the native child-list descriptor, not the loader relocation
    // list. The object and its relocation entries must remain allocated
    // because stock initializers still address it by root-relative offset.
    if(!b||n!=Size||U(b,0)!=1723||U(b,4)!=48||U(b,48)!=0x2c904||
       U(b,ChildDescriptor)!=0x4ebe4||U(b,ChildDescriptor+4)!=8||
       U(b,ChildDescriptor+8)!=Children||U(b,48+20*Fill)!=0x56940||
       U(b,48+20*Removed)!=0x663f0||U(b,FillY)!=0x43840000||
       U(b,RemovedY)!=0x43700000||std::memcmp(b+RemovedCallback,CallbackPrefix,sizeof CallbackPrefix)||
       std::memcmp(b+Callsite,Caller,sizeof Caller)||std::memcmp(b+0xc050f,HiddenWrite,sizeof HiddenWrite))return false;
    for(unsigned i=0;i<8;++i)
        if(U(b,Children+8*i)!=0xffffffff||U(b,Children+8*i+4)!=ChildIds[i])return false;
    // Preserve the entire eight-child graph; the obsolete widget still needs
    // native initialization. Only existing parent Y-position fields change.
    // Move the obsolete option outside the 800x600 native layout and compact
    // the following Fill Rosters row into its old position. Existing no-op
    // callback below means the old option cannot write its setting. Keyboard
    // focus behavior is left stock until explicitly tested in the native UI.
    W(b,RemovedY,0xc5000000); // -2048, outside the menu viewport
    W(b,FillY,0x43700000);    // 240, old obsolete-row Y
    // Stock per-row updater (sole callsite C0AFC) contains the CFDP write.
    // Return before allocating locals; caller retains its argument slots
    // and consumes them by the existing pair of 0x42 instructions.
    b[RemovedCallback]=0x44;
    return true;
}
}
