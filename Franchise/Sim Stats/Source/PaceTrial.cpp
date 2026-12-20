#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstring>
#include "PacePatch.h"
#include "../../../Gameplay/Runtime/ModuleRegistry.h"

namespace SimPaceTrial {
namespace {
bool Match(unsigned char* image,const void* address,const void* expected,std::size_t size) {
    MEMORY_BASIC_INFORMATION mbi{};
    if(!VirtualQuery(address,&mbi,sizeof mbi)||mbi.AllocationBase!=image||
       mbi.State!=MEM_COMMIT||(mbi.Protect&(PAGE_NOACCESS|PAGE_GUARD)))return false;
    auto offset=reinterpret_cast<std::uintptr_t>(address)-reinterpret_cast<std::uintptr_t>(mbi.BaseAddress);
    return size<=mbi.RegionSize && offset<=mbi.RegionSize-size && !std::memcmp(address,expected,size);
}
}
Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& ctx) {
    using S=Gameplay::ModuleStatus;
    static bool active=false;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6)return {S::Unsupported};
    if(active)return {S::Active};
    if(!ctx.startup)return {S::Failed,L"Quick-sim pace trial requires startup"};
    auto* target=ctx.image+SimPace::ClockRva;
    if(!Match(ctx.image,target,SimPace::Stock.data(),SimPace::Stock.size())||
       !Match(ctx.image,ctx.image+SimPace::CallRva,SimPace::Caller.data(),SimPace::Caller.size()))
        return {S::Pending,L"Waiting for native quick-sim clock signature"};
    constexpr auto trial=SimPace::Candidate();
    static_assert(SimPace::SupportedCenter(SimPace::TrialCenter)&&SimPace::SupportedDrawLimit(SimPace::TrialDrawLimit));
    DWORD old=0;
    if(!VirtualProtect(target,trial.size(),PAGE_EXECUTE_READWRITE,&old))
        return {S::Failed,L"Quick-sim clock page was not writable"};
    // The original full instruction block was verified; preserve every byte
    // except the six one-byte immediate operands. Never apply after startup.
    for(auto i:SimPace::Centers)target[i]=trial[i];
    for(auto i:SimPace::DrawLimits)target[i]=trial[i];
    bool ok=!std::memcmp(target,trial.data(),trial.size()) &&
        FlushInstructionCache(GetCurrentProcess(),target,trial.size());
    if(!ok) {
        for(auto i:SimPace::Centers)target[i]=SimPace::Stock[i];
        for(auto i:SimPace::DrawLimits)target[i]=SimPace::Stock[i];
        FlushInstructionCache(GetCurrentProcess(),target,trial.size());
    }
    DWORD ignored=0;
    if(!VirtualProtect(target,trial.size(),old,&ignored)) {
        // Restore bytes before reporting a failure; first transition made the page writable.
        for(auto i:SimPace::Centers)target[i]=SimPace::Stock[i];
        for(auto i:SimPace::DrawLimits)target[i]=SimPace::Stock[i];
        FlushInstructionCache(GetCurrentProcess(),target,trial.size());
        VirtualProtect(target,trial.size(),old,&ignored);
        return {S::Failed,L"Quick-sim clock page protection restore failed"};
    }
    if(!ok)return {S::Failed,L"Quick-sim clock readback failed"};
    active=true;
    return {S::Active,L"Quick-sim jitter center 6; draw 0..10 gives mean +1 second (test only)"};
}
}
