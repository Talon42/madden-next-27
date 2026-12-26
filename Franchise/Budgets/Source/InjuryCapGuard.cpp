// Patch 6: prevent the CPU cap-relief scan crediting players no longer on its club.
// Do not change the native IR exemption or the shared contract quote calculator.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <detours.h>
#include <cstdint>
#include <cstring>
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../Gameplay/Runtime/InstalledFeatures.h"
#include "../../../Gameplay/Runtime/Diagnostics.h"

namespace InjuryCapGuard {
namespace {
using Query=int (__cdecl*)(void*,const char*,...);
using PlaceIR=int (__cdecl*)(unsigned,unsigned);
Query query=nullptr;
PlaceIR placeIR=nullptr;
void* appendNative=nullptr;
const void* fetchNext=nullptr;
constexpr unsigned invalid=0x7fff, rejected=0x1c;
constexpr char member[]="select 'DIGT' into \x85 from 'YALP' where ('DIGP' = \x85)\n";

// This is a read only, single-row query, just like the preceding native PCSA
// read while the INJY cursor is open. Never credit an unverified candidate.
bool Member(unsigned club,unsigned id) {
    if(!query||club>=32||id>=invalid)return false;
    unsigned actual=invalid;
    int rc=-1;
    __try {rc=query(nullptr,member,&actual,id);}
    __except(EXCEPTION_EXECUTE_HANDLER) {return false;}
#ifndef MADDEN_IR_CAP_GUARD_TEST
    if(!rc&&actual!=club)
        Gameplay::LogFormat(L"injury-cap-guard","Rejected stale IR candidate: team=%u player=%u actual=%u",club,id,actual);
#endif
    return !rc&&actual==club;
}
int __cdecl Skip(unsigned club,unsigned id) {return Member(club,id)?0:1;}

// Native caller checks nonzero before applying budget relief. Returning zero
// for a rejected record would allow the planner to count phantom savings.
int __cdecl Commit(unsigned id,unsigned club) {
    return Member(club,id)?placeIR(id,club):static_cast<int>(rejected);
}

// 6EA34D: ESP+24h is fetched PGID, ESP+8E0h is original requesting club.
// Both paths preserve all GPRs and flags. Skip before incrementing SI or
// appending salary/injury arrays; resume the original cursor's next fetch.
__declspec(naked) void BeforeAppend() {
    __asm {
        pushfd
        pushad
        mov eax,[esp+48h]
        mov edx,[esp+904h]
        push eax
        push edx
        call Skip
        add esp,8
        test eax,eax
        jnz stale
        popad
        popfd
        jmp dword ptr [appendNative]
    stale:
        popad
        popfd
        jmp dword ptr [fetchNext]
    }
}
#ifndef MADDEN_IR_CAP_GUARD_TEST
bool Match(const unsigned char* image,unsigned rva,const unsigned char* sig,size_t n) {
    const auto* a=image+rva;
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(a,&m,sizeof m)||m.State!=MEM_COMMIT||m.AllocationBase!=image||
       (m.Protect&(PAGE_GUARD|PAGE_NOACCESS)))return false;
    const auto d=reinterpret_cast<std::uintptr_t>(a)-reinterpret_cast<std::uintptr_t>(m.BaseAddress);
    return n<=m.RegionSize&&d<=m.RegionSize-n&&!std::memcmp(a,sig,n);
}
#endif
}
#ifndef MADDEN_IR_CAP_GUARD_TEST
Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& c) {
    using Gameplay::ModuleStatus;
    static bool installed=false;
    if(installed)return {ModuleStatus::Active};
    if(c.version!=Gameplay::GameVersion::UsPatch6||reinterpret_cast<std::uintptr_t>(c.image)!=0x400000)
        return {ModuleStatus::Unsupported};
    if(!Gameplay::FeatureInstalled(Gameplay::InstalledFeature::Franchise,L"Franchise2026.enabled"))
        return {ModuleStatus::Stock};
    constexpr unsigned char entry[]={0x81,0xec,0xcc,0x08,0,0,0xa1,0,0x61,0x8e,0,0x53,0x55,0x56};
    constexpr unsigned char append[]={0x8b,0x4c,0x24,0x24,0x8a,0x54,0x24,0x13,0x0f,0xb7,0xc6};
    constexpr unsigned char next[]={0x8d,0x44,0x24,0x13,0x50,0x8d,0x4c,0x24,0x28,0x51,0x8d,0x54,0x24,0x38};
    constexpr unsigned char ir[]={0x83,0xec,0x38,0x53,0x56,0x57,0x8b,0x7c,0x24,0x48};
    constexpr unsigned char db[]={0xa1,0,0xa6,0xe1,0,0x8b,0x15,0x04,0xa6,0xe1,0,0x83,0xec,0x0c};
    if(!Match(c.image,0x2ea210,entry,sizeof entry)||!Match(c.image,0x2ea34d,append,sizeof append)||
       !Match(c.image,0x2ea2e4,next,sizeof next)||!Match(c.image,0x3531a0,ir,sizeof ir)||
       !Match(c.image,0x2b5eb0,db,sizeof db))
        return {c.startup?ModuleStatus::Pending:ModuleStatus::Failed,L"Awaiting verified injury cap code"};
    query=reinterpret_cast<Query>(c.image+0x2b5eb0);
    appendNative=c.image+0x2ea34d;
    fetchNext=c.image+0x2ea2e4;
    placeIR=reinterpret_cast<PlaceIR>(c.image+0x3531a0);
    if(DetourTransactionBegin()!=NO_ERROR)return {ModuleStatus::Failed,L"IR cap guard transaction failed"};
    if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR||
       DetourAttach(&appendNative,reinterpret_cast<void*>(&BeforeAppend))!=NO_ERROR||
       DetourAttach(reinterpret_cast<void**>(&placeIR),reinterpret_cast<void*>(&Commit))!=NO_ERROR) {
        DetourTransactionAbort();
        return {ModuleStatus::Failed,L"IR cap guard attachment rejected"};
    }
    if(DetourTransactionCommit()!=NO_ERROR)return {ModuleStatus::Failed,L"IR cap guard transaction failed"};
    installed=true;
    return {ModuleStatus::Active,L"IR cap relief requires current roster membership"};
}
#endif
}
