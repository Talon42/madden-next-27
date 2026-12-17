#pragma once
// Opt-in Stadium Information fallback repair. Uses only the live TEAM table.
// Recreates an invalid native selector cursor locally, without replacing shared menu state.
namespace OwnerStadiumTrace {
using Fetch=int(__cdecl*)(int,const char*,const void*,int*);
using Query=int(__cdecl*)(int,const char*,int*,int);
Fetch fetch=nullptr;
Query query=nullptr;
struct Cursor {DWORD handle;WORD row,reserved;int position,flags;};
static_assert(sizeof(Cursor)==16 && offsetof(Cursor,row)==4);
using Declare=int(__cdecl*)(void*,const char*,Cursor*,int,int);
using Close=void(__cdecl*)(Cursor*);
Declare declareCursor=nullptr;
Close closeCursor=nullptr;
const char* sortedTeamsSql=nullptr;
bool IsRetryable(int rc,int index){return rc==17&&index>=0&&index<32;}
struct Pick {int slot,team,fetchResult,stadium,queryResult;};
thread_local Pick current{};
int __cdecl ReadSelection(int ctx,const char* sql,const void* binding,int* result){
    int index=-1;
    if(binding){WORD v=0;memcpy(&v,static_cast<const BYTE*>(binding)+4,2);index=v;}
    const int rc=fetch(ctx,sql,binding,result);
    current={index,result?*result:-1,rc,-1,-1};
    if(!result||!IsRetryable(rc,index))return rc;
    // Same native declaration, ordering, and row selected by the Owner menu.
    Cursor local={0,0,0,-1,0};
    DWORD metadata[3]{};
    const int opened=declareCursor(metadata,sortedTeamsSql,&local,0,0x3f0);
    int team=-1,second=-1;
    const unsigned count=metadata[0]&0xffffu;
    if(opened==0&&local.handle&&static_cast<unsigned>(index)<count){
        local.row=static_cast<WORD>(index);
        second=fetch(ctx,sql,&local,&team);
    }
    if(local.handle)closeCursor(&local);
    if(second==0&&team>=0&&team<=0x3f0){
        *result=team;
        current.team=team;
        Log("Stadium Information: rebuilt temporary selector row=%d team=%d",index,team);
        return 0;
    }
    Log("Stadium Information: local selector still unavailable row=%d open=%d rows=%u fetch=%d",index,opened,count,second);
    return rc;
}
int __cdecl ReadStadium(int ctx,const char* sql,int* result,int team){
    const int rc=query(ctx,sql,result,team);
    current.stadium=result?*result:-1;
    current.queryResult=rc;
    static Pick last={-1,-1,-1,-1,-1};
    if(memcmp(&current,&last,sizeof current)!=0){
        Log("Stadium Information: selector=%d fetch=%d team=%d actualTeamArg=%d venue=%d status=%d",
            current.slot,current.fetchResult,current.team,team,current.stadium,current.queryResult);
        last=current;
    }
    return rc;
}
void TryInstall(){
    static bool checked=false;
    if(checked)return;
    wchar_t path[MAX_PATH]{};
    if(!GetModuleFileNameW(nullptr,path,MAX_PATH))return;
    auto slash=wcsrchr(path,L'\\');
    if(!slash||wcscpy_s(slash+1,MAX_PATH-(slash+1-path),L"OwnerStadiumTrace.poc"))return;
    if(GetFileAttributesW(path)==INVALID_FILE_ATTRIBUTES){checked=true;return;}
    auto* base=reinterpret_cast<BYTE*>(GetModuleHandleW(nullptr));
    if(!base)return;
    const auto* dos=reinterpret_cast<const IMAGE_DOS_HEADER*>(base);
    if(dos->e_magic!=IMAGE_DOS_SIGNATURE)return;
    const auto* pe=reinterpret_cast<const IMAGE_NT_HEADERS32*>(base+dos->e_lfanew);
    constexpr DWORD native=0x2b5eb0;
    if(pe->Signature!=IMAGE_NT_SIGNATURE||pe->OptionalHeader.SizeOfImage<=0x416700){checked=true;return;}
    constexpr char verifySql[]="declare \x8a cursor for select * from 'MAET' where 'DIGT' >= \x85 and 'DIGT' <= \x85 order by 'DROT' asc\n";
    if(memcmp(base+0x416698,verifySql,sizeof verifySql))return;
    const DWORD sites[]={0x1458cc,0x1458ed};
    const ULONG_PTR hooks[]={reinterpret_cast<ULONG_PTR>(&ReadSelection),reinterpret_cast<ULONG_PTR>(&ReadStadium)};
    for(auto rva:sites){
        const auto* addr=base+rva;
        DWORD delta=0;
        memcpy(&delta,addr+1,4);
        if(addr[0]!=0xe8||rva+5+delta!=native)return;
    }
    checked=true;
    DWORD protect[_countof(sites)]{};
    unsigned opened=0;
    for(auto rva:sites){
        if(!VirtualProtect(base+rva,5,PAGE_EXECUTE_READWRITE,&protect[opened]))break;
        ++opened;
    }
    if(opened==_countof(sites)){
        fetch=reinterpret_cast<Fetch>(base+native);query=reinterpret_cast<Query>(base+native);
        declareCursor=reinterpret_cast<Declare>(base+native);
        closeCursor=reinterpret_cast<Close>(base+0x2b3750);
        sortedTeamsSql=reinterpret_cast<const char*>(base+0x416698);
        for(unsigned i=0;i<_countof(sites);++i){
            auto* call=base+sites[i];
            const DWORD delta=static_cast<DWORD>(hooks[i]-reinterpret_cast<ULONG_PTR>(call+5));
            memcpy(call+1,&delta,4);FlushInstructionCache(GetCurrentProcess(),call,5);
        }
        Log("Stadium Information: scoped selector repair active");
    }
    while(opened){--opened;DWORD unused=0;VirtualProtect(base+sites[opened],5,protect[opened],&unused);}
}
}
