#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <detours.h>
#include <intrin.h>
#include <cstdint>
#include <cstring>
#include <cwchar>
#include "ModuleRegistry.h"
#include "Diagnostics.h"
#include "TendencyScale.h"

namespace TendencyTrial {
namespace {
using Native=int(__cdecl*)(int,int,const int*);
Native stock=nullptr;
unsigned char* image=nullptr;
constexpr unsigned TargetRva=0x305c90;
constexpr unsigned CallRvas[]={0x24b08f,0x360f40,0x36a065,0x36bf7b};
constexpr unsigned char Signature[]={0x8b,0x4c,0x24,0x04,0x85,0xc9,0x53,0x57,0xb8,0x03,0,0,0,0xbb,1,0,0,0,0x75,0x67,0x39,0x5c,0x24,0x10};
volatile LONG reported[2][4]{};
volatile LONG fallbackReported=0;
bool Match(const void* p,const void* expected,size_t n) {
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(p,&m,sizeof m)||m.AllocationBase!=image||m.State!=MEM_COMMIT||(m.Protect&(PAGE_GUARD|PAGE_NOACCESS)))return false;
    const auto off=reinterpret_cast<std::uintptr_t>(p)-reinterpret_cast<std::uintptr_t>(m.BaseAddress);
    return n<=m.RegionSize && off<=m.RegionSize-n && !std::memcmp(p,expected,n);
}
int __cdecl Calculate(int position,int rookie,const int* ratings) {
    int code=-1;
    if(rookie==0||rookie==1) {
        __try {code=TendencyScale::Classify(position,ratings);}
        __except(EXCEPTION_EXECUTE_HANDLER){code=-1;}
    }
    if(code<0) {
        if(position!=2 && InterlockedIncrement(&fallbackReported)==1)
            Gameplay::Log(L"franchise-tendency: unexpected classifier input, delegated to stock");
        return stock(position,rookie,ratings);
    }
    const auto caller=reinterpret_cast<std::uintptr_t>(_ReturnAddress())-reinterpret_cast<std::uintptr_t>(image);
    for(unsigned i=0;i<4;++i) if(caller==CallRvas[i]+5 && InterlockedCompareExchange(&reported[rookie][i],1,0)==0) {
        wchar_t text[160]{};
        swprintf_s(text,L"franchise-tendency: native caller RVA %X, rookie %d, position %d -> %d",CallRvas[i],rookie,position,code);
        Gameplay::Log(text);
    }
    return code;
}
}
Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& ctx) {
    using S=Gameplay::ModuleStatus;
    static bool active=false;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6)return {S::Unsupported};
    if(active)return {S::Active};
    image=ctx.image;
    auto* target=image+TargetRva;
    if(!Match(target,Signature,sizeof Signature))return {ctx.startup?S::Pending:S::Failed,L"Native tendency signature did not match"};
    for(unsigned rva:CallRvas) {
        unsigned char expected[5]={0xe8}; const std::int32_t rel=static_cast<std::int32_t>(TargetRva)-static_cast<std::int32_t>(rva+5);
        std::memcpy(expected+1,&rel,4);
        if(!Match(image+rva,expected,sizeof expected))return {ctx.startup?S::Pending:S::Failed,L"Native tendency caller mismatch"};
    }
    stock=reinterpret_cast<Native>(target);
    auto rc=DetourTransactionBegin();
    if(rc!=NO_ERROR)return {S::Failed,L"Could not begin tendency detour"};
    rc=DetourUpdateThread(GetCurrentThread());
    if(rc==NO_ERROR)rc=DetourAttach(reinterpret_cast<PVOID*>(&stock),Calculate);
    if(rc!=NO_ERROR){DetourTransactionAbort();return {S::Failed,L"Could not attach tendency detour"};}
    if(DetourTransactionCommit()!=NO_ERROR)return {S::Failed,L"Could not commit tendency detour"};
    active=true;
    return {S::Active,L"Fixed position/style thresholds; native fullback fallback"};
}
}
