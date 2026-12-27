#include <cassert>
#include <cstdarg>
#include <cstdint>
#include <cstring>
#include <intrin.h>
#include <iostream>
#include <fstream>
#include <iterator>
#include <vector>
#include <cstdio>
#include <windows.h>
#include "../Source/RookieAutoSignScene.h"
#include "../Source/RookieSkipScene.h"
namespace Gameplay {template<class... T> void LogFormat(const wchar_t*,const char*,T...){} inline void LogComponent(const wchar_t*,const wchar_t*){}}
struct Deal {unsigned total,bonus;};
Deal PickPrice(unsigned){return {400,40};}
constexpr char kCapQuery[]="test-cap";
using Query=int (__cdecl*)(int,const char*,...);
Query query=nullptr;
void allocate(unsigned total,unsigned bonus,unsigned years,unsigned,unsigned* a){
    assert(total==400&&bonus==40&&years==4);
    for(unsigned i=0;i<4;++i)a[i]=90;
}
#define ROOKIE_AUTOSIGN_MOCK_TEST
#include "../Source/RookieAutoSign.inl"
namespace {
using namespace AutoSign;
unsigned phase,week,stage, cap,commits,validates,expectedValidates,failValidateId,failAcceptId;
Owner owners[32];
Row players[224];
unsigned pending[224],head[32],payroll[32],badSlot=224,badStatus=0;
int __cdecl MockQuery(int,const char* text,...){
    va_list args;va_start(args,text);
    auto u=[&](){return va_arg(args,unsigned);};
    auto pu=[&](){return va_arg(args,unsigned*);};
    auto ps=[&](){return va_arg(args,unsigned short*);};
    if(!std::strcmp(text,stageSQL)){*pu()=phase;*pu()=week;}
    else if(!std::strcmp(text,taskSQL))*pu()=stage;
    else if(!std::strcmp(text,ownerSQL)){
        auto h=pu(),c=pu();const auto team=u();assert(u()==0);
        *h=owners[team].human;*c=owners[team].cpu;
    }else if(!std::strcmp(text,pickCountSQL)){
        auto x=ps();const auto slot=u();*x=(slot==badSlot)?2:1;
    }else if(!std::strcmp(text,pickSQL)){
        auto player=pu(),team=pu();const auto slot=u();
        *player=players[slot].player;*team=players[slot].team;
    }else if(!std::strcmp(text,playerSQL)){
        auto club=pu(),term=pu(),rem=pu(),total=pu(),bonus=pu(),hit=pu();
        const auto& p=players[u()-1000];
        *club=p.club;*term=p.term;*rem=p.remaining;*total=p.total;*bonus=p.bonus;*hit=p.hit;
    }else if(!std::strcmp(text,pendingSQL)){auto x=ps();*x=static_cast<unsigned short>(pending[u()-1000]);}
    else if(!std::strcmp(text,payrollSQL)){auto x=pu();*x=payroll[u()];}
    else if(!std::strcmp(text,teamSQL)){auto x=va_arg(args,char*);assert(u()==1);std::memcpy(x,"CIN",4);}
    else if(!std::strcmp(text,countSQL)){auto x=ps();*x=static_cast<unsigned short>(head[u()]);}
    else if(!std::strcmp(text,kCapQuery)){*pu()=cap;*pu()=10000;}
    else {va_end(args);return 1;}
    va_end(args);return 0;
}
int __cdecl MockValidate(unsigned id,unsigned team,unsigned total,unsigned bonus,unsigned term,unsigned mode,unsigned* status){
    assert(players[id-1000].club==1015&&owners[team].human&&total==400&&bonus==40&&term==4&&mode==1);
    ++validates;*status=(id==failValidateId)?0x11:(badStatus?badStatus:1);return 0;
}
int __cdecl MockAccept(unsigned id,unsigned team,unsigned total,unsigned bonus,unsigned term){
    auto& p=players[id-1000];
    assert(p.club==1015&&p.team==team&&owners[team].human&&term==4);
    assert(head[team]<55&&payroll[team]+100<=cap/10000&&validates>=expectedValidates);
    if(id==failAcceptId)return 1;
    p.club=team;p.term=p.remaining=term;p.total=total;p.bonus=bonus;p.hit=100;
    ++head[team];payroll[team]+=100;++commits;return 0;
}
void reset(){
    phase=175;week=22;stage=20;cap=10000000;commits=validates=0;expectedValidates=7;failValidateId=failAcceptId=0;badSlot=224;badStatus=0;
    for(unsigned t=0;t<32;++t){owners[t]={0,1};head[t]=45;payroll[t]=0;}
    owners[1]={1,0};payroll[1]=650;
    for(unsigned i=0;i<224;++i){players[i]={1000+i,i<7?1u:2u,1015,0,0,0,0,0};pending[i]=0;}
    query=MockQuery;validate=MockValidate;AutoSign::accept=MockAccept;
    hooksReady=true;sceneArmed=false;
}
}
int main(int argc,char** argv){
    Need need{};char one[64]{},two[48]{};
    // Cap permits three of seven; full batch rejects without checking or writing partial deals.
    reset();assert(Eligible());Activated(nullptr);
    assert(commits==0&&head[1]==45&&payroll[1]==650&&players[0].term==0&&CheckAdvance());
    assert(Attempt(999).uncertain&&commits==0);
    auto r=Attempt(1);assert(!r.uncertain&&r.blocked==7&&r.signedCount==0&&commits==0&&validates==0);
    assert(RemainingNeed(need)&&need.team==1&&need.dollars==3500000&&need.slots==0);
    FormatNeed(need,one,two);assert(!std::strcmp(one,"$3,500,000 CAP ROOM NEEDED TO SIGN DRAFT PICKS")&&!two[0]);
    // Six roster slots, seven picks: exactly one missing, none signed.
    reset();head[1]=49;payroll[1]=0;assert(Eligible());Activated(nullptr);
    r=Attempt(1);assert(!r.uncertain&&r.blocked==7&&commits==0&&validates==0);
    assert(RemainingNeed(need)&&need.dollars==0&&need.slots==1);FormatNeed(need,one,two);assert(!std::strcmp(one,"1 ROSTER SLOT NEEDED TO SIGN DRAFT PICKS")&&!two[0]);
    // Both conflicts retain all seven and calculate both full shortage values.
    reset();head[1]=49;assert(Eligible());Activated(nullptr);
    r=Attempt(1);assert(!r.uncertain&&r.blocked==7&&commits==0&&validates==0);
    assert(RemainingNeed(need)&&need.dollars==3500000&&need.slots==1);FormatNeed(need,one,two);assert(std::strstr(one,"$3,500,000")&&std::strstr(two,"1 ROSTER SLOT"));
    // Full eligibility (including exact boundary): seven validations before first commit.
    payroll[1]=300;head[1]=48;bool clear=false;
    assert(CheckAdvance()&&commits==0&&!RemainingNeed(need,999,&clear)&&clear);
    r=Attempt(1);assert(!r.uncertain&&!r.blocked&&r.signedCount==7&&commits==7&&validates==7&&payroll[1]==1000&&head[1]==55&&!CheckAdvance());
    assert(!RemainingNeed(need));Activated(nullptr);r=Attempt(1);assert(!r.uncertain&&!r.blocked&&commits==7&&validates==7);
    assert(players[7].club==1015&&players[223].club==1015);
    // Prior already-signed picks are not charged or duplicated; all remaining two must fit.
    reset();payroll[1]=850;head[1]=53;for(unsigned i=0;i<5;++i){players[i].club=1;players[i].term=players[i].remaining=4;players[i].total=400;players[i].hit=100;players[i].bonus=40;}
    expectedValidates=2;assert(Eligible());Activated(nullptr);r=Attempt(1);assert(!r.uncertain&&r.blocked==2&&commits==0&&validates==0);
    assert(RemainingNeed(need)&&need.dollars==500000&&need.slots==0);
    payroll[1]=800;r=Attempt(1);assert(!r.uncertain&&!r.blocked&&commits==2&&validates==2&&head[1]==55&&payroll[1]==1000);
    // Last row unexpectedly rejected by native legality: all earlier valid offers remain unsigned.
    reset();payroll[1]=0;failValidateId=1006;assert(Eligible());Activated(nullptr);r=Attempt(1);
    assert(r.uncertain&&r.blocked==7&&commits==0&&validates==7);
    reset();payroll[1]=0;pending[6]=1;assert(Eligible());Activated(nullptr);r=Attempt(1);assert(r.uncertain&&r.blocked==7&&commits==0&&validates==0);
    reset();payroll[1]=0;players[6].club=9;assert(Eligible());Activated(nullptr);r=Attempt(1);assert(r.uncertain&&r.blocked==7&&commits==0&&validates==0);
    reset();head[1]=64;assert(Eligible());Activated(nullptr);r=Attempt(1);assert(r.uncertain&&commits==0&&validates==0);
    reset();badSlot=1;assert(!Eligible()&&commits==0);
    reset();players[6].player=players[0].player;assert(!Eligible()&&commits==0);
    reset();owners[2].cpu=0;assert(!Eligible()&&commits==0);
    reset();stage=19;assert(!Eligible()&&commits==0);
    reset();phase=25;assert(!Eligible()&&commits==0);
    reset();owners[1].cpu=1;assert(Eligible());Activated(nullptr);assert(commits==0&&CheckAdvance());
    reset();owners[2].human=1;payroll[1]=0;assert(Eligible());Activated(nullptr);
    r=Attempt(1);assert(!r.uncertain&&commits==7&&players[7].club==1015);
    // Confirmed Skip All preflights every human-owned club before any commit.
    reset();owners[2].human=1;payroll[1]=0;payroll[2]=900;
    for(unsigned i=14;i<224;++i)players[i].team=3;
    assert(Eligible());r=RunBatch(999,true);assert(!r.uncertain&&r.blocked==14&&commits==0&&validates==0);
    assert(RemainingNeed(need)&&need.team==2&&need.dollars==6000000);
    payroll[2]=0;expectedValidates=14;r=RunBatch(999,true);
    assert(!r.uncertain&&!r.blocked&&commits==14&&validates==14&&players[14].club==1015);
    reset();owners[2].human=1;payroll[1]=0;payroll[2]=0;
    for(unsigned i=14;i<224;++i)players[i].team=3;
    failValidateId=1013;assert(Eligible());r=RunBatch(999,true);
    assert(r.uncertain&&r.blocked==14&&commits==0&&validates==14);
    // Native hard I/O failure after successful first core accept is not rollbackable.
    reset();payroll[1]=0;failAcceptId=1001;assert(Eligible());Activated(nullptr);r=Attempt(1);
    assert(r.uncertain&&r.signedCount==1&&r.blocked==6&&commits==1&&validates==7&&players[2].club==1015);
    // Execute actual native dispatcher shim + actual relocated scene fixture
    // on mock DB: title body addresses and exact shortage restore on dismiss.
    assert(argc==2);std::ifstream f(argv[1],std::ios::binary);
    std::vector<unsigned char> schedule((std::istreambuf_iterator<char>(f)),{});
    assert(schedule.size()==RookieSkipScene::Size);
    auto* clone=static_cast<unsigned char*>(VirtualAlloc(nullptr,RookieSkipScene::PatchedSize,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE));
    assert(clone);std::memcpy(clone,schedule.data(),schedule.size());assert(RookieSkipScene::Patch(clone,RookieSkipScene::PatchedSize));
    auto ptr=[&](std::size_t o){return static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(clone+o));};
    RookieSkipScene::Write32(clone+12,ptr(RookieSkipScene::Descriptors));
    RookieSkipScene::Write32(clone+RookieSkipScene::Desc1+8,ptr(RookieSkipScene::OriginalText1));
    RookieSkipScene::Write32(clone+RookieSkipScene::Desc2+8,ptr(RookieSkipScene::OriginalText2));
    unsigned result=999;reset();skipReady=true;assert(SkipEligible());SkipActivated(clone);
    stage=19;assert(ScheduleHook(0x80000013,nullptr,0,&result)&&result==1&&commits==0);
    stage=20;assert(ScheduleHook(0x80000013,nullptr,0,&result)&&result==0&&commits==0&&stage==20);
    assert(!std::strcmp(reinterpret_cast<const char*>(clone+RookieSkipScene::Text1),"$3,500,000 CAP ROOM NEEDED TO SIGN DRAFT PICKS"));
    assert(ScheduleHook(0x80000014,nullptr,0,&result)&&result==0&&RookieSkipScene::Read32(clone+RookieSkipScene::Desc1+8)==ptr(RookieSkipScene::OriginalText1));
    payroll[1]=0;head[1]=49;assert(ScheduleHook(0x80000013,nullptr,0,&result)&&result==0&&commits==0&&stage==20);
    assert(!std::strcmp(reinterpret_cast<const char*>(clone+RookieSkipScene::Text1),"1 ROSTER SLOT NEEDED TO SIGN DRAFT PICKS"));
    assert(ScheduleHook(0x80000014,nullptr,0,&result));head[1]=48;
    assert(ScheduleHook(0x80000013,nullptr,0,&result)&&result==1&&commits==7&&stage==20);
    // Gate is the only task preflight; it never mutates stage itself.
    assert(RookieSkipScene::Read32(clone+RookieSkipScene::Desc1+8)==ptr(RookieSkipScene::OriginalText1));
    SkipActivated(nullptr);skipReady=false;VirtualFree(clone,0,MEM_RELEASE);
    assert(RoundedCap(10004999,10000)==1000&&RoundedCap(10005000,10000)==1001);
    need={1,10,1234567890};FormatNeed(need,one,two);assert(!std::strcmp(one,"$1,234,567,890 CAP ROOM NEEDED TO SIGN DRAFT PICKS"));
    std::cout<<"PASS actual batch policy: zero signatures on cap3/7, slots6/7, both, invalid identity/pending/last-validator rejection; all7 exact boundary; existing partial saves; selected-only; entry/advance read-only; exceptional native failure stops without destructive rollback; actual schedule callback other-stage/no mutation, block+exact popup restore, legal skip\n";
}
