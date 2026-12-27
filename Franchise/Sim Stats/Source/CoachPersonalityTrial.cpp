#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstring>
#include "CoachPersonalityPatch.h"
#include "DefensivePolicy.h"
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#ifdef MADDEN_NO_FULLBACK_DRAFT_TRIAL
#include "../../../Gameplay/Runtime/Diagnostics.h"
#include "CoachHiringTraceTrial.inl"
#endif

namespace CoachPersonalityTrial {
namespace {
std::uintptr_t gSql=0;
unsigned __cdecl ComputeDefense(std::uint32_t id,const char* name) {
    return DefensivePolicy::NewCoach(id,name);
}
int __cdecl ComputePass(std::uint32_t id,const char* name) { return CoachPersonality::PassShare(id,name); }
#ifdef MADDEN_SIM_COACH_AGGRESSION_TRIAL
int __cdecl ComputeAggression(std::uint32_t id,const char* name) { return CoachPersonality::Aggression(id,name); }
#endif

int __cdecl ComputeCarry(std::uint32_t id,const char* name) { return CoachPersonality::CarryShare(id,name); }
// Args point to the original SQL entry ESP, where +0 is the return address.
// The native SQL implementation is cdecl (original caller adds 60h).
// The helper calls it with the same original values plus exactly one CRBT.
std::uint32_t __cdecl CreateWithCarry(const std::uint32_t* a) {
    using SqlFn=std::uint32_t(__cdecl*)(std::uint32_t,const char*,...);
    return reinterpret_cast<SqlFn>(gSql)(a[1],CoachPersonality::CreatedQueryCarry,
        a[3],a[4],a[5],a[6],a[7],a[8],a[9],a[10],a[11],a[12],a[13],
        a[14],a[15],a[16],a[17],a[18],a[19],a[20],a[21],a[22],a[23],a[24],
        CoachPersonality::CarryShare(a[3],nullptr));
}

// Caller stack at SQL entry: ret, DB handle, SQL, SQL arguments.
// Retired player: CLNA +0c, CCID +10, COTR +9c, CRBT +a8. pushfd/pushad add 24h.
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
        mov eax,[esp+30h]
        mov ecx,[esp+34h]
        push eax
        push ecx
        call ComputeCarry
        add esp,8
        mov [esp+0cch],eax
        mov eax,[esp+30h]
        mov ecx,[esp+34h]
        push eax
        push ecx
        call ComputeDefense
        add esp,8
        movzx ecx,al
        shr eax,8
        mov [esp+0c4h],ecx
        mov [esp+0c8h],eax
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
        mov eax,[esp+30h]
        push 0
        push eax
        call ComputeDefense
        add esp,8
        movzx ecx,al
        shr eax,8
        mov [esp+7ch],ecx
        mov [esp+80h],eax
        lea eax,[esp+24h]
        push eax
        call CreateWithCarry
        add esp,4
        mov [esp+1ch],eax
        popad
        popfd
        ret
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
    constexpr unsigned char cleanup[]={0x83,0xc4,0x60};
    if(!Match(image,image+0x464b08,CreatedQueryStock,sizeof CreatedQueryStock)||
       !Match(image,created+5,cleanup,sizeof cleanup))
        return {S::Failed,L"Fictional coach query or cdecl cleanup differs"};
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
#ifdef MADDEN_NO_FULLBACK_DRAFT_TRIAL
    Gameplay::LogComponent(L"coach-hiring",CoachHiringTrace::Install(image) ? L"Coach vacancy fallback active; standard hiring still runs first." : L"Coach vacancy fallback not installed: native signature mismatch.");
#endif
    active=true;
#ifdef MADDEN_SIM_COACH_AGGRESSION_TRIAL
    return {S::Active,L"New coaches receive individual pass (48-65), offensive aggression (45-90), and RB1 (55-100) philosophies (test only)"};
#else
    return {S::Active,L"New fictional and retired-player coaches receive individual pass and RB1 philosophies (test only)"};
#endif
}
}
