#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstring>
#include <cassert>
#include <cstdio>
#include <cstdarg>
#include <string>
#include <initializer_list>
#define QB_OBSERVATION_SYNTHETIC
#include "../Source/QBObservation.inl"
static std::string lastLine;static std::wstring lastComponent;static unsigned lines=0;
namespace Gameplay {void LogFormat(const wchar_t* component,const char* f,...){char b[512];va_list a;va_start(a,f);vsnprintf(b,sizeof b,f,a);va_end(a);lastLine=b;lastComponent=component;++lines;SetLastError(54321);}}
int main(){using namespace QBObservation;
    auto* image=static_cast<unsigned char*>(VirtualAlloc(nullptr,0x300000,MEM_RESERVE|MEM_COMMIT,PAGE_EXECUTE_READWRITE));assert(image);assert(!Install(image));
    constexpr unsigned policySites[]={0x85a1,0x3cc0,0x3dc0,0x2f6be5,0x2f5268};
    constexpr unsigned traceSites[]={0x9416,0x94d2,0x3d1c,0x2f2840,0xa3c2};
    unsigned policyCount=0,traceCount=0,mandatory=999;
    for(unsigned i=0;i<sizeof(Hooks)/sizeof(Hooks[0]);++i){
        const auto& h=Hooks[i];for(auto x:policySites)if(h.rva==x)++policyCount;for(auto x:traceSites)if(h.rva==x)++traceCount;
        if(h.rva==0x3cc0)mandatory=i;memcpy(image+h.rva,h.bytes,h.len);
    }
    assert(policyCount==5&&mandatory!=999);
#ifdef MADDEN_QB_OBSERVATION_TRACE
    assert(traceCount==5&&sizeof(Hooks)/sizeof(Hooks[0])==10);
#else
    assert(traceCount==0&&sizeof(Hooks)/sizeof(Hooks[0])==5);
    // Release neither validates nor patches the five trace-only byte ranges.
    for(auto x:traceSites)memset(image+x,0xcc,12);
#endif
    image[Hooks[mandatory].rva]^=1;assert(!InstallAt(image));for(unsigned i=0;i<sizeof(Hooks)/sizeof(Hooks[0]);++i)if(i!=mandatory)assert(!memcmp(image+Hooks[i].rva,Hooks[i].bytes,Hooks[i].len));image[Hooks[mandatory].rva]^=1;
#ifdef MADDEN_QB_OBSERVATION_TRACE
    image[traceSites[0]]^=1;assert(!InstallAt(image));image[traceSites[0]]^=1;
#endif
    assert(InstallAt(image));for(const auto&h:Hooks){assert(image[h.rva]==0xe9);unsigned rel;memcpy(&rel,image+h.rva+1,4);assert(reinterpret_cast<unsigned>(image)+h.rva+5+rel==reinterpret_cast<unsigned>(h.target));assert(*h.resume==reinterpret_cast<unsigned>(image)+h.rva+h.len);for(unsigned j=5;j<h.len;++j)assert(image[h.rva+j]==0x90);}
#ifdef MADDEN_QB_OBSERVATION_TRACE
    assert(lastComponent==L"qb-observe"&&lastLine.find("install_ok sites=10")!=std::string::npos);
#else
    assert(lastComponent==L"qb-policy"&&lastLine=="install_ok sites=5 policy=temporary_active_qb trace=disabled");
    for(auto x:traceSites)for(unsigned j=0;j<12;++j)assert(image[x+j]==0xcc);
    const unsigned releaseLines=lines;
#endif
    VirtualFree(image,0,MEM_RELEASE);
    auto* context=syntheticContext;
    *reinterpret_cast<unsigned*>(context+0x4a64)=0;*reinterpret_cast<unsigned*>(context+0x4a6c)=2;*reinterpret_cast<int*>(context+0x4a84)=-10;*reinterpret_cast<unsigned*>(context+0x4a88)=5;
    Saved r{};unsigned stack[10]{};
#ifdef MADDEN_QB_OBSERVATION_TRACE
    unsigned player[]={1234,0};r.esi=11;r.edi=22;SetLastError(12345);Observe(&r,1);assert(GetLastError()==12345&&game==1&&seq==0&&lastLine.find("native_team0=11 native_team1=22")!=std::string::npos);
    r.esi=Context;r.eax=reinterpret_cast<unsigned>(player);Observe(&r,2);assert(seq==1&&lastLine.find("pgid=1234 pos=0")!=std::string::npos);
    r.ebp=reinterpret_cast<unsigned>(player);r.eax=223;r.edi=223;Observe(&r,3);assert(seq==2&&lastLine.find("a=223 b=223")!=std::string::npos);
    r.esp=reinterpret_cast<unsigned>(stack)-4;stack[5]=0x404857;r.ebx=Formation;r.esi=Context+0x368;r.eax=3456;*reinterpret_cast<unsigned*>(context+0x360)=1234;Observe(&r,4);assert(seq==3&&lastLine.find("old=1234 new=3456 caller=00404857")!=std::string::npos);assert(*reinterpret_cast<unsigned*>(context+0x360)==1234);
    stack[0]=0x40a4ba;stack[1]=1234;stack[2]=0x61736167;stack[3]=1;Observe(&r,5);assert(seq==4&&lastLine.find("tag=61736167 value=1")!=std::string::npos);
    stack[0]=0x500000;Observe(&r,5);assert(seq==4);
    r.ebp=Context;r.ebx=reinterpret_cast<unsigned>(player);r.esi=7;r.edi=3;Observe(&r,6);assert(seq==5&&lastLine.find("a=7 b=3")!=std::string::npos);Observe(&r,7);assert(seq==6); r.esi=Context;r.ebx=reinterpret_cast<unsigned>(player);Observe(&r,8);assert(seq==7&&lastLine.find("pressure_rush")!=std::string::npos);
    seq=MaxEvents;Observe(&r,7);assert(seq==MaxEvents+1&&lastLine.find("overflow")!=std::string::npos);unsigned n=lines;Observe(&r,7);assert(lines==n);
    gameCounter=MaxGames;Observe(&r,1);assert(game==MaxGames+1);n=lines;Observe(&r,7);assert(lines==n);
    game=1;seq=0;r.esi=Context;r.eax=1;Observe(&r,2);assert(game==0&&lastLine.find("read_error")!=std::string::npos);
#else
    // Even direct synthetic accidental trace dispatches are no-ops in release.
    r.esi=Context;r.eax=1;SetLastError(12345);Observe(&r,1);assert(!scope.team&&GetLastError()==12345);
    const auto unchanged=r;for(unsigned tag=2;tag<=8;++tag){Observe(&r,tag);assert(!memcmp(&r,&unchanged,sizeof r)&&GetLastError()==12345&&lines==releaseLines);}
#endif
    // Exhaust all 256 native statuses and existing result/identity guards.
    unsigned accepted=0;
    for(unsigned c=0;c<256;c++){
        RefreshScope x{};x.team=Context+0x24;x.pgid=1234;x.seen=true;x.status=c;
        const bool expect=c>=10 && c<=22;
        assert(CanAllow(x,1234,0,true)==expect);assert(!CanAllow(x,1234,0,false));accepted+=expect;
        assert(!CanAllow(x,1235,0,true));assert(!CanAllow(x,1234,1,true));
        x.seen=false;assert(!CanAllow(x,1234,0,true));
        x.seen=true;x.team=0;assert(!CanAllow(x,1234,0,true));
    }
    assert(accepted==13);
#ifdef MADDEN_QB_OBSERVATION_TRACE
    game=1;seq=0;
#endif
    scope={};
    *reinterpret_cast<unsigned*>(context+0x24)=11;
    *reinterpret_cast<unsigned*>(context+0x360)=1234;
    *reinterpret_cast<unsigned*>(context+0x364)=0;
    *reinterpret_cast<unsigned*>(context+0x2540)=22;
    *reinterpret_cast<unsigned*>(context+0x360+0x251c)=2345;
    *reinterpret_cast<unsigned*>(context+0x364+0x251c)=0;
    // Exercise actual saved-frame stack offsets, both refresh callers, all 256 codes.
    unsigned policies=0;
    for(unsigned caller : {0x404857u,0x407ce6u,0x407cf9u}){
      unsigned team=caller==0x407cf9?Context+0x2540:Context+0x24;
      unsigned pgid=caller==0x407cf9?2345:1234,id=caller==0x407cf9?22:11;
      for(unsigned c=0;c<256;c++){
#ifdef MADDEN_QB_OBSERVATION_TRACE
        game=0; // policy remains active after bounded trace stop.
#endif
        stack[0]=caller;stack[1]=team;stack[2]=id;
        r.esp=reinterpret_cast<unsigned>(stack)-4;Observe(&r,9);
        assert(scope.pgid==pgid&&scope.team==team&&scope.caller==caller);
        stack[1]=(c<<16)|(4u<<24);stack[2]=0x6f5268;stack[3]=pgid;r.eax=0;
        Observe(&r,11);assert(scope.seen&&scope.status==c);
        r.esi=pgid;r.eax=0;r.edi=0;syntheticCount=1;syntheticRows[0]=pgid;
        stack[2]=0xe41f50;stack[3]=0x6f5091;stack[4]=pgid;
        Observe(&r,12);
        assert(r.eax==(Temporary(c)?2u:0u));policies+=Temporary(c);
        assert(!scope.seen);
        r.eax=0;Observe(&r,12);assert(r.eax==0); // stale read prohibited
        Observe(&r,10);assert(!scope.team);
      }
    }
    assert(policies==39);
    // Initial, played/unknown caller, non-QB cached pos, mismatched id and sentinel PGID.
    for(unsigned caller : {0x40833bu,0x45af49u,0u}){
       stack[0]=caller;stack[1]=Context+0x24;stack[2]=11;Observe(&r,9);assert(!scope.team);
    }
    stack[0]=0x404857;stack[1]=Context+0x24;stack[2]=99;Observe(&r,9);assert(!scope.team);
    stack[2]=11;*reinterpret_cast<unsigned*>(context+0x364)=1;Observe(&r,9);assert(!scope.team);
    *reinterpret_cast<unsigned*>(context+0x364)=0;*reinterpret_cast<unsigned*>(context+0x360)=0x7fff;Observe(&r,9);assert(!scope.team);
    *reinterpret_cast<unsigned*>(context+0x360)=1234;Observe(&r,9);assert(scope.team);
    stack[1]=15u<<16;stack[2]=0x6f5268;stack[3]=999;r.eax=0;Observe(&r,11);assert(!scope.seen);
    stack[3]=1234;stack[2]=0x6f6000;Observe(&r,11);assert(!scope.seen);
    stack[2]=0x6f5268;r.eax=1;Observe(&r,11);assert(!scope.seen);
    r.eax=0;Observe(&r,11);assert(scope.seen);
    r.esi=1234;r.eax=1;r.edi=0;syntheticRows[0]=1234;syntheticCount=1;
    stack[2]=0xe41f50;stack[3]=0x6f5091;stack[4]=1234;Observe(&r,12);assert(r.eax==1);
    // Exact outer native selector stack and requested/candidate role checks.
    assert(ExistingQBMatch(&r,OriginalSP(&r)).valid);
    for(unsigned role=1;role<256;role++){
       syntheticNodes[1]=static_cast<unsigned char>(role);assert(!ExistingQBMatch(&r,OriginalSP(&r)).valid);
       syntheticNodes[1]=0;syntheticNodes[4]=static_cast<unsigned char>(role);assert(!ExistingQBMatch(&r,OriginalSP(&r)).valid);
       syntheticNodes[4]=0;syntheticRows[0]=1234|(role<<16);assert(!ExistingQBMatch(&r,OriginalSP(&r)).valid);
       syntheticRows[0]=1234;
    }
    stack[3]=0x6f4ee0;assert(!ExistingQBMatch(&r,OriginalSP(&r)).valid);
    stack[3]=0x6f5091;stack[4]=1235;assert(!ExistingQBMatch(&r,OriginalSP(&r)).valid);stack[4]=1234;
    stack[2]=0xe41f51;assert(!ExistingQBMatch(&r,OriginalSP(&r)).valid);stack[2]=0xe41f50;
    syntheticRows[0]=1235;assert(!ExistingQBMatch(&r,OriginalSP(&r)).valid);syntheticRows[0]=1234;
    r.edi=4;assert(!ExistingQBMatch(&r,OriginalSP(&r)).valid);r.edi=0;
    syntheticCount=92;assert(!ExistingQBMatch(&r,OriginalSP(&r)).valid);syntheticCount=1;
    assert(ExistingQBMatch(&r,OriginalSP(&r)).valid);
    // Scope must reset at new game irrespective of trace cap.
    scope.team=Context+0x24;scope.pgid=1234;SetLastError(12345);Observe(&r,1);assert(!scope.team&&GetLastError()==12345);
    // Native read failure must fail closed in both builds without an override.
    scope.team=Context+0x24;scope.pgid=1234;scope.seen=true;r.esp=0;SetLastError(12345);Observe(&r,11);assert(!scope.team&&GetLastError()==12345);
#ifndef MADDEN_QB_OBSERVATION_TRACE
    assert(lines==releaseLines); // no game/policy/overflow/read-error event logs at all.
    puts("PASS RELEASE: 5 policy/reset sites only; all 5 trace-only signatures ignored and untouched, no event logs even after all status/role tests.");
#else
    puts("PASS DEVELOPER TRACE: 10 sites, bounded game/event logging, same policy after trace cutoff.");
#endif
    printf("PASS policy status exhaustive 256 x 3 actual refresh callsites; 39 overrides; invalid scope/PGID/code/query/result/new-game and exhaustive requested/candidate non-QB role guards.\n");
    puts("PASS synthetic positive/negative site installation, rel32/resume, last-error preservation, read-error and new-game invalidation. No native game code executed.");
}


