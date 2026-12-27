#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace RookieAutoSignScene {
constexpr std::size_t Size=841721,PatchedSize=Size+512;
constexpr unsigned char Hash[32]={
    0x23,0x9a,0xab,0x9b,0x8d,0x57,0x22,0x60,0x02,0x78,0x2a,0xf6,0x95,0xec,0x93,0x5a,
    0x0c,0x32,0x7d,0x32,0x1e,0x0d,0xa5,0x9c,0xf1,0xb6,0x5a,0x84,0xea,0x3f,0x22,0x83};
constexpr std::size_t Cut=0xcc7d1,Cpu=0xcc80a,Cancel=0xcc831;
constexpr std::size_t Warning=0xcc784,Normal=0xcc846;
constexpr std::size_t SignBranch=0xccc18,SignEnd=0xcccf0;
constexpr std::size_t Extra=Size,ExtraWarning=Size+240,ExtraEnd=Size+340,NoEnd=Size+400;
constexpr std::size_t Desc1=0x9e520,Desc2=0x9e52c,Text1=0xa1068,Text2=0xa10a8;
constexpr std::size_t Text1Cap=64,Text2Cap=48;
constexpr std::size_t ConfirmDesc=0x9d920+267*12;
constexpr unsigned char WarningBytes[]={
    0x10,0x0c,0x00,0x14,0x00,0x10,0xa0,0x01,0x00,0x00,0x10,0x03,0x00,0x00,0x00,
    0x10,0xff,0x00,0x00,0x00,0x6f,0x10,0x00,0x01,0x00,0x00,0x6f,
    0x10,0x01,0x01,0x00,0x00,0x6f,0x10,0x02,0x01,0x00,0x00,0x6f,
    0x10,0x03,0x01,0x00,0x00,0x6f,0x10,0x04,0x01,0x00,0x00,0x6f,0x70,0x08};
