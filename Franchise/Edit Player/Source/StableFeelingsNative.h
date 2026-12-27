#pragma once
#include "StableFeelings.h"
namespace StableFeelings {
static uint32_t imageBase=0;
static void* originalRng=nullptr;
static unsigned __cdecl SelectFrame(unsigned raw,unsigned pgid,const unsigned char* frame) {
    return PickFrame(raw,pgid,frame,imageBase);
}
// Preserve the original cdecl two arguments and all return registers/flags
// except its integer EAX result. At entry ESP points to original return PC.
__declspec(naked) static void PhraseDraw() {
    __asm {
        push dword ptr [esp+8]
        push dword ptr [esp+8]
        call dword ptr [originalRng]
        lea esp,[esp+8]
        pushfd
        pushad
        lea ecx,[esp+36]
        push ecx
        push dword ptr [esp+8]
        push dword ptr [esp+36]
        call SelectFrame
        lea esp,[esp+12]
        mov [esp+28],eax
        popad
        popfd
        ret
    }
}
inline bool Match(const unsigned char* image) {
    static constexpr unsigned char a[]={0x6a,0x05,0x53,0xe8,0xdf,0xe4,0x05,0x00,0x83,0xc4,0x08,0x83,0xf8,0x04};
    static constexpr unsigned char b[]={0x6a,0x05,0x53,0xe8,0x35,0xe4,0x05,0x00,0x83,0xc4,0x08,0x83,0xf8,0x04};
    static constexpr unsigned char c[]={0x0f,0xb7,0x44,0x24,0x44,0x50,0x53,0xe8,0xe2,0xe2,0x05,0x00,0x66,0x89,0x44,0x24,0x40};
    static constexpr unsigned char rng[]={0x8b,0x0d,0x68,0xac,0x92,0x00,0x8b,0x51,0x14,0x53,0x8a,0x5c,0x24,0x08,0x56,0x8b};
    __try {
        return !std::memcmp(image+0x1569c9,a,sizeof a) &&
               !std::memcmp(image+0x156a73,b,sizeof b) &&
               !std::memcmp(image+0x156bc2,c,sizeof c) &&
               !std::memcmp(image+0x1b4eb0,rng,sizeof rng);
    } __except(EXCEPTION_EXECUTE_HANDLER) {return false;}
}
inline bool Install(unsigned char* image) {
    if(!image || reinterpret_cast<uint32_t>(image)!=0x400000u || !Match(image)) return false;
    auto* page=image+0x156000;
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(page,&m,sizeof m)||m.State!=MEM_COMMIT||m.AllocationBase!=image||
       (m.Protect&(PAGE_GUARD|PAGE_NOACCESS))||
       page+0x1000>static_cast<unsigned char*>(m.BaseAddress)+m.RegionSize) return false;
    DWORD old=0;
    if(!VirtualProtect(page,0x1000,PAGE_EXECUTE_READWRITE,&old)) return false;
    imageBase=reinterpret_cast<uint32_t>(image);
    originalRng=image+0x1b4eb0;
    uint32_t before[3]{};
    for(unsigned j=0;j<3;j++){
        auto* rel=image+ReturnRva[j]-4;
        std::memcpy(&before[j],rel,4);
        const uint32_t next=imageBase+ReturnRva[j];
        const uint32_t displacement=reinterpret_cast<uint32_t>(&PhraseDraw)-next;
        std::memcpy(rel,&displacement,4);
    }
    FlushInstructionCache(GetCurrentProcess(),page,0x1000);
    DWORD unused=0;
    if(!VirtualProtect(page,0x1000,old,&unused)){
        for(unsigned j=0;j<3;j++)std::memcpy(image+ReturnRva[j]-4,&before[j],4);
        FlushInstructionCache(GetCurrentProcess(),page,0x1000);
        VirtualProtect(page,0x1000,old,&unused);
        return false;
    }
    return true;
}
}
