#pragma once
#include "RookieAutoSignScene.h"
namespace RookieSkipScene {
constexpr std::size_t Size=327291,PatchedSize=Size+512;
constexpr unsigned char Hash[32]={0x56,0xe5,0x07,0xe2,0xd3,0x90,0x5e,0xe7,0x95,0x1b,0x2d,0xe7,0xbe,0xf3,0x14,0x36,0xe7,0x30,0xf7,0xb8,0xef,0x42,0xcd,0x89,0x28,0x25,0x57,0x7b,0x1e,0x33,0x0a,0xd6};
constexpr std::size_t Gate=0x4edc3,StockNext=0x4edd7,StockRefresh=0x4ee12;
constexpr std::size_t Extra=Size,Blocked=Size+80,Modal=Size+136,ModalOp=Modal+51,Text1=Size+280,Text2=Size+344;
constexpr std::size_t Descriptors=0x3ce04,Desc1=Descriptors+172*12,Desc2=Descriptors+168*12;
constexpr std::size_t OriginalText1=257536,OriginalText2=257432,Text1Cap=64,Text2Cap=48;
constexpr unsigned char Simulate[]={0x41,0x10,3,0,0,0x80,0x10,0xfc,0xff,0xff,0xff,0x1a,0x10,1,0,0,0,0x0b,0x42,0x42};
constexpr unsigned char Refresh[]={0x41,0x55,0xc8,0,0,0,0xfa,0xff,0x10,0xf9,0xff,0xff,0xff,0x1a,0x43,0xcd,0xf0,4,0,0x42,0x42,0x42};
constexpr unsigned char WriteCurrent[]={0x10,0xfe,0xff,0xff,0xff,0x1a,0x56,0xc8,0,0,0,0xfa,0xff};
constexpr char Original1[]="THIS WILL SKIP ALL OFF-SEASON TASKS";
constexpr char Original2[]="PRIOR TO SIGN DRAFT PICKS.";
using RookieAutoSignScene::VM;using RookieAutoSignScene::Read32;using RookieAutoSignScene::Write32;using RookieAutoSignScene::Jump;using RookieAutoSignScene::Target;
inline void Native(VM& x,unsigned id){x.byte(0x41);x.lit(id);x.lit(0);x.byte(0x0b);}
inline bool ModalCode(unsigned char* b,bool two,bool dynamic=false){
    VM x{b,Modal};x.byte(0x41);x.lit(0x14000c);x.lit(0x240);x.lit(1);x.str(171);x.str(dynamic?172:159);
    if(two)x.str(168);else x.lit(0);x.str(174);x.lit(0);x.lit(0);
    while(x.p<ModalOp)x.byte(0x6a);if(x.p!=ModalOp)return false;
    x.byte(0x70);x.byte(8);x.byte(0x42);
    // Native popup has fully returned: restore exact stock description/label.
    Native(x,0x80000014);x.byte(0x42);
    x.bytes(WriteCurrent,sizeof WriteCurrent);x.jmp(StockRefresh);
    return x.p<Text1;
}
inline bool Patch(unsigned char* b,std::size_t n){
    if(!b||n!=PatchedSize||Read32(b+8)!=391||Read32(b+12)!=Descriptors||
       std::memcmp(b+Gate,Simulate,sizeof Simulate)||std::memcmp(b+StockRefresh,Refresh,sizeof Refresh)||
       Read32(b+Desc1)!=1||Read32(b+Desc2)!=1||Read32(b+Desc1+4)!=sizeof Original1-1||Read32(b+Desc2+4)!=sizeof Original2-1||
       Read32(b+Desc1+8)!=OriginalText1||Read32(b+Desc2+8)!=OriginalText2||
       std::memcmp(b+OriginalText1,Original1,sizeof Original1)||std::memcmp(b+OriginalText2,Original2,sizeof Original2))return false;
    VM x{b,Extra};Native(x,0x80000013);x.lit(1);x.byte(0x36);x.jmp(Blocked,0x3f);
    x.bytes(Simulate,sizeof Simulate);x.jmp(StockNext);if(x.p>=Blocked)return false;
    VM y{b,Blocked};y.jmp(Modal);
    if(!ModalCode(b,false))return false;
    Jump(b,Gate,Extra);return true;
}
inline bool Relocated(const unsigned char* b,std::size_t n){
    if(!b||n!=PatchedSize||Read32(b+8)!=391||b[Gate]!=0x10||b[Gate+5]!=0x40||Target(b,Gate)!=Extra||
       std::memcmp(b+StockRefresh,Refresh,sizeof Refresh)||Read32(b+Desc1)!=1||Read32(b+Desc2)!=1)return false;
    const auto ptr=[&](std::size_t o){return static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(b+o));};
    return Read32(b+12)==ptr(Descriptors)&&
       ((Read32(b+Desc1+8)==ptr(OriginalText1)&&Read32(b+Desc1+4)==sizeof Original1-1)||
        (Read32(b+Desc1+8)==ptr(Text1)&&Read32(b+Desc1+4)<Text1Cap))&&
       ((Read32(b+Desc2+8)==ptr(OriginalText2)&&Read32(b+Desc2+4)==sizeof Original2-1)||
        (Read32(b+Desc2+8)==ptr(Text2)&&Read32(b+Desc2+4)<Text2Cap));
}
inline bool Restore(unsigned char* b,std::size_t n){
    if(!Relocated(b,n))return false;
    const auto ptr=[&](std::size_t o){return static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(b+o));};
    Write32(b+Desc1+8,ptr(OriginalText1));Write32(b+Desc1+4,sizeof Original1-1);
    Write32(b+Desc2+8,ptr(OriginalText2));Write32(b+Desc2+4,sizeof Original2-1);return ModalCode(b,false);
}
inline bool Warning(unsigned char* b,std::size_t n,const char* one,const char* two){
    if(!Relocated(b,n)||!one||!two||std::strlen(one)>=Text1Cap||std::strlen(two)>=Text2Cap)return false;
    const auto ptr=[&](std::size_t o){return static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(b+o));};
    if(!ModalCode(b,*two!=0,true))return false;
    Write32(b+Desc1+8,ptr(Text1));Write32(b+Desc2+8,ptr(Text2));
    return RookieAutoSignScene::Text(b,Desc1,Text1,Text1Cap,one)&&RookieAutoSignScene::Text(b,Desc2,Text2,Text2Cap,two);
}
}
