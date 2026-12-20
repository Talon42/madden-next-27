#include "BootCalls.h"
#include "../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../Gameplay/Runtime/InstalledFeatures.h"
#include "../../Gameplay/Runtime/Diagnostics.h"
#include <cwchar>
#include <cstdint>

Gameplay::ModuleResult StartupVideosTick(const Gameplay::ModuleContext& ctx) {
    using Gameplay::ModuleStatus;
    using namespace StartupVideos;
    static bool applied=false;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6) return {ModuleStatus::Unsupported};
    if(applied) return {ModuleStatus::Active};
    if(!Gameplay::FeatureInstalled(Gameplay::InstalledFeature::SkipVideos,L"SkipStartupVideos.enabled"))
        return {ModuleStatus::Stock};
    auto* text=ctx.image+First;
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(text,&m,sizeof m)||m.State!=MEM_COMMIT||m.AllocationBase!=ctx.image||
       (m.Protect&(PAGE_GUARD|PAGE_NOACCESS))||m.RegionSize<Span||
       reinterpret_cast<std::uintptr_t>(text)-reinterpret_cast<std::uintptr_t>(m.BaseAddress)>m.RegionSize-Span)
        return {ctx.startup?ModuleStatus::Pending:ModuleStatus::Failed,L"Startup routine unavailable"};
    if(!Matches(text)) return {ctx.startup?ModuleStatus::Pending:ModuleStatus::Failed,L"Startup routine signature differs"};
    DWORD prev=0;
    if(!VirtualProtect(text,Span,PAGE_EXECUTE_READWRITE,&prev))
        return {ModuleStatus::Failed,L"Startup routine is not writable"};
    applied=SkipCalls(text);
    if(applied) FlushInstructionCache(GetCurrentProcess(),text,Span);
    DWORD unused=0;
    if(!VirtualProtect(text,Span,prev,&unused))
        Gameplay::Log(L"Startup videos: could not restore page protection.");
    return applied ? Gameplay::ModuleResult{ModuleStatus::Active,L"Only the two startup movie calls were skipped"}
                   : Gameplay::ModuleResult{ModuleStatus::Failed,L"Startup routine changed before patching"};
}
