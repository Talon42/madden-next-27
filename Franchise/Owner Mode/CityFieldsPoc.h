#pragma once

// Opt-in City Information / relocation display only; stock signing rules remain untouched.
namespace OwnerCityFields {
using NativeQuery=int(__cdecl*)(int,const char*,int*,int);
using NativeFormat=int(__cdecl*)(char*,const char*,...);
NativeQuery query=nullptr;
NativeFormat format=nullptr;
bool checked=false;

constexpr const char* Interest(int pop) {
    return pop<1 ? "Unknown" : pop<=500000 ? "Low" : pop<3000000 ? "Medium" : "High";
}
static_assert(Interest(500000)[0]=='L' && Interest(500001)[0]=='M' &&
              Interest(2999999)[0]=='M' && Interest(3000000)[0]=='H');
int __cdecl RelocationPopulation(int context,const char*,int* out,int city) {
    const int result=query(context,"select 'POPC' into \x82 from 'YTIC' where 'DIYC' = \x85\n",out,city);
    if(result && out) *out=0;
    return result;
}
int __cdecl InterestText(char* out,const char*,int pop) {
    return format(out,"%s",Interest(pop));
}
void TryInstall(){
    if(checked)return;
    wchar_t path[MAX_PATH]{};
    if(!GetModuleFileNameW(nullptr,path,MAX_PATH))return;
    auto slash=wcsrchr(path,L'\\');
    if(!slash || wcscpy_s(slash+1,MAX_PATH-(slash+1-path),L"OwnerCityFields.poc"))return;
    if(GetFileAttributesW(path)==INVALID_FILE_ATTRIBUTES){checked=true;return;}
    auto* base=reinterpret_cast<BYTE*>(GetModuleHandleW(nullptr));
    if(!base)return;
    const auto* dos=reinterpret_cast<const IMAGE_DOS_HEADER*>(base);
    if(dos->e_magic!=IMAGE_DOS_SIGNATURE)return;
    const auto* pe=reinterpret_cast<const IMAGE_NT_HEADERS32*>(base+dos->e_lfanew);
    if(pe->Signature!=IMAGE_NT_SIGNATURE || pe->OptionalHeader.SizeOfImage<=0x445828){checked=true;return;}
    constexpr BYTE city[]={0x8b,0x54,0x24,0x1c,0x52,0x8d,0x44,0x24,0x3c,0x68,0x08,0xad,0x80,0x00,0x50,0xe8,0x52,0x85,0x2b,0x00};
    constexpr BYTE reloc[]={0xe8,0xf9,0xc4,0x03,0x00,0x8b,0x44,0x24,0x10,0x50,0x8d,0x4c,0x24,0x3c,0x68,0x44,0xab,0x80,0x00,0x51,0xe8,0xd9,0x47,0x18,0x00};
    BYTE* citySite=base+0x145c3e;
    BYTE* relocSite=base+0x2799b2;
    if(memcmp(citySite,city,sizeof city)||memcmp(relocSite,reloc,sizeof reloc))return;
    checked=true;
    DWORD oldCity=0,oldReloc=0,unused=0;
    if(!VirtualProtect(citySite,sizeof city,PAGE_EXECUTE_READWRITE,&oldCity))return;
    if(!VirtualProtect(relocSite,sizeof reloc,PAGE_EXECUTE_READWRITE,&oldReloc)){
        VirtualProtect(citySite,sizeof city,oldCity,&unused);
        return;
    }
    query=reinterpret_cast<NativeQuery>(base+0x2b5eb0);
    format=reinterpret_cast<NativeFormat>(base+0x3fe1a4);
    auto redirect=[](BYTE* call,ULONG_PTR fn) {
        const DWORD delta=static_cast<DWORD>(fn-reinterpret_cast<ULONG_PTR>(call+5));
        memcpy(call+1,&delta,4);
    };
    citySite[3]=0x18; // CPOP already fetched into neighboring stack slot.
    redirect(citySite+15,reinterpret_cast<ULONG_PTR>(&InterestText));
    redirect(relocSite,reinterpret_cast<ULONG_PTR>(&RelocationPopulation));
    redirect(relocSite+20,reinterpret_cast<ULONG_PTR>(&InterestText));
    FlushInstructionCache(GetCurrentProcess(),citySite,sizeof city);
    FlushInstructionCache(GetCurrentProcess(),relocSite,sizeof reloc);
    VirtualProtect(citySite,sizeof city,oldCity,&unused);
    VirtualProtect(relocSite,sizeof reloc,oldReloc,&unused);
    Log("Owner City Fields POC: both signing market displays active");
}
}
