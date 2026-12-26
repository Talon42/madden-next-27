#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstring>
#include "EfficiencyPatch.h"
#include "PassingPatch.h"
#include "PacePatch.h"
#ifdef MADDEN_SIM_PLAYER_ALLOCATION_TRIAL
#include "AllocationPatch.h"
#endif
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
extern "C" { volatile LONG Trial76RushEligible=0; volatile LONG Trial76RushExtraDraw=0; }
namespace SimEfficiencyTrial {
namespace {
// The stock terminal tackle comparison uses the 0..255 draw at [ESP+24h].
// Its parity splits consecutive accepted draws evenly (within one outcome).
// Preserve original register/stack outputs without consuming another RNG call.
std::uintptr_t gRushResume=0;
__declspec(naked) void RushHalfYard(){
    __asm {
        mov eax,[esp+18h]
        mov ecx,[esp+20h]
        add eax,ecx
#ifdef MADDEN_SIM_LATE_DOWN_TRIAL
        mov edi,[esp+3ch]
        cmp dword ptr [edi+4a6ch],2
        jb normal_boost
        cmp dword ptr [edi+4a6ch],3
        jbe no_boost
    normal_boost:
        // Trial: only true HB context, zero-based downs 0 and 1.
        // Original >3 context keeps old odd-only behavior as well.
        cmp dword ptr [edi+4a6ch],1
        ja original_half_yard
        cmp dword ptr [ebp+4],1
        jne original_half_yard
        lock inc dword ptr [Trial76RushEligible]
        mov edi,[esp+24h]
        and edi,7
        test edi,edi
        jz rush_trial_counted
        test edi,1
        jnz rush_trial_counted
        lock inc dword ptr [Trial76RushExtraDraw]
    rush_trial_counted:
        neg edi
        adc eax,0
        jmp no_boost
    original_half_yard:
#endif
        bt dword ptr [esp+24h],0
        adc eax,0
#ifdef MADDEN_SIM_LATE_DOWN_TRIAL
    no_boost:
#endif
#ifdef MADDEN_SIM_PLAYER_ALLOCATION_TRIAL
        cmp dword ptr [ebp+4],0
        jne unchanged_gain
        test eax,eax
        jle unchanged_gain
        lea edi,[eax*8]
        sub edi,eax
        lea eax,[edi+4]
        shr eax,3
    unchanged_gain:
#endif
        mov [esp+18h],eax
        mov edi,eax
        jmp dword ptr [gRushResume]
    }
}
bool Match(unsigned char* image,const void* addr,const void* expected,std::size_t size){
    MEMORY_BASIC_INFORMATION mbi{};
    if(!VirtualQuery(addr,&mbi,sizeof mbi)||mbi.AllocationBase!=image||
       mbi.State!=MEM_COMMIT||(mbi.Protect&(PAGE_NOACCESS|PAGE_GUARD)))return false;
    auto delta=reinterpret_cast<std::uintptr_t>(addr)-reinterpret_cast<std::uintptr_t>(mbi.BaseAddress);
    return size<=mbi.RegionSize && delta<=mbi.RegionSize-size && !std::memcmp(addr,expected,size);
}
}
Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& ctx){
    using S=Gameplay::ModuleStatus;static bool active=false;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6)return {S::Unsupported};
    if(active)return {S::Active};
    if(!ctx.startup)return {S::Failed,L"Sim efficiency trial requires startup"};
    using namespace SimEfficiency;
    constexpr auto pace=SimPace::Candidate();
    constexpr auto completion=SimPassing::CompletionCandidate();
    constexpr auto interceptions=SimPassing::InterceptionCandidate();
    constexpr auto pocket=PocketCandidate();
    auto* image=ctx.image; auto* pp=image+PocketRva; auto* rp=image+RushRva;
    static_assert(sizeof(std::uintptr_t)==4,"Requires x86");
    const auto rush=RushCandidate(static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(rp+RushOffset)),
        static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&RushHalfYard)));
    if(!Match(image,image+SimPace::ClockRva,pace.data(),pace.size())||
       !Match(image,image+SimPassing::CompletionRva,completion.data(),completion.size())||
       !Match(image,image+SimPassing::InterceptionRva,interceptions.data(),interceptions.size())||
       !Match(image,pp,PocketStock.data(),PocketStock.size())||
       !Match(image,rp,RushStock.data(),RushStock.size())||
       !Match(image,image+TerminalDrawRva,TerminalDrawStock.data(),TerminalDrawStock.size())||
       !Match(image,image+TerminalGateRva,TerminalGateStock.data(),TerminalGateStock.size()))
        return {S::Pending,L"Waiting for exact pocket and run signatures and preceding trials"};
#ifdef MADDEN_SIM_PLAYER_ALLOCATION_TRIAL
    if(!Match(image,image+SimAllocation::PositionCacheRva,SimAllocation::PositionCacheStock.data(),SimAllocation::PositionCacheStock.size())||
       !Match(image,image+SimAllocation::RushPlayerRva,SimAllocation::RushPlayerStock.data(),SimAllocation::RushPlayerStock.size()))
        return {S::Pending,L"Waiting for exact rusher package position context"};
