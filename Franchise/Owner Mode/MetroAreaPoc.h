#pragma once
// City Information only. Every override requires the original team, stadium,
// and venue CITY row in the current franchise. Stock copy is the fallback.
namespace OwnerMetroArea {
struct Market {int team,stadium,city;const char* venue;const char* display;};
constexpr Market markets[]={
    {3,2,2,"Orchard Park, New York","Buffalo, New York"},
    {7,6,6,"Glendale, Arizona","Phoenix, Arizona"},
    {8,7,7,"Inglewood, California","Los Angeles, California"},
    {11,10,10,"Arlington, Texas","Dallas, Texas"},
    {12,11,11,"Miami Gardens, Florida","Miami, Florida"},
    {15,14,14,"Santa Clara, California","San Francisco, California"},
    {16,15,15,"East Rutherford, New Jersey","New York City, New York"},
    {18,16,15,"East Rutherford, New Jersey","New York City, New York"},
    {22,21,20,"Foxborough, Massachusetts","Boston, Massachusetts"},
    {23,22,21,"Paradise, Nevada","Las Vegas, Nevada"},
    {24,23,22,"Inglewood, California","Los Angeles, California"},
    {26,25,24,"Landover, Maryland","Washington, D.C."},
};
constexpr const Market* Find(int team,int stadium,int city){
    // New franchise saves renumber league IDs from 1..32 to 0..31. The
    // exact stadium, city and venue text still have to match.
    for(const auto& m:markets)if((m.team==team||m.team-1==team)&&m.stadium==stadium&&m.city==city)return &m;
    return nullptr;
}
static_assert(Find(16,15,15) && Find(15,15,15) && Find(18,16,15) && Find(17,16,15) && !Find(16,15,86) &&
              !Find(18,114,15) && !Find(23,25,21) && !Find(1,0,0));
using StadiumQuery=int(__cdecl*)(int,const char*,int*,int);
using CityQuery=int(__cdecl*)(int,const char*,char*,int*,int*,int);
using NativeCopy=char*(__cdecl*)(char*,const char*,unsigned);
StadiumQuery stadiumQuery=nullptr;
CityQuery cityQuery=nullptr;
NativeCopy nativeCopy=nullptr;
thread_local int teamId=-1,stadiumId=-1,cityId=-1;
int __cdecl Stadium(int context,const char* sql,int* out,int team){
    teamId=stadiumId=cityId=-1;
    int rc=stadiumQuery(context,sql,out,team);
    if(!rc&&out){teamId=team;stadiumId=*out;}
    return rc;
}
int __cdecl City(int context,const char* sql,char* name,int* region,int* pop,int city){
    const int rc=cityQuery(context,sql,name,region,pop,city);
    cityId=rc?-1:city;
    return rc;
}
char* __cdecl Copy(char* dest,const char* value,unsigned capacity){
    if(const auto* m=Find(teamId,stadiumId,cityId); m&&value&&strcmp(value,m->venue)==0)
        return nativeCopy(dest,m->display,capacity);
    return nativeCopy(dest,value,capacity);
}
void TryInstall(){
    static bool checked=false;
    if(checked)return;
    wchar_t path[MAX_PATH]{};
    if(!GetModuleFileNameW(nullptr,path,MAX_PATH))return;
    auto slash=wcsrchr(path,L'\\');
    if(!slash||wcscpy_s(slash+1,MAX_PATH-(slash+1-path),L"OwnerMetroArea.poc"))return;
    if(GetFileAttributesW(path)==INVALID_FILE_ATTRIBUTES){checked=true;return;}
    auto* base=reinterpret_cast<BYTE*>(GetModuleHandleW(nullptr));
    if(!base)return;
    const auto* dos=reinterpret_cast<const IMAGE_DOS_HEADER*>(base);
    if(dos->e_magic!=IMAGE_DOS_SIGNATURE)return;
    const auto* pe=reinterpret_cast<const IMAGE_NT_HEADERS32*>(base+dos->e_lfanew);
    if(pe->Signature!=IMAGE_NT_SIGNATURE||pe->OptionalHeader.SizeOfImage<=0x2b5eb0){checked=true;return;}
    struct Patch {DWORD rva,expected;ULONG_PTR hook;};
    const Patch patches[]={
        {0x145b25,0x2b5eb0,reinterpret_cast<ULONG_PTR>(&Stadium)},
        {0x145b74,0x2b5eb0,reinterpret_cast<ULONG_PTR>(&City)},
        {0x145cbc,0x28ead0,reinterpret_cast<ULONG_PTR>(&Copy)},
    };
    DWORD old[_countof(patches)]{};
    for(const auto& p:patches){
        const auto* addr=base+p.rva;
        DWORD delta=0;
        memcpy(&delta,addr+1,4);
        if(addr[0]!=0xe8||p.rva+5+delta!=p.expected)return;
    }
    checked=true;
    unsigned unlocked=0;
    for(const auto& p:patches){
        if(!VirtualProtect(base+p.rva,5,PAGE_EXECUTE_READWRITE,&old[unlocked]))break;
        ++unlocked;
    }
    if(unlocked==_countof(patches)){
        stadiumQuery=reinterpret_cast<StadiumQuery>(base+0x2b5eb0);
        cityQuery=reinterpret_cast<CityQuery>(base+0x2b5eb0);
        nativeCopy=reinterpret_cast<NativeCopy>(base+0x28ead0);
        for(const auto& p:patches){
            auto* call=base+p.rva;
            DWORD delta=static_cast<DWORD>(p.hook-reinterpret_cast<ULONG_PTR>(call+5));
            memcpy(call+1,&delta,4);
            FlushInstructionCache(GetCurrentProcess(),call,5);
        }
        Log("Owner Metro Area POC: original home market substitutions active");
    }
    while(unlocked){
        --unlocked;
        DWORD unused=0;
        VirtualProtect(base+patches[unlocked].rva,5,old[unlocked],&unused);
    }
}
}
