#pragma once
// Caption only; exact single Team Records scene event. No resource mutation.
#include "TeamRecordOverlay.h"
namespace TeamRecordOverlay {
namespace {
constexpr unsigned TitleCall=0x2e4d2a,TitleTarget=0x2e4220;
constexpr unsigned SceneGroup=15,SceneMember=14;
constexpr size_t TitleTable=0x5f8b8,TitleDesc=0x5fef4,TitleText=0x619a0,TitleCode=0x831fa;
constexpr unsigned char titleCode[]={0x41,0x10,0x0a,0,0,0,0x10,0x85,0,0,0,0x6f,0x10,0x01,0,0,0,0x76};
constexpr unsigned char titleContext[]={0x8d,0x44,0x24,0x48,0x50,0x33,0xd2,0x66,0x8b,0x55,0x04,0x6a,0x09,0x53,0x51,0x52,0xe8,0xf1,0xf4,0xff,0xff,0x83,0xc4,0x1c};
using Queue=std::uintptr_t(__cdecl*)(unsigned,unsigned,void*,unsigned,const unsigned*,unsigned,const std::uintptr_t*);
Queue titleStock{};
char titleText[]="Team Records 1966+";
NativeText titleReplacement{1,sizeof(titleText)-1,titleText}; // static lifetime; native queue retains descriptor pointer.
bool IsTitle(unsigned group,unsigned member,unsigned event,const unsigned* obj,unsigned argc,const std::uintptr_t* argv){
    if(group!=SceneGroup||member!=SceneMember||event!=9||argc!=1||
       !Memory(obj,4)||*obj!=10||!Memory(argv,sizeof *argv))return false;
    const auto* src=reinterpret_cast<const NativeText*>(argv[0]);
    if(!Memory(src,sizeof *src)||src->type!=1||src->length!=12)return false;
    const auto addr=reinterpret_cast<std::uintptr_t>(src);if(addr<TitleDesc)return false;
    const auto* scene=reinterpret_cast<const unsigned char*>(addr-TitleDesc);
    if(!Memory(scene,16)||!Memory(scene+TitleText,13)||!Memory(scene+TitleCode,sizeof titleCode))return false;
    // Native relocation resolves descriptor table and text pointer in-place.
    return *reinterpret_cast<const std::uintptr_t*>(scene+0xc)==reinterpret_cast<std::uintptr_t>(scene+TitleTable)&&
        reinterpret_cast<const unsigned char*>(src->text)==scene+TitleText&&!std::memcmp(scene+TitleText,"Team Records",13)&&
        !std::memcmp(scene+TitleCode,titleCode,sizeof titleCode);
}
std::uintptr_t __cdecl TitleHook(unsigned group,unsigned member,void* context,unsigned event,const unsigned* obj,unsigned argc,const std::uintptr_t* argv){
    int year=-1;
    if(query&&IsTitle(group,member,event,obj,argc,argv)&&Modern(year)){
        const auto replacement=reinterpret_cast<std::uintptr_t>(&titleReplacement);
        // Original 6E41C0 copies the parameter DWORD synchronously into its
        // event queue; the descriptor itself is static, never a stack pointer.
        return titleStock(group,member,context,event,obj,argc,&replacement);
    }
    return titleStock(group,member,context,event,obj,argc,argv);
}
}
inline bool InstallTitle(unsigned char* base){
    if(!base||base!=image||!query||!rows||!count)return false; // actual overlay enabled first.
    if(!Memory(base+TitleCall-16,sizeof titleContext,false,base)||std::memcmp(base+TitleCall-16,titleContext,sizeof titleContext)||
       !Memory(base+TitleTarget,16,false,base))return false;
    DWORD old=0,ignored=0;if(!VirtualProtect(base+TitleCall,5,PAGE_EXECUTE_READWRITE,&old))return false;
    titleStock=reinterpret_cast<Queue>(base+TitleTarget);
    const auto rel=static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&TitleHook)-reinterpret_cast<std::uintptr_t>(base+TitleCall+5));
    std::memcpy(base+TitleCall+1,&rel,4);FlushInstructionCache(GetCurrentProcess(),base+TitleCall,5);
    VirtualProtect(base+TitleCall,5,old,&ignored);return true;
}
}
