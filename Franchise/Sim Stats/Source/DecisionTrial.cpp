#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstring>
#include "DecisionPatch.h"
#include "KickingPatch.h"
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
namespace SimDecisionTrial {
namespace {
std::uintptr_t gPinResume=0;
#ifdef MADDEN_SIM_COACH_AGGRESSION_TRIAL
std::uintptr_t gAggressionResume=0;
__declspec(naked) void AggressionGo(){
    __asm {
        sub edx,ecx
        push ecx
        mov ecx,[esi+4a64h]
        imul ecx,ecx,251ch
        mov ecx,[esi+ecx+54h]
        sub ecx,166
        sar ecx,2
        add edx,ecx
        pop ecx
        add esp,8
        jmp dword ptr [gAggressionResume]
    }
}
#endif

__declspec(naked) void GoDistanceCompare(){
    __asm {
        cmp dword ptr [esi+4a88h],6
        ret
    }
}
__declspec(naked) void PinDirection(){
    __asm {
        mov edx,[esi+4a84h]
        sub edx,edi
        cmp edx,-50
        jg finish
        test dword ptr [esp+0ch],1
        jz finish
        mov eax,[esp+0ch]
        and eax,3
        sub eax,47
        cmp [esi+4a84h],eax
        jle finish
        mov edx,eax
        mov edi,[esi+4a84h]
        sub edi,edx
    finish:
        mov eax,edx
        cmp eax,-50
        mov [esi+4a84h],edx
        jmp dword ptr [gPinResume]
    }
}
bool Match(unsigned char* image,const void* addr,const void* expected,std::size_t size){
    MEMORY_BASIC_INFORMATION mbi{};
    if(!VirtualQuery(addr,&mbi,sizeof mbi)||mbi.AllocationBase!=image||
        mbi.State!=MEM_COMMIT||(mbi.Protect&(PAGE_NOACCESS|PAGE_GUARD)))return false;
    auto delta=reinterpret_cast<std::uintptr_t>(addr)-reinterpret_cast<std::uintptr_t>(mbi.BaseAddress);
    return size<=mbi.RegionSize&&delta<=mbi.RegionSize-size&&!std::memcmp(addr,expected,size);
}
struct Patch {unsigned char* addr;const unsigned char* stock;const unsigned char* candidate;std::size_t size;};
}
Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& ctx){
    using S=Gameplay::ModuleStatus;static bool active=false;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6)return {S::Unsupported};
    if(active)return {S::Active};
    if(!ctx.startup)return {S::Failed,L"Sim decision trial requires startup"};
    using namespace SimDecision;
    constexpr auto k=RangeCandidate();constexpr auto r=ReturnCandidate();
    constexpr auto fg=SimKicking::FieldGoalCandidate();constexpr auto pt=SimKicking::PuntCandidate();
    auto* image=ctx.image;
    static_assert(sizeof(std::uintptr_t)==4,"Requires x86");
    auto g=GoCandidate(static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(image+GoRva+GoGateOffset)),
        static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&GoDistanceCompare)));
#ifdef MADDEN_SIM_COACH_AGGRESSION_TRIAL
    g=AggressionGoCandidate(g,
        static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(image+GoRva+AggressionGateOffset)),
        static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&AggressionGo)));
#endif
    const auto pin=PinCandidate(static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(image+PinRva)),
        static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&PinDirection)));
    const std::array<Patch,4> patches={{{image+GoRva,GoStock.data(),g.data(),g.size()},
        {image+RangeRva,RangeStock.data(),k.data(),k.size()},
        {image+ReturnRva,ReturnStock.data(),r.data(),r.size()},
        {image+PinRva,PinStock.data(),pin.data(),pin.size()}}};
    if(!Match(image,image+SimKicking::FieldGoalRva,fg.data(),fg.size())||
        !Match(image,image+SimKicking::PuntRva,pt.data(),pt.size())||
        !Match(image,image+0x6f12,PinDrawStock.data(),PinDrawStock.size()))return {S::Pending,L"Waiting for kicking trial"};
    for(const auto& p:patches)if(!Match(image,p.addr,p.stock,p.size))return {S::Pending,L"Waiting for exact play decision signatures"};
    // Go and range are on the same page. Protect the whole span together.
    auto* decision=patches[0].addr;
    auto ds=static_cast<std::size_t>(patches[1].addr-decision)+patches[1].size;
    auto* ret=patches[2].addr;auto rs=static_cast<std::size_t>(patches[3].addr-ret)+patches[3].size;
    DWORD oldD=0,oldR=0,tmp=0;
    if(!VirtualProtect(decision,ds,PAGE_EXECUTE_READWRITE,&oldD))return {S::Failed,L"Cannot protect fourth-down decision page"};
    if(!VirtualProtect(ret,rs,PAGE_EXECUTE_READWRITE,&oldR)){
        VirtualProtect(decision,ds,oldD,&tmp);return {S::Failed,L"Cannot protect return-decision page"};
    }
    gPinResume=reinterpret_cast<std::uintptr_t>(image+PinRva+PinSpan);
#ifdef MADDEN_SIM_COACH_AGGRESSION_TRIAL
    gAggressionResume=reinterpret_cast<std::uintptr_t>(image+GoRva+AggressionGateOffset+AggressionGateSpan);
#endif

    bool okay=true;for(const auto& p:patches){
        std::memcpy(p.addr,p.candidate,p.size);
        okay=okay&&!std::memcmp(p.addr,p.candidate,p.size)&&FlushInstructionCache(GetCurrentProcess(),p.addr,p.size);
    }
    if(!okay)for(const auto& p:patches){std::memcpy(p.addr,p.stock,p.size);FlushInstructionCache(GetCurrentProcess(),p.addr,p.size);}
    bool d=VirtualProtect(decision,ds,oldD,&tmp)!=FALSE,rp=VirtualProtect(ret,rs,oldR,&tmp)!=FALSE;
    if(!d||!rp){
        bool dw=VirtualProtect(decision,ds,PAGE_EXECUTE_READWRITE,&tmp)!=FALSE;
        bool rw=VirtualProtect(ret,rs,PAGE_EXECUTE_READWRITE,&tmp)!=FALSE;
        for(unsigned i=0;i<patches.size();++i){
            const auto& p=patches[i];if((i<2&&dw)||(i>=2&&rw)){std::memcpy(p.addr,p.stock,p.size);FlushInstructionCache(GetCurrentProcess(),p.addr,p.size);}
        }
        if(dw)VirtualProtect(decision,ds,oldD,&tmp);
        if(rw)VirtualProtect(ret,rs,oldR,&tmp);
        return {S::Failed,L"Decision page protection restore failed"};
    }
    if(!okay)return {S::Failed,L"Decision patch verification failed"};
#ifdef MADDEN_SIM_COACH_AGGRESSION_TRIAL
    #ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    active=true;return {S::Active,L"Mature discretionary fourth-down intercept 81 (was 85), head-coach COTA still centered 65; FG and punts retained (test only)"};
#else
    active=true;return {S::Active,L"Discretionary fourth-down threshold responds to head-coach COTA, centered at 65; moderated FG and fallback, punt handling retained (test only)"};
#endif
#elif defined(MADDEN_SIM_DRIVE_DECISION_TRIAL)
    active=true;return {S::Active,L"Moderate discretionary fourth-down go, FG threshold and failed-kick fallback; punt handling retained (test only)"};
#else
    active=true;return {S::Active,L"Modern fourth-down choice, FG range, punt returns and directional punts (test only)"};
#endif
}
}
