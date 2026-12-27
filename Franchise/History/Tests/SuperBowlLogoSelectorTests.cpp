#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include "../Source/SuperBowlLogoSelector.h"
#include <array>
#include <cassert>
#include <iostream>
#include <limits>
using namespace SuperBowlLogoSelector;
int main(){
    std::array<unsigned char,sizeof Before> a{};
    std::memcpy(a.data(),Before,sizeof Before);
    assert(!PatchBytes(nullptr,sizeof Before)); assert(!PatchBytes(a.data(),sizeof Before-1));
    for(size_t i=0;i<sizeof Before;++i){std::memcpy(a.data(),Before,sizeof Before);a[i]^=1;auto b=a;assert(!PatchBytes(a.data(),a.size())&&a==b);}
    std::memcpy(a.data(),Before,sizeof Before);assert(PatchBytes(a.data(),a.size()));assert(!std::memcmp(a.data(),After,sizeof After));assert(!PatchBytes(a.data(),a.size()));
    auto* global=static_cast<unsigned char*>(VirtualAlloc(reinterpret_cast<void*>(0x8c0000),0x10000,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE));assert(global==reinterpret_cast<void*>(0x8c0000));
    auto* code=static_cast<unsigned char*>(VirtualAlloc(nullptr,4096,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE));assert(code);
    std::memcpy(code,After,sizeof After); DWORD old=0;assert(VirtualProtect(code,4096,PAGE_EXECUTE_READ,&old));FlushInstructionCache(GetCurrentProcess(),code,sizeof After);
    auto fn=reinterpret_cast<unsigned(__cdecl*)(unsigned,const unsigned*,unsigned,unsigned*)>(code); unsigned cases=0;
    for(unsigned flag: {0u,1u,255u}){
      *reinterpret_cast<unsigned char*>(0x8c94f8)=static_cast<unsigned char>(flag);
      for(unsigned index=0;index<256;++index){unsigned out=0xdeadbeef;auto r=fn(0,&index,0,&out);assert((r&255)==1&&out==Choose(flag!=0,index));++cases;}
      for(unsigned index:{0xffffffffu,0x80000000u,0x7fffffffu}){unsigned out=0xdeadbeef;auto r=fn(0,&index,0,&out);assert((r&255)==1&&out==Choose(flag!=0,index));++cases;}
    }
    assert(VirtualFree(code,0,MEM_RELEASE)&&VirtualFree(global,0,MEM_RELEASE));std::cout<<"Native x86 selector execution PASS: "<<cases<<" cases, all 53 wrong-byte signatures rejected\n";
}