constexpr unsigned char CutBytes[]={0x41,0x10,0x16,0,0,0x80,0x10,0,0,0,0,0x10,1,0,0,0,0x0b,0x42,0x42};
constexpr unsigned char CpuBytes[]={0x41,0x10,0x16,0,0,0x80,0x10,1,0,0,0,0x10,1,0,0,0,0x0b,0x42,0x42};
constexpr unsigned char CancelBytes[]={0x41,0x10,0xfb,0xff,0xff,0xff,0x1a,0x43,0xb6,0xd0,0x0c,0x00,0x42,0x42};
constexpr unsigned char SignBranchBytes[]={0x41,0x10,0x1b,0,0,0x80,0x10,0xfc,0xff,0xff,0xff,0x1a,0x10,1,0,0,0,0x0b,0x42};
constexpr unsigned char SignCall[]={0x41,0x10,0x0f,0,0,0x80,0x10,0,0,0,0,0x10,1,0,0,0,0x0b,0x42,0x42};
constexpr unsigned char RefreshCall[]={0x41,0x10,0xfa,0xff,0xff,0xff,0x1a,0x43,0xc9,0xc8,0x0c,0x00,0x42,0x42};
// Stock list rebuild CC489: requery current team/filter with current sort; repaint rows and selected detail.
constexpr unsigned char RebuildListCall[]={0x41,0x10,0xfa,0xff,0xff,0xff,0x1a,0x43,0x89,0xc4,0x0c,0x00,0x42,0x42};
constexpr char Prior1[]="Remaining unsigned draft picks for unassisted";
constexpr char Prior2[]="<USER> coaches will NOT be signed.";
constexpr char New1[]="DRAFT PICKS REQUIRE CAP ROOM OR ROSTER SPACE";
constexpr char New2[]="";
constexpr char Confirm[]="Continue to Sign All Players";
inline void Write32(unsigned char* p,std::uint32_t x){std::memcpy(p,&x,4);}
inline std::uint32_t Read32(const unsigned char* p){std::uint32_t x;std::memcpy(&x,p,4);return x;}
inline void Jump(unsigned char* b,std::size_t from,std::size_t to,unsigned char op=0x40){
    b[from]=0x10;Write32(b+from+1,static_cast<std::uint32_t>(static_cast<std::int32_t>(to-from-6)));b[from+5]=op;
}
inline std::intptr_t Target(const unsigned char* b,std::size_t off){
    return static_cast<std::intptr_t>(off)+6+static_cast<std::int32_t>(Read32(b+off+1));
}
struct VM {
    unsigned char* b;std::size_t p;
    void byte(unsigned char x){b[p++]=x;}
    void lit(std::uint32_t x){byte(0x10);Write32(b+p,x);p+=4;}
    void str(unsigned id){lit(id);byte(0x6f);}
    void bytes(const unsigned char* src,std::size_t n){std::memcpy(b+p,src,n);p+=n;}
    void jmp(std::size_t to,unsigned char op=0x40){Jump(b,p,to,op);p+=6;}
    void popup(bool ask,bool two,std::size_t fixedOp=0){
        lit(0x14000c);lit(ask?0x160:0x240);lit(ask?2:1);
        str(ask?272:255); // stock titled Yes/No or Warning; scene-local Sign Players title
        str(ask?267:256);
        if(two&&!ask)str(257);else lit(0);
        str(ask?263:260);
        if(ask)str(264);else lit(0);
        lit(0);
        // VM opcode 0x6A is a native no-op (6E6274 dispatch ->6E618A).
        // Preserve the original asynchronous popup dispatch and return IP.
        while(fixedOp&&p<fixedOp)byte(0x6a);
        byte(0x70);byte(8);
    }
    void choice(std::size_t no){
        lit(0xfffffffd);byte(0x1b);lit(0xfffffffe);byte(0x1a);lit(1);byte(0x36);jmp(no,0x3f);
    }
};
inline bool Text(unsigned char* b,std::size_t desc,std::size_t at,std::size_t capacity,const char* text){
    const auto len=std::strlen(text);
    if(len>=capacity)return false;
    std::memset(b+at,0,capacity);std::memcpy(b+at,text,len);
    Write32(b+desc+4,static_cast<std::uint32_t>(len));
    return true;
}
inline bool WarningCode(unsigned char* b,bool two){
    VM w{b,Warning};w.popup(false,two,0xcc7b7);
    if(w.p!=0xcc7b9)return false;
    // Exact original result store and two conditional branches are kept.
    // Every real return from the single-button popup (incl escape) falls
    // through both false branches to the original native Cancel callback.
    Write32(b+0xcc7c6,0x7ffffffe);Write32(b+0xcc7ff,0x7ffffffd);
    // Even malformed impossible ordinals may not reach old cut/CPU calls.
    Jump(b,Cut,Cancel);Jump(b,Cpu,Cancel);
    VM e{b,ExtraWarning};e.byte(0x41);e.popup(false,two);e.byte(0x42);e.jmp(ExtraEnd);
    return e.p<ExtraEnd;
}
inline bool Patch(unsigned char* b,std::size_t n){
    if(!b||n!=PatchedSize||
       std::memcmp(b+Warning,WarningBytes,sizeof WarningBytes)||
       std::memcmp(b+Cut,CutBytes,sizeof CutBytes)||
       std::memcmp(b+Cpu,CpuBytes,sizeof CpuBytes)||
       std::memcmp(b+Cancel,CancelBytes,sizeof CancelBytes)||
       std::memcmp(b+SignBranch,SignBranchBytes,sizeof SignBranchBytes)||
       std::memcmp(b+0xa1068,Prior1,sizeof Prior1-1)||
       std::memcmp(b+0xa1098,Prior2,sizeof Prior2-1))return false;
    const auto ct=Read32(b+ConfirmDesc+8),cl=Read32(b+ConfirmDesc+4);
    if(cl<sizeof Confirm-1||ct+cl>=Size||std::memcmp(b+ct,"sign_pick.code:: Bring it back!!",cl))return false;
    // Reuse only now-unreferenced warning string storage. No trailing spaces,
    // real descriptor length and NUL terminator let stock popup align text.
    Write32(b+Desc1+8,Text1);Write32(b+Desc2+8,Text2);
    if(!Text(b,Desc1,Text1,Text1Cap,New1)||!Text(b,Desc2,Text2,Text2Cap,New2)||
       !Text(b,ConfirmDesc,ct,cl+1,Confirm)||!WarningCode(b,false))return false;
    constexpr unsigned signLabels[]={272,275};
    for(unsigned id:signLabels){
        const auto desc=0x9d920+id*12,at=Read32(b+desc+8);
        if(Read32(b+desc)!=1||Read32(b+desc+4)!=11||
           Read32(b+desc+12+8)!=at+16||std::memcmp(b+at,"Sign Player",12)||
           !Text(b,desc,at,16,"Sign Players"))return false;
    }
    VM x{b,Extra};x.byte(0x41);x.popup(true,false);x.choice(NoEnd);
    x.bytes(SignCall,sizeof SignCall);
    // Same native predicate ID as existing advance; selected action has a
    // one-shot native result, avoiding an all-team commit or stage advance.
    x.byte(0x41);x.lit(0x80000017);x.lit(0);x.byte(0x0b);
    x.lit(0xfffffffd);x.byte(0x1b);x.lit(0xfffffffe);x.byte(0x1a);x.lit(1);x.byte(0x36);
    x.jmp(ExtraEnd,0x3f);x.jmp(ExtraWarning);
    if(x.p>=ExtraWarning)return false;
    VM z{b,ExtraEnd};z.bytes(RebuildListCall,sizeof RebuildListCall);z.bytes(RefreshCall,sizeof RefreshCall);
    z.byte(0x42);z.byte(0x42);z.byte(0x42);z.byte(0x44);
    if(z.p>=NoEnd)return false;
    VM no{b,NoEnd};no.byte(0x42);no.byte(0x42);no.byte(0x42);no.byte(0x44);
    Jump(b,SignBranch,Extra);
    return true;
}
inline bool RuntimeWarning(unsigned char* b,std::size_t n,const char* one,const char* two){
    if(!b||n!=PatchedSize||!one||!two)return false;
    const auto ptr=[&](std::size_t o){return static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(b+o));};
    if(Read32(b+12)!=ptr(0x9d920)||Read32(b+Desc1)!=1||Read32(b+Desc1+4)>=Text1Cap||
       Read32(b+Desc1+8)!=ptr(Text1)||Read32(b+Desc2)!=1||Read32(b+Desc2+4)>=Text2Cap||
       Read32(b+Desc2+8)!=ptr(Text2)||b[Cut]!=0x10||b[Cut+5]!=0x40||Target(b,Cut)!=Cancel||
       b[Cpu]!=0x10||b[Cpu+5]!=0x40||Target(b,Cpu)!=Cancel||
       b[SignBranch]!=0x10||b[SignBranch+5]!=0x40||Target(b,SignBranch)!=Extra||
       std::memcmp(b+Cancel,CancelBytes,sizeof CancelBytes)||
       b[0xcc7b7]!=0x70||b[0xcc7b8]!=8||b[0xcc7b9]!=0x10||Read32(b+0xcc7c6)!=0x7ffffffe||Read32(b+0xcc7ff)!=0x7ffffffd||
       std::strlen(one)>=Text1Cap||std::strlen(two)>=Text2Cap)return false;
    return Text(b,Desc1,Text1,Text1Cap,one)&&Text(b,Desc2,Text2,Text2Cap,two)&&WarningCode(b,*two!=0);
}
}
