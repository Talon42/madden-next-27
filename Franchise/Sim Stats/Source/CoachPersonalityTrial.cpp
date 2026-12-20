#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstring>
#include "CoachPersonalityPatch.h"
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
namespace CoachPersonalityTrial {
namespace {
std::uintptr_t gSql=0;
int __cdecl ComputePass(std::uint32_t id,const char* name) { return CoachPersonality::PassShare(id,name); }
#ifdef MADDEN_SIM_COACH_AGGRESSION_TRIAL
int __cdecl ComputeAggression(std::uint32_t id,const char* name) { return CoachPersonality::Aggression(id,name); }
#endif

// Caller stack at SQL entry: ret, DB handle, SQL, SQL arguments.
// Retired player: CLNA +0c, CCID +10, COTR +9c. pushfd/pushad add 24h.
__declspec(naked) void Retired() {
    __asm {
        pushfd
        pushad
        mov eax,[esp+30h]
        mov ecx,[esp+34h]
        push eax
        push ecx
        call ComputePass
        add esp,8
        mov [esp+0c0h],eax
#ifdef MADDEN_SIM_COACH_AGGRESSION_TRIAL
        mov eax,[esp+30h]
        mov ecx,[esp+34h]
        push eax
        push ecx
        call ComputeAggression
        add esp,8
        mov [esp+0bch],eax
#endif
        popad
        popfd
        jmp dword ptr [gSql]
    }
}
// Newly generated coach: CCID +0c, placeholder CLNA +10, COTR +54.
// The real name is assigned subsequently; use the allocated coach ID.
__declspec(naked) void Created() {
    __asm {
        pushfd
        pushad
        mov eax,[esp+30h]
        push 0
        push eax
        call ComputePass
        add esp,8
        mov [esp+78h],eax
#ifdef MADDEN_SIM_COACH_AGGRESSION_TRIAL
        mov eax,[esp+30h]
        push 0
        push eax
        call ComputeAggression
        add esp,8
        mov [esp+74h],eax
#endif
        popad
        popfd
        jmp dword ptr [gSql]
    }
}
bool Match(unsigned char* image,const void* addr,const void* expected,std::size_t size) {
    MEMORY_BASIC_INFORMATION mbi{};
    if(!VirtualQuery(addr,&mbi,sizeof mbi)||mbi.AllocationBase!=image||
        mbi.State!=MEM_COMMIT||(mbi.Protect&(PAGE_NOACCESS|PAGE_GUARD)))return false;
    const auto delta=reinterpret_cast<std::uintptr_t>(addr)-reinterpret_cast<std::uintptr_t>(mbi.BaseAddress);
    return size<=mbi.RegionSize&&delta<=mbi.RegionSize-size&&!std::memcmp(addr,expected,size);
}
}
Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& ctx) {
    using S=Gameplay::ModuleStatus;static bool active=false;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6)return {S::Unsupported};
    if(active)return {S::Active};
    if(!ctx.startup)return {S::Failed,L"Coach personality requires startup"};
    using namespace CoachPersonality;
    auto* image=ctx.image;auto* retired=image+RetiredRva;auto* created=image+CreatedRva;
    if(!Match(image,retired,RetiredStock.data(),5)||!Match(image,created,CreatedStock.data(),5))
        return {S::Pending,L"Waiting for exact native coach insert sites"};
    // Verify associated query pointer and SQL call setup, not only CALL relative displacement.
    constexpr unsigned char rq[]={0x68,0x00,0xc2,0x85,0x00,0x6a,0x00};
    constexpr unsigned char cq[]={0x68,0x08,0x4b,0x86,0x00,0x57};
    if(!Match(image,retired-7,rq,sizeof rq)||!Match(image,created-6,cq,sizeof cq))
        return {S::Failed,L"Coach insert argument layout mismatch"};
    const auto a=Redirect(static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(retired)),
        static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&Retired)));
    const auto b=Redirect(static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(created)),
        static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&Created)));
    DWORD ar=0,br=0,tmp=0;
    if(!VirtualProtect(retired,5,PAGE_EXECUTE_READWRITE,&ar))return {S::Failed,L"Cannot protect retired coach call"};
    if(!VirtualProtect(created,5,PAGE_EXECUTE_READWRITE,&br)){
        VirtualProtect(retired,5,ar,&tmp);return {S::Failed,L"Cannot protect new coach call"};
    }
    gSql=reinterpret_cast<std::uintptr_t>(image+SqlRva);
    std::memcpy(retired,a.data(),5);std::memcpy(created,b.data(),5);
    bool ok=!std::memcmp(retired,a.data(),5)&&!std::memcmp(created,b.data(),5)&&
        FlushInstructionCache(GetCurrentProcess(),retired,5)&&FlushInstructionCache(GetCurrentProcess(),created,5);
    if(!ok){std::memcpy(retired,RetiredStock.data(),5);std::memcpy(created,CreatedStock.data(),5);
        FlushInstructionCache(GetCurrentProcess(),retired,5);FlushInstructionCache(GetCurrentProcess(),created,5);}
    bool ra=VirtualProtect(retired,5,ar,&tmp)!=FALSE,rb=VirtualProtect(created,5,br,&tmp)!=FALSE;
    if(!ra||!rb){
        if(VirtualProtect(retired,5,PAGE_EXECUTE_READWRITE,&tmp)){std::memcpy(retired,RetiredStock.data(),5);FlushInstructionCache(GetCurrentProcess(),retired,5);VirtualProtect(retired,5,ar,&tmp);}
        if(VirtualProtect(created,5,PAGE_EXECUTE_READWRITE,&tmp)){std::memcpy(created,CreatedStock.data(),5);FlushInstructionCache(GetCurrentProcess(),created,5);VirtualProtect(created,5,br,&tmp);}
        return {S::Failed,L"Coach hook page protection restore failed"};
    }
    if(!ok)return {S::Failed,L"Coach hook verification failed"};
    active=true;
#ifdef MADDEN_SIM_COACH_AGGRESSION_TRIAL
    return {S::Active,L"New coaches receive individual pass (48-65) and offensive aggression (45-90) philosophies (test only)"};
#else
    return {S::Active,L"New fictional and retired-player coaches receive individual 48-65 percent pass philosophy (test only)"};
#endif
}
}
