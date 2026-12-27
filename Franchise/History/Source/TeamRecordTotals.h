#pragma once
// Team Records update only. Native TSGA/TSSE totals remain untouched elsewhere.
#include <windows.h>
#include <cstdint>
#include <cstring>
namespace TeamRecordTotals {
namespace {
constexpr unsigned GameQuery=0x475d80,SeasonQuery=0x475e78;
constexpr unsigned GameField=0x475dac,SeasonField=0x475ec8;
constexpr unsigned AllowedMax=0x354c8e,AllowedMin=0x354fe8;
constexpr char gameSql[]="select 'post' into \x82 and 'rost' into \x82 and 'yTst' into \x82 from 'AGST' where 'DIGT' == \x82\n";
constexpr char seasonSql[]="select 'post' into \x85 and 'pdst' into \x85 and 'rost' into \x85 and 'ydst' into \x85 and 'yTst' into \x85 from 'ESST' where 'DIGT' == \x85\n";
constexpr unsigned char maxContext[]={0x8b,0x44,0x24,0x0c,0x8b,0x7c,0x24,0x10,0x6a,0x03,0x50,0x8b,0xe8,0x8d};
constexpr unsigned char minContext[]={0x8b,0x44,0x24,0x0c,0x8b,0x7c,0x24,0x10,0x6a,0x0d,0x50,0x8d,0x4c,0x24};
std::uintptr_t maxContinue{},minContinue{};
__declspec(naked) void LoadAllowedMax(){
    __asm {
        mov edi,[esp+0x20]
        add edi,[esp+0x28]
        push 3
        jmp dword ptr [maxContinue]
    }
}
__declspec(naked) void LoadAllowedMin(){
    __asm {
        mov edi,[esp+0x20]
        add edi,[esp+0x28]
        push 0x0d
        jmp dword ptr [minContinue]
    }
}
bool Readable(const unsigned char* image,unsigned offset,size_t count){
    MEMORY_BASIC_INFORMATION m{};const auto* p=image+offset;
    if(!VirtualQuery(p,&m,sizeof m)||m.AllocationBase!=image||m.State!=MEM_COMMIT||(m.Protect&(PAGE_GUARD|PAGE_NOACCESS)))return false;
    auto delta=reinterpret_cast<std::uintptr_t>(p)-reinterpret_cast<std::uintptr_t>(m.BaseAddress);
    return delta<=m.RegionSize && count<=m.RegionSize-delta;
}
bool Verify(const unsigned char* image){
    return Readable(image,GameQuery,sizeof gameSql)&&Readable(image,SeasonQuery,sizeof seasonSql)&&
        Readable(image,AllowedMax-4,sizeof maxContext)&&Readable(image,AllowedMin-4,sizeof minContext)&&
        !std::memcmp(image+GameQuery,gameSql,sizeof gameSql)&&!std::memcmp(image+SeasonQuery,seasonSql,sizeof seasonSql)&&
        !std::memcmp(image+AllowedMax-4,maxContext,sizeof maxContext)&&!std::memcmp(image+AllowedMin-4,minContext,sizeof minContext);
}
void Jump(unsigned char* p,const void* target){
    p[0]=0xe9;const auto rel=static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(target)-reinterpret_cast<std::uintptr_t>(p+5));
    std::memcpy(p+1,&rel,4);p[5]=0x90;
}
}
inline bool Apply(unsigned char* image){
    // Both sites in one 4KiB text page, both SQL literals in one rdata page.
    // Check all original signatures before opening either page. No partial writes.
    if(!Verify(image))return false;
    SYSTEM_INFO si{};GetSystemInfo(&si);if(si.dwPageSize!=4096)return false;
    auto* code=image+(AllowedMax&~0xfffu);auto* data=image+(GameField&~0xfffu);
    DWORD codeOld=0,dataOld=0,ignored=0;
    if(!VirtualProtect(code,4096,PAGE_EXECUTE_READWRITE,&codeOld))return false;
    if(!VirtualProtect(data,4096,PAGE_READWRITE,&dataOld)){
        VirtualProtect(code,4096,codeOld,&ignored);return false;
    }
    maxContinue=reinterpret_cast<std::uintptr_t>(image+AllowedMax+6);
    minContinue=reinterpret_cast<std::uintptr_t>(image+AllowedMin+6);
    // tsoy = net pass + rush, exact existing native data (signed16).
    std::memcpy(image+GameField,"yost",4);std::memcpy(image+SeasonField,"yost",4);
    Jump(image+AllowedMax,reinterpret_cast<void*>(&LoadAllowedMax));
    Jump(image+AllowedMin,reinterpret_cast<void*>(&LoadAllowedMin));
    FlushInstructionCache(GetCurrentProcess(),code,4096);
    const BOOL a=VirtualProtect(data,4096,dataOld,&ignored),b=VirtualProtect(code,4096,codeOld,&ignored);
    return a&&b;
}
}
