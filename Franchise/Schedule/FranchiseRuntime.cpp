// Candidate integrated into Gameplay.dll; never loads the diagnostic wrapper.
#define WIN32_LEAN_AND_MEAN
#include "../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../Gameplay/Runtime/Diagnostics.h"
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <share.h>
#include <string>
#include "BroadcastPlan.h"

namespace {
const unsigned char* engine=nullptr;
std::wstring root;
FILE* queryLog=nullptr;
using RunQuery=int (__cdecl*)(void*,const char*,...);
RunQuery runQuery=nullptr;
bool Readable(const void* p, std::size_t bytes, const void* base) {
    MEMORY_BASIC_INFORMATION m{};
    if (!VirtualQuery(p, &m, sizeof m) || m.State != MEM_COMMIT || m.AllocationBase != base
        || (m.Protect & (PAGE_NOACCESS | PAGE_GUARD))) return false;
    const auto addr = reinterpret_cast<std::uintptr_t>(p);
    const auto start = reinterpret_cast<std::uintptr_t>(m.BaseAddress);
    return addr >= start && bytes <= m.RegionSize && addr - start <= m.RegionSize - bytes;
}
bool RedirectObserver(const unsigned char* base,unsigned call,void* observer,unsigned queryEntry=0x2b5eb0) {
    const auto* addr=base+call;
    if (!Readable(addr,5,base) || addr[0]!=0xe8) return false;
    std::int32_t original{};
    std::memcpy(&original,addr+1,4);
    if (static_cast<std::int64_t>(call)+5+original != queryEntry) return false;
    auto* field=const_cast<unsigned char*>(addr+1);
    DWORD old=0;
    if (!VirtualProtect(field,4,PAGE_EXECUTE_READWRITE,&old)) return false;
    const auto delta=static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(observer)-
        reinterpret_cast<std::uintptr_t>(addr+5));
    std::memcpy(field,&delta,4);
    FlushInstructionCache(GetCurrentProcess(),addr,5);
    DWORD ignored=0;
    VirtualProtect(field,4,old,&ignored);
    return true;
}

#include "SchedulePrototype.inl"
#include "FullbackMinimumProbe.inl"
}



namespace Franchise {
Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& context) {
    using Gameplay::ModuleStatus;
    if (context.version!=Gameplay::GameVersion::UsPatch6)
        return {ModuleStatus::Unsupported};
    static bool active=false;
    if(active) return {ModuleStatus::Active};
    wchar_t path[MAX_PATH]{};
    const auto n=GetModuleFileNameW(nullptr,path,MAX_PATH);
    if(!n || n>=MAX_PATH) return {ModuleStatus::Failed,L"Game directory unavailable"};
    root=path;
    root.resize(root.find_last_of(L"\\/")+1);
    const auto marker=GetFileAttributesW((root+L"Franchise2026.enabled").c_str());
    if(marker==INVALID_FILE_ATTRIBUTES || (marker&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT)))
        return {ModuleStatus::Stock};
    const auto* base=context.image;
    constexpr unsigned char caller[]={0x68,0xc0,0x09,0x87,0,0x57,0xe8,0xd1,0xfa,0xf6,0xff,0x83,0xc4,0x30};
    if (!Readable(base+0x3463d4,sizeof caller,base) ||
        std::memcmp(base+0x3463d4,caller,sizeof caller) ||
        !Readable(base+0x2b5eb0,32,base))
        return {context.startup ? ModuleStatus::Pending : ModuleStatus::Failed,L"Native schedule code unavailable"};
    queryLog=_wfsopen((root+L"FranchiseSchedule.log").c_str(),L"w",_SH_DENYNO);
    if(!queryLog) return {ModuleStatus::Failed,L"Cannot open franchise status log"};
    engine=base;
    runQuery=reinterpret_cast<RunQuery>(base+0x2b5eb0);
    const bool schedule=InstallSchedulePrototype(base);
    const bool fullback=InstallFullbackMinimumProbe(base);
    if(!schedule || !fullback) return {ModuleStatus::Failed,L"Franchise hook mismatch; see FranchiseSchedule.log"};
    active=true;
    return {ModuleStatus::Active,L"Franchise candidate initialized; see FranchiseSchedule.log"};
}
}