#endif
    DWORD oldp=0,oldr=0,ignored=0;
    if(!VirtualProtect(pp,pocket.size(),PAGE_EXECUTE_READWRITE,&oldp))
        return {S::Failed,L"Could not protect pocket page"};
    if(!VirtualProtect(rp,rush.size(),PAGE_EXECUTE_READWRITE,&oldr)){
        VirtualProtect(pp,pocket.size(),oldp,&ignored);
        return {S::Failed,L"Could not protect rush page"};
    }
    gRushResume=reinterpret_cast<std::uintptr_t>(rp+RushOffset+RushPatchSize);
    pp[PocketOffset]=pocket[PocketOffset];
    std::memcpy(rp+RushOffset,rush.data()+RushOffset,RushPatchSize);
    bool okay=!std::memcmp(pp,pocket.data(),pocket.size()) &&
        !std::memcmp(rp,rush.data(),rush.size()) &&
        FlushInstructionCache(GetCurrentProcess(),pp,pocket.size()) &&
        FlushInstructionCache(GetCurrentProcess(),rp,rush.size());
    if(!okay){
        pp[PocketOffset]=PocketStock[PocketOffset];
        std::memcpy(rp+RushOffset,RushStock.data()+RushOffset,RushPatchSize);
        FlushInstructionCache(GetCurrentProcess(),pp,pocket.size());
        FlushInstructionCache(GetCurrentProcess(),rp,rush.size());
    }
    bool pRestored=VirtualProtect(pp,pocket.size(),oldp,&ignored)!=FALSE;
    bool rRestored=VirtualProtect(rp,rush.size(),oldr,&ignored)!=FALSE;
    if(!pRestored||!rRestored){
        // Reacquire both protections before rollback; never write to an RX page.
        DWORD tempP=0,tempR=0;
        bool pWritable=VirtualProtect(pp,pocket.size(),PAGE_EXECUTE_READWRITE,&tempP)!=FALSE;
        bool rWritable=VirtualProtect(rp,rush.size(),PAGE_EXECUTE_READWRITE,&tempR)!=FALSE;
        if(pWritable){pp[PocketOffset]=PocketStock[PocketOffset];FlushInstructionCache(GetCurrentProcess(),pp,pocket.size());VirtualProtect(pp,pocket.size(),oldp,&ignored);}
        if(rWritable){std::memcpy(rp+RushOffset,RushStock.data()+RushOffset,RushPatchSize);FlushInstructionCache(GetCurrentProcess(),rp,rush.size());VirtualProtect(rp,rush.size(),oldr,&ignored);}
        return {S::Failed,L"Sim efficiency page protection restore failed"};
    }
    if(!okay)return {S::Failed,L"Sim efficiency readback failed"};
    active=true;
#ifdef MADDEN_SIM_PLAYER_ALLOCATION_TRIAL
    return {S::Active,L"Comprehensive: early-down HB normal draw gate 7/8 vs half; pocket223; QB gains unchanged (test only)"};
#elif defined(MADDEN_SIM_LATE_DOWN_TRIAL)
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    return {S::Active,L"Clean-pocket threshold +8; other rush/pressure branches unchanged (test only)"};
#else
    return {S::Active,L"Clean-pocket threshold +6; half-yard rush gain bonus omitted on third/fourth downs only (test only)"};
#endif
#else
    return {S::Active,L"Clean-pocket threshold +6; non-stuffed rush gain +1 for odd terminal draw (~0.5 yard) (test only)"};
#endif
}
}

#ifdef MADDEN_SIM_THIRD_DOWN_TRIAL
namespace SimThirdDownTrial {
Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& ctx) {
    using S=Gameplay::ModuleStatus;static bool active=false;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6)return {S::Unsupported};
    if(active)return {S::Active};
    if(!ctx.startup)return {S::Failed,L"Third-down candidate requires startup"};
    using namespace SimEfficiency;
    auto* target=ctx.image+ThirdDownRva;
    constexpr auto candidate=ThirdDownCandidate();
    MEMORY_BASIC_INFORMATION mbi{};
    if(!VirtualQuery(target,&mbi,sizeof mbi)||mbi.AllocationBase!=ctx.image||
        mbi.State!=MEM_COMMIT||(mbi.Protect&(PAGE_NOACCESS|PAGE_GUARD)))return {S::Pending,L"Waiting for native gain context"};
    size_t offset=reinterpret_cast<std::uintptr_t>(target)-reinterpret_cast<std::uintptr_t>(mbi.BaseAddress);
    if(mbi.RegionSize<ThirdDownStock.size()||offset>mbi.RegionSize-ThirdDownStock.size()||
       std::memcmp(target,ThirdDownStock.data(),ThirdDownStock.size()))return {S::Pending,L"Waiting for exact gain context signature"};
    DWORD protect=0,tmp=0;
    auto* operand=target+ThirdDownOffset;
    if(!VirtualProtect(operand,1,PAGE_EXECUTE_READWRITE,&protect))return {S::Failed,L"Cannot protect gain context"};
    *operand=candidate[ThirdDownOffset];
    bool ok=!std::memcmp(target,candidate.data(),candidate.size())&&FlushInstructionCache(GetCurrentProcess(),operand,1);
    if(!ok){*operand=ThirdDownStock[ThirdDownOffset];FlushInstructionCache(GetCurrentProcess(),operand,1);}
    if(!VirtualProtect(operand,1,protect,&tmp)){
        if(VirtualProtect(operand,1,PAGE_EXECUTE_READWRITE,&tmp)){*operand=ThirdDownStock[ThirdDownOffset];FlushInstructionCache(GetCurrentProcess(),operand,1);VirtualProtect(operand,1,protect,&tmp);}
        return {S::Failed,L"Gain context protection restore failed"};
    }
    if(!ok)return {S::Failed,L"Gain context readback failed"};
    active=true;return {S::Active,L"Removed stock +40 third-down gain-context bonus; other downs and red-zone term unchanged (test only)"};
}
}
#endif
