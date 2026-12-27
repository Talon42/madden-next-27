#include "../Source/TeamRecordTotals.h"
#include <cassert>
#include <cstdio>
#include <initializer_list>
using namespace TeamRecordTotals;
int Run(void* fn,int pass,int rush,int* index){
    int result=0;
    __asm {
        push edi
        sub esp,0x30
        mov eax,pass
        mov [esp+0x1c],eax
        mov eax,rush
        mov [esp+0x24],eax
        mov edx,index
        call fn
        mov result,eax
        add esp,0x30
        pop edi
    }
    return result;
}
int main(){
    auto* p=static_cast<unsigned char*>(VirtualAlloc(nullptr,0x500000,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE));assert(p);
    std::memcpy(p+GameQuery,gameSql,sizeof gameSql);std::memcpy(p+SeasonQuery,seasonSql,sizeof seasonSql);
    std::memcpy(p+AllowedMax-4,maxContext,sizeof maxContext);std::memcpy(p+AllowedMin-4,minContext,sizeof minContext);
    // A wrong signature must leave even the otherwise valid sites byte-exact.
    p[AllowedMin+1]^=1;assert(!Apply(p));assert(!memcmp(p+GameQuery,gameSql,sizeof gameSql));assert(!memcmp(p+AllowedMax-4,maxContext,sizeof maxContext));p[AllowedMin+1]^=1;
    DWORD old;assert(VirtualProtect(p+(AllowedMax&~4095u),4096,PAGE_EXECUTE_READ,&old));
    assert(VirtualProtect(p+(GameQuery&~4095u),4096,PAGE_READONLY,&old));
    assert(Apply(p));assert(!memcmp(p+GameField,"yost",4));assert(!memcmp(p+SeasonField,"yost",4));
    assert(p[AllowedMax]==0xe9&&p[AllowedMax+5]==0x90&&p[AllowedMin]==0xe9&&p[AllowedMin+5]==0x90);
    // Synthetic continuation only: pop category, report it via EDX, return EDI.
    assert(VirtualProtect(p+(AllowedMax&~4095u),4096,PAGE_EXECUTE_READWRITE,&old));
    const unsigned char ret[]={0x59,0x89,0x0a,0x8b,0xc7,0xc3};
    memcpy(p+AllowedMax+6,ret,sizeof ret);memcpy(p+AllowedMin+6,ret,sizeof ret);FlushInstructionCache(GetCurrentProcess(),p,0x500000);
    for(auto address:{AllowedMax,AllowedMin}){
        int k=-1;assert(Run(p+address,3800,2000,&k)==5800);assert(k==(address==AllowedMax?3:13));
        assert(Run(p+address,-53,48,&k)==-5);assert(Run(p+address,-8,8,&k)==0);assert(Run(p+address,0,0,&k)==0);
    }
    puts("PASS exact guarded four-site patch; both native allowed branches executed signed arithmetic, index and stack intact.");
    VirtualFree(p,0,MEM_RELEASE);
}
