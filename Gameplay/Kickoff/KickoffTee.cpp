#include "../Runtime/ModuleRegistry.h"
#include <cstring>

static bool ApplyTee(unsigned char* image,unsigned yard) {
    if (yard!=30 && yard!=35) return true;
    auto* site=image+0x433c0;
    MEMORY_BASIC_INFORMATION region{};
    if (!VirtualQuery(site,&region,sizeof region) || region.AllocationBase!=image ||
        region.State!=MEM_COMMIT || (region.Protect & (PAGE_GUARD|PAGE_NOACCESS)) ||
        (region.Protect & 0xff)==PAGE_EXECUTE ||
        reinterpret_cast<ULONG_PTR>(region.BaseAddress)+region.RegionSize < reinterpret_cast<ULONG_PTR>(site)+0x7c) return false;
    const unsigned char original[]={0x83,0xec,0x08,0x8d,0x04,0x24,0x50,0xc7,0x44,0x24,0x04,0,0,0,0,0xc7,0x44,0x24,0x08,0,0,0xa0,0xc1,0xe8,0xb4,0x8a,0,0};
    const unsigned char safety[]={0x83,0xec,0x08,0xc7,0x44,0x24,0x04,0,0,0xf0,0xc1};
    constexpr size_t immByte=21;
    auto* byte=site+immByte;
    if (std::memcmp(site,original,immByte) ||
        std::memcmp(byte+1,original+immByte+1,sizeof original-immByte-1) ||
        std::memcmp(site+0x60,safety,sizeof safety) || (*byte!=0xa0 && *byte!=0x70)) return false;
    const unsigned char requested=yard==35 ? 0x70 : 0xa0; // -15.0f / -20.0f
    if (*byte==requested) return true;
    DWORD old=0;
    if (!VirtualProtect(byte,1,PAGE_EXECUTE_READWRITE,&old)) return false;
    *reinterpret_cast<volatile unsigned char*>(byte)=requested;
    FlushInstructionCache(GetCurrentProcess(),byte,1);
    DWORD ignored=0;
    if (!VirtualProtect(byte,1,old,&ignored)) OutputDebugStringW(L"Gameplay.dll: could not restore kickoff page protection\n");
    return true;
}
namespace Kickoff { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }

Gameplay::ModuleResult Kickoff::Tick(const Gameplay::ModuleContext& ctx) {
    using Gameplay::ModuleStatus;
    if (ctx.version!=Gameplay::GameVersion::UsPatch6)
        return {ModuleStatus::Unsupported,L"requires US Patch 6"};
    static const auto initial=ctx.config.IsValue(L"Kickoff",L"YardLine",L"35")?35u:30u;
    const auto yard=ctx.liveReload?(ctx.config.IsValue(L"Kickoff",L"YardLine",L"35")?35u:30u):initial;
    if (ApplyTee(ctx.image,yard))
        return yard==35?Gameplay::ModuleResult{ModuleStatus::Active,L"35-yard line"}
                       :Gameplay::ModuleResult{ModuleStatus::Stock,L"30-yard line"};
    return ctx.startup?Gameplay::ModuleResult{ModuleStatus::Pending}
                      :Gameplay::ModuleResult{ModuleStatus::Failed,L"could not verify or write the kickoff tee patch"};
}
