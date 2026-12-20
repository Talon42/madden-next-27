#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstring>
#include "KickingPatch.h"
#include "EfficiencyPatch.h"
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
namespace SimKickingTrial {
namespace {
bool Match(unsigned char* image,const void* addr,const void* expected,std::size_t size){
    MEMORY_BASIC_INFORMATION mbi{};
    if(!VirtualQuery(addr,&mbi,sizeof mbi)||mbi.AllocationBase!=image||
        mbi.State!=MEM_COMMIT||(mbi.Protect&(PAGE_NOACCESS|PAGE_GUARD)))return false;
    auto delta=reinterpret_cast<std::uintptr_t>(addr)-reinterpret_cast<std::uintptr_t>(mbi.BaseAddress);
    return size<=mbi.RegionSize&&delta<=mbi.RegionSize-size&&!std::memcmp(addr,expected,size);
}
}
Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& ctx){
    using S=Gameplay::ModuleStatus;static bool active=false;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6)return {S::Unsupported};
    if(active)return {S::Active};
    if(!ctx.startup)return {S::Failed,L"Sim kicking trial requires startup"};
    using namespace SimKicking;
    constexpr auto f=FieldGoalCandidate();constexpr auto p=PuntCandidate();
    constexpr auto pocket=SimEfficiency::PocketCandidate();
    auto* image=ctx.image;auto* fg=image+FieldGoalRva;auto* pt=image+PuntRva;
    if(!Match(image,image+SimEfficiency::PocketRva,pocket.data(),pocket.size())||
       !Match(image,fg,FieldGoalStock.data(),FieldGoalStock.size())||
       !Match(image,pt,PuntStock.data(),PuntStock.size()))
        return {S::Pending,L"Waiting for exact kicking signatures and efficiency trial"};
    DWORD oldF=0,oldP=0,tmp=0;
    if(!VirtualProtect(fg,f.size(),PAGE_EXECUTE_READWRITE,&oldF))
        return {S::Failed,L"Cannot protect field-goal page"};
    if(!VirtualProtect(pt,p.size(),PAGE_EXECUTE_READWRITE,&oldP)){
        VirtualProtect(fg,f.size(),oldF,&tmp);return {S::Failed,L"Cannot protect punt page"};
    }
    std::memcpy(fg,f.data(),f.size());std::memcpy(pt,p.data(),p.size());
    bool okay=!std::memcmp(fg,f.data(),f.size())&&!std::memcmp(pt,p.data(),p.size())&&
        FlushInstructionCache(GetCurrentProcess(),fg,f.size())&&FlushInstructionCache(GetCurrentProcess(),pt,p.size());
    if(!okay){
        std::memcpy(fg,FieldGoalStock.data(),f.size());std::memcpy(pt,PuntStock.data(),p.size());
        FlushInstructionCache(GetCurrentProcess(),fg,f.size());FlushInstructionCache(GetCurrentProcess(),pt,p.size());
    }
    bool restoredF=VirtualProtect(fg,f.size(),oldF,&tmp)!=FALSE;
    bool restoredP=VirtualProtect(pt,p.size(),oldP,&tmp)!=FALSE;
    if(!restoredF||!restoredP){
        if(VirtualProtect(fg,f.size(),PAGE_EXECUTE_READWRITE,&tmp)){
            std::memcpy(fg,FieldGoalStock.data(),f.size());FlushInstructionCache(GetCurrentProcess(),fg,f.size());
            VirtualProtect(fg,f.size(),oldF,&tmp);
        }
        if(VirtualProtect(pt,p.size(),PAGE_EXECUTE_READWRITE,&tmp)){
            std::memcpy(pt,PuntStock.data(),p.size());FlushInstructionCache(GetCurrentProcess(),pt,p.size());
            VirtualProtect(pt,p.size(),oldP,&tmp);
        }
        return {S::Failed,L"Kicking protection restore failed"};
    }
    if(!okay)return {S::Failed,L"Kicking patch readback failed"};
    active=true;return {S::Active,L"Modern field-goal distance curve; punt base +4 yards (test only)"};
}
}
