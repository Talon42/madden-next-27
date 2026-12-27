#pragma once
// Isolated, startup-only game-native league record corrections. No other stat or display path.
#include "LeagueRecordRatesPlan.h"
#include <windows.h>
namespace LeagueRecordRates {
enum class Result { NotReady, Applied, RolledBack, UnsafeFailure };
namespace Detail {
constexpr unsigned Pages[]={0x354000,0x4d7000,0x4d8000};
inline bool Readable(const unsigned char* image,unsigned rva,std::size_t length){
    MEMORY_BASIC_INFORMATION m{};const auto*p=image+rva;
    if(!VirtualQuery(p,&m,sizeof m)||m.AllocationBase!=image||m.State!=MEM_COMMIT||(m.Protect&(PAGE_GUARD|PAGE_NOACCESS)))return false;
    const auto delta=reinterpret_cast<std::uintptr_t>(p)-reinterpret_cast<std::uintptr_t>(m.BaseAddress);
    return delta<=m.RegionSize&&length<=m.RegionSize-delta;
}
}
// Never invoke during a franchise session or live reload. Caller must use native startup window.
// UnsafeFailure must halt candidate acceptance; no implicit retry after protection restoration failure.
inline Result Apply(unsigned char* image,bool startup){
    if(!startup||!image||image!=reinterpret_cast<unsigned char*>(GetModuleHandleW(nullptr)))return Result::NotReady;
    SYSTEM_INFO si{};GetSystemInfo(&si);if(si.dwPageSize!=4096)return Result::NotReady;
    for(const auto&e:Edits)if(!Detail::Readable(image,e.rva,e.length))return Result::NotReady;
    if(Matches(image,true))return Result::Applied;
    if(!Matches(image,false))return Result::NotReady;
    DWORD old[3]{},discard=0;unsigned opened=0;
    for(unsigned i=0;i<3;++i){
        if(!VirtualProtect(image+Detail::Pages[i],4096,i==0?PAGE_EXECUTE_READWRITE:PAGE_READWRITE,&old[i]))break;
        ++opened;
    }
    if(opened!=3){
        bool ok=true;while(opened){--opened;if(!VirtualProtect(image+Detail::Pages[opened],4096,old[opened],&discard))ok=false;}
        return ok?Result::RolledBack:Result::UnsafeFailure;
    }
    Copy(image,true);
    const bool flushed=FlushInstructionCache(GetCurrentProcess(),image+Detail::Pages[0],4096)!=0;
    const bool installed=flushed&&Matches(image,true);
    if(!installed){Copy(image,false);}
    const bool revertedCode=installed||FlushInstructionCache(GetCurrentProcess(),image+Detail::Pages[0],4096)!=0;
    bool restored=true;for(unsigned i=0;i<3;++i)if(!VirtualProtect(image+Detail::Pages[i],4096,old[i],&discard))restored=false;
    if(restored)return installed?Result::Applied:((revertedCode&&Matches(image,false))?Result::RolledBack:Result::UnsafeFailure);
    // Any protection restore failure: try fully paired rollback; never report installed.
    opened=0;for(unsigned i=0;i<3;++i){if(!VirtualProtect(image+Detail::Pages[i],4096,i==0?PAGE_EXECUTE_READWRITE:PAGE_READWRITE,&discard))break;++opened;}
    bool rollback=false;if(opened==3){Copy(image,false);rollback=Matches(image,false)&&FlushInstructionCache(GetCurrentProcess(),image+Detail::Pages[0],4096)!=0;}
    restored=true;for(unsigned i=0;i<3;++i)if(!VirtualProtect(image+Detail::Pages[i],4096,old[i],&discard))restored=false;
    return rollback&&restored?Result::RolledBack:Result::UnsafeFailure;
}
}
