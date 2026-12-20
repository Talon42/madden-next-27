// Local VetAll replay only. No shipping profile defines this candidate.
#include "../../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../../Gameplay/Runtime/Diagnostics.h"
#include "QbAskCurve.h"
#ifdef MADDEN_VET_ALL_CURVE_TRIAL
#include "VetAllCurve.h"
#endif
#include <cstdint>
#include <cstring>
#include <cwchar>

namespace QbAskCurveTrial {
namespace {
constexpr std::uintptr_t kImage=0x400000, kSite=0x3051dd;
constexpr unsigned char prefix[]={0xdd,0xd8,0x8b,0x5c,0x24,0x10,0x8b,0xc8,0x03,0xcf};
constexpr unsigned char original[]={
    0x0f,0xaf,0xb4,0x24,0xdc,0,0,0,0x0f,0xaf,0x8c,0x24,0xd8,0,0,0};
constexpr unsigned char suffix[]={0x83,0xc6,0x32,0xb8,0x1f,0x85,0xeb,0x51,0xf7,0xe6,0x83,0xc1};
constexpr unsigned char entry[]={0x81,0xec,0xb0,0,0,0,0x8b,0x84,0x24,0xbc,0,0,0,0x53,0x55,0x56};
void* resume=nullptr;
volatile LONG seen=0;
#ifdef MADDEN_VET_ALL_CURVE_TRIAL
volatile LONG scopes=0;
#endif

bool WithinImage(const void* ptr,std::size_t len,const void* image) {
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(ptr,&m,sizeof m) || m.AllocationBase!=image || m.State!=MEM_COMMIT ||
       (m.Protect&(PAGE_NOACCESS|PAGE_GUARD))) return false;
    const auto off=reinterpret_cast<std::uintptr_t>(ptr)-reinterpret_cast<std::uintptr_t>(m.BaseAddress);
    return off<=m.RegionSize&&len<=m.RegionSize-off;
}

__declspec(noinline) std::uint32_t __cdecl PatchBase(
    const std::uint32_t* sp,std::uint32_t stockBase,std::uint32_t stockBonus) {
    const auto position=sp[0xcc/4], rating=sp[0xd0/4], experience=sp[0xd4/4];
#ifdef MADDEN_VET_ALL_CURVE_TRIAL
    if(position>=21 || rating<=80 || rating>=99 || experience<2) return stockBase;
#else
    if(position!=0 || rating<=80 || rating>=99 || experience<2) return stockBase;
#endif
    const auto caller=sp[0xc0/4];
    switch(caller) {
        case 0x64b19e: case 0x72b027: case 0x72f1fc:
        case 0x73351f: case 0x74d418: case 0x74d5d6: break;
        default:return stockBase; // Also excludes the known generic one-year 0x74d0f8 probe.
    }
    const auto anchor=[sp](unsigned i){return sp[0x48/4+i]+sp[0x20/4+i];};
    const QbAskCurve::Input in{position,rating,experience,sp[0x10/4],
            anchor(5),anchor(6),anchor(7),stockBase,stockBonus,sp[0x18/4]};
#ifdef MADDEN_VET_ALL_CURVE_TRIAL
    const auto out=VetAllCurve::Adjust(in);
    if(in.ceiling==10112 && in.status==0) {
        const auto group=VetAllCurve::PickGroup(in);
        const LONG bit=static_cast<LONG>(1UL<<position);
        if(!(InterlockedOr(&scopes,bit)&bit)) {
            wchar_t line[180]{};
            if(swprintf_s(line,L"vet-all-scope: PPOS %u group %u OVR %u anchors %u/%u/%u (17 = rejected)",
                          position,group,rating,in.row5,in.row6,in.row7)>0) Gameplay::Log(line);
        }
        if(out!=stockBase && !(InterlockedOr(&seen,bit)&bit)) {
            wchar_t line[176]{};
            if(swprintf_s(line,L"vet-all-curve-test: PPOS %u group %u OVR %u base %u -> %u bonus unchanged %u",
                          position,group,rating,stockBase,out,stockBonus)>0) Gameplay::Log(line);
        }
    }
#else
    const auto out=QbAskCurve::Adjust(in);
    if (out!=stockBase) {
        const LONG bit=static_cast<LONG>(1UL<<(rating-81));
        if(!(InterlockedOr(&seen,bit)&bit)) {
            wchar_t line[160]{};
            if(swprintf_s(line,L"qb-curve-test: OVR %u base %u -> %u bonus unchanged %u (native units)",
                          rating,stockBase,out,stockBonus)>0) Gameplay::Log(line);
        }
    }
#endif
    return out;
}

// Preserve machine state at the verified native seam, replace ESI only,
// replay both displaced multipliers and then continue the original routine.
__declspec(naked) void CurveThunk() {
    __asm {
        pushfd
        pushad
        lea eax,[esp+36]
        mov edx,[esp+24]
        mov ecx,[esp+4]
        push edx
        push ecx
        push eax
        call PatchBase
        add esp,12
        mov [esp+4],eax
        popad
        popfd
        imul esi,dword ptr [esp+0dch]
        imul ecx,dword ptr [esp+0d8h]
        jmp dword ptr [resume]
    }
}
}

Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& context) {
    using S=Gameplay::ModuleStatus;
    static bool active=false;
    if(active) return {S::Active};
    if(context.version!=Gameplay::GameVersion::UsPatch6 ||
       reinterpret_cast<std::uintptr_t>(context.image)!=kImage)
        return {S::Unsupported};
    auto* site=context.image+kSite;
    auto* start=context.image+0x305030;
    if(!WithinImage(start,sizeof entry,context.image) ||
       !WithinImage(site-sizeof prefix,sizeof prefix+sizeof original+sizeof suffix,context.image) ||
       std::memcmp(start,entry,sizeof entry) ||
       std::memcmp(site-sizeof prefix,prefix,sizeof prefix) ||
       std::memcmp(site,original,sizeof original) ||
       std::memcmp(site+sizeof original,suffix,sizeof suffix))
        return {context.startup?S::Pending:S::Failed,L"Stock QB salary signature not verified"};
    resume=site+sizeof original;
    unsigned char replacement[sizeof original];
    std::memset(replacement,0x90,sizeof replacement);
    replacement[0]=0xe9;
    const auto rel=static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&CurveThunk)-
                   reinterpret_cast<std::uintptr_t>(site+5));
    std::memcpy(replacement+1,&rel,sizeof rel);
    DWORD old=0, unused=0;
    if(!VirtualProtect(site,sizeof original,PAGE_EXECUTE_READWRITE,&old))
        return {S::Failed,L"QB salary curve unchanged"};
    std::memcpy(site,replacement,sizeof replacement);
    const auto flushed=FlushInstructionCache(GetCurrentProcess(),site,sizeof replacement);
    if(!flushed) {
        std::memcpy(site,original,sizeof original);
        FlushInstructionCache(GetCurrentProcess(),site,sizeof original);
    }
    const auto restored=VirtualProtect(site,sizeof original,old,&unused);
    active=flushed!=FALSE;
    if(!flushed||!restored) return {S::Failed,L"QB salary patch cache/protection check failed"};
#ifdef MADDEN_VET_ALL_CURVE_TRIAL
    return {S::Active,L"17 position groups at 100%; VetAll fixture only"};
#else
    return {S::Active,L"VetAll fixture only; bonus and native contract decisions unchanged"};
#endif
}
}
