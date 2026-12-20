// Local-only Owner Mode rollover experiment. No installer profile defines this module.
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include <cstdint>
#include <cstring>
#include <cwchar>

namespace OwnerRevenueTrial {
namespace {
constexpr std::uintptr_t kBase=0x400000;
constexpr std::size_t kSite=0x316794;
constexpr unsigned char before[]={
    0x99,0xf7,0x3d,0x80,0x2f,0xe4,0x00,0x33,0xd2,
    0x85,0xc0,0x0f,0x9c,0xc2,0x4a,0x23,0xd0
};
// EAX is the unsigned cap in dollars. OINM is the same positive divisor
// used by stock. EDX is the quotient passed to the unchanged OWRI setter.
constexpr unsigned char after[]={
    0x31,0xd2,0xf7,0x35,0x80,0x2f,0xe4,0x00,0x89,0xc2,
    0x90,0x90,0x90,0x90,0x90,0x90,0x90
};
static_assert(sizeof before==sizeof after);

bool WithinImage(const void* where,std::size_t length,const void* image) {
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(where,&m,sizeof m)||m.AllocationBase!=image||m.State!=MEM_COMMIT||
        (m.Protect&(PAGE_GUARD|PAGE_NOACCESS))) return false;
    const auto offset=reinterpret_cast<std::uintptr_t>(where)-reinterpret_cast<std::uintptr_t>(m.BaseAddress);
    return offset<=m.RegionSize&&length<=m.RegionSize-offset;
}
}

Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& context) {
    using S=Gameplay::ModuleStatus;
    static bool active=false;
    if(active) return {S::Active};
    if(context.version!=Gameplay::GameVersion::UsPatch6||
       reinterpret_cast<std::uintptr_t>(context.image)!=kBase) return {S::Unsupported};
#ifdef MADDEN_FINANCE_CANDIDATE
    if(!Gameplay::HasFinanceTemplate())return {S::Stock,L"Matching finance template not installed"};
#else
    wchar_t path[MAX_PATH]{};
    const auto n=GetModuleFileNameW(nullptr,path,_countof(path));
    if(!n||n>=_countof(path)) return {S::Failed,L"Game directory unavailable"};
    auto* slash=std::wcsrchr(path,L'\\');
    if(!slash||wcscpy_s(slash+1,_countof(path)-(slash+1-path),L"OwnerRevenueTrial.enabled"))
        return {S::Failed,L"Trial marker path unavailable"};
    const auto attrs=GetFileAttributesW(path);
    if(attrs==INVALID_FILE_ATTRIBUTES||(attrs&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT)))
        return {S::Stock};
#endif

    auto* site=context.image+kSite;
    constexpr unsigned char prior[]={0x8b,0x04,0x24}; // mov eax,[esp]
    constexpr unsigned char next[]={0x52,0x68,0xe8,0xf2,0x85,0x00}; // push edx; push OWRI query
    if(!WithinImage(site-sizeof prior,sizeof prior+sizeof before+sizeof next,context.image)||
       std::memcmp(site-sizeof prior,prior,sizeof prior)||std::memcmp(site,before,sizeof before)||
       std::memcmp(site+sizeof before,next,sizeof next)||
       !WithinImage(context.image+0xa42f80,sizeof(std::uint32_t),context.image))
        return {context.startup?S::Pending:S::Failed,L"Stock owner revenue conversion did not match"};

    DWORD old=0;
    if(!VirtualProtect(site,sizeof after,PAGE_EXECUTE_READWRITE,&old))
        return {S::Failed,L"Owner revenue conversion unchanged"};
    std::memcpy(site,after,sizeof after);
    const auto flushed=FlushInstructionCache(GetCurrentProcess(),site,sizeof after);
    DWORD unused=0;
    const auto restored=VirtualProtect(site,sizeof after,old,&unused);
    active=true;
    if(!flushed||!restored) return {S::Failed,L"Trial write completed but protection/cache check failed"};
    return {S::Active,L"Unsigned shared-revenue conversion only; weekly and annual ledger unchanged"};
}
}
