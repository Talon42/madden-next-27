#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstring>
#include "../../Gameplay/Runtime/ModuleRegistry.h"

namespace {
std::uintptr_t resumePoll;
__declspec(naked) void NextPollPosition() {
    __asm {
        mov al,byte ptr [esp+13h]
        inc al
        cmp al,2
        jne proceed
        inc al
    proceed:
        // Native cmp al,11h still sets the loop flags. All other groups,
        // their PBBS rows, and the rest of the week update stay unchanged.
        jmp dword ptr [resumePoll]
    }
}
}
Gameplay::ModuleResult FullbackRemovalProBowlTick(const Gameplay::ModuleContext& ctx) {
    using S=Gameplay::ModuleStatus;
    static bool active=false;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6) return {S::Unsupported};
    if(active) return {S::Active};
    if(!ctx.startup) return {S::Failed,L"Pro Bowl update requires startup"};
    constexpr unsigned rva=0x35bff5;
    constexpr unsigned char expected[]{0x8a,0x44,0x24,0x13,0xfe,0xc0,0x3c,0x11,0x88,0x44,0x24,0x13};
    auto* at=ctx.image+rva;
    MEMORY_BASIC_INFORMATION mem{};
    if(!VirtualQuery(at,&mem,sizeof mem) || mem.AllocationBase!=ctx.image ||
       mem.State!=MEM_COMMIT || (mem.Protect&(PAGE_GUARD|PAGE_NOACCESS)) ||
       at+sizeof(expected)>static_cast<unsigned char*>(mem.BaseAddress)+mem.RegionSize ||
       std::memcmp(at,expected,sizeof expected))
        return {S::Pending,L"Waiting for the exact native Pro Bowl ballot loop"};
    resumePoll=reinterpret_cast<std::uintptr_t>(at+6);
    const auto rel=static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&NextPollPosition)-
                reinterpret_cast<std::uintptr_t>(at+5));
    unsigned char patch[]{0xe9,0,0,0,0,0x90};
    std::memcpy(patch+1,&rel,4);
    DWORD old=0,scratch=0;
    if(!VirtualProtect(at,sizeof patch,PAGE_EXECUTE_READWRITE,&old))
        return {S::Failed,L"Pro Bowl ballot page was not writable"};
    std::memcpy(at,patch,sizeof patch);
    const auto flushed=FlushInstructionCache(GetCurrentProcess(),at,sizeof patch);
    const bool okay=flushed && std::memcmp(at,patch,sizeof patch)==0;
    if(!okay) {
        std::memcpy(at,expected,sizeof patch);
        FlushInstructionCache(GetCurrentProcess(),at,sizeof patch);
    }
    if(!VirtualProtect(at,sizeof patch,old,&scratch)){
        std::memcpy(at,expected,sizeof patch);
        FlushInstructionCache(GetCurrentProcess(),at,sizeof patch);
        VirtualProtect(at,sizeof patch,old,&scratch);
        return {S::Failed,L"Could not restore Pro Bowl ballot page protection"};
    }
    if(!okay) return {S::Failed,L"Pro Bowl ballot change failed readback"};
    active=true;
    return {S::Active,L"Native Pro Bowl ballot skips the retired FB position only"};
}
