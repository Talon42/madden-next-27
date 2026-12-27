#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstring>
#include "PassingPatch.h"
#include "PacePatch.h"
#ifdef MADDEN_SIM_PLAYER_ALLOCATION_TRIAL
#include "AllocationPatch.h"
#endif
#include "../../../Gameplay/Runtime/ModuleRegistry.h"

#include "QBObservation.inl"
extern "C" { volatile LONG Trial76RzApplicable=0; volatile LONG Trial76RzExtraDraw=0; volatile LONG Trial76PassLongEligible=0; volatile LONG Trial76PassLongRecovered=0; }
namespace SimPassingTrial {
namespace {
bool Match(unsigned char* image,const void* address,const void* expected,std::size_t size) {
    MEMORY_BASIC_INFORMATION mbi{};
    if(!VirtualQuery(address,&mbi,sizeof mbi)||mbi.AllocationBase!=image||
       mbi.State!=MEM_COMMIT||(mbi.Protect&(PAGE_NOACCESS|PAGE_GUARD)))return false;
    auto offset=reinterpret_cast<std::uintptr_t>(address)-reinterpret_cast<std::uintptr_t>(mbi.BaseAddress);
    return size<=mbi.RegionSize && offset<=mbi.RegionSize-size && !std::memcmp(address,expected,size);
}
}
Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& ctx) {
    using S=Gameplay::ModuleStatus;
    static bool active=false;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6)return {S::Unsupported};
    if(active)return {S::Active};
    if(!ctx.startup)return {S::Failed,L"Passing test requires startup"};
    constexpr auto pace=SimPace::Candidate();
    auto* image=ctx.image;
    using namespace SimPassing;
    auto* completion=image+CompletionRva; auto* interception=image+InterceptionRva; auto* deflection=image+DeflectionGateRva;
    if(!Match(image,image+SimPace::ClockRva,pace.data(),pace.size())||
       !Match(image,completion,CompletionStock.data(),CompletionStock.size())||
       !Match(image,interception,InterceptionStock.data(),InterceptionStock.size())||
       !Match(image,image+CompletionGateRva,CompletionGate.data(),CompletionGate.size())||
       !Match(image,image+DeflectionGateRva,DeflectionGate.data(),DeflectionGate.size()))
        return {S::Pending,L"Waiting for exact native passing gates and pace trial"};
    // All three guarded operands are within the original 409000 page.
    const auto span=static_cast<std::size_t>(deflection-completion)+DeflectionGate.size();
    DWORD old=0;
    if(!VirtualProtect(completion,span,PAGE_EXECUTE_READWRITE,&old))
        return {S::Failed,L"Passing probability page was not writable"};
    completion[CompletionOffset]=CompletionTrial;
    interception[InterceptionOffset]=InterceptionTrial;
    deflection[DeflectionOffset]=DeflectionTrial;
    constexpr auto cc=CompletionCandidate(); constexpr auto ic=InterceptionCandidate(); constexpr auto dc=DeflectionCandidate();
    bool ok=!std::memcmp(completion,cc.data(),cc.size()) && !std::memcmp(interception,ic.data(),ic.size()) &&
        !std::memcmp(deflection,dc.data(),dc.size()) && FlushInstructionCache(GetCurrentProcess(),completion,span);
    if(!ok) {
        completion[CompletionOffset]=CompletionBase;interception[InterceptionOffset]=InterceptionBase;
        deflection[DeflectionOffset]=DeflectionBase;
        FlushInstructionCache(GetCurrentProcess(),completion,span);
    }
    DWORD ignored=0;
    if(!VirtualProtect(completion,span,old,&ignored)){
        completion[CompletionOffset]=CompletionBase;interception[InterceptionOffset]=InterceptionBase;
        deflection[DeflectionOffset]=DeflectionBase;
        FlushInstructionCache(GetCurrentProcess(),completion,span);
        VirtualProtect(completion,span,old,&ignored);
        return {S::Failed,L"Passing probability page protection restore failed"};
    }
    if(!ok)return {S::Failed,L"Passing probability readback failed"};
    active=true;
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    return {S::Active,L"Mature passing trial: completion +9, conditional interception -8 vs stock, deflection constant 96 vs 100 (test only)"};
#elif defined(MADDEN_SIM_LONG_PASS_TRIAL)
    return {S::Active,L"Completion threshold +9; conditional interception threshold -10 (test only)"};
#else
    return {S::Active,L"Completion threshold +9; conditional interception threshold -8 (test only)"};
#endif
}
}

#ifdef MADDEN_SIM_DOWN_PASS_TRIAL
#include "DefensiveCandidate.inl"
namespace SimDownPassTrial {
namespace {
std::uintptr_t gComplete=0,gIncomplete=0,gGainResume=0;
__declspec(naked) void LateCompletion(){
    __asm {
#ifdef MADDEN_SIM_FIELD_PASS_TRIAL
        cmp dword ptr [esi+4a6ch],2
        jb field_early
        cmp dword ptr [esi+4a6ch],3
        ja field_zone
#ifdef MADDEN_SIM_LATE_DOWN_TRIAL
        cmp dword ptr [esi+4a6ch],3
        je fourth_penalty
        sub edi,13
        jmp field_zone
    fourth_penalty:
        sub edi,22
#else
        sub edi,10
#endif
        jmp field_zone
    field_early:
        cmp dword ptr [esi+4a84h],-30
        jle field_zone
        add edi,4
        jmp native_compare
    field_zone:
        cmp dword ptr [esi+4a84h],-30
        jg native_compare
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
        lock inc dword ptr [Trial76RzApplicable]
        sub edi,4
        // Original threshold was EDI-1; this actual draw is newly completed iff EAX+1==EDI.
        inc eax
        cmp eax,edi
        jne trial76_rz_not_new
        lock inc dword ptr [Trial76RzExtraDraw]
    trial76_rz_not_new:
        dec eax
#else
        sub edi,8
#endif
#else
        cmp dword ptr [esi+4a6ch],2
        jb native_compare
        cmp dword ptr [esi+4a6ch],3
        ja native_compare
        sub edi,10
#endif
    native_compare:
        pushad
        push edi
        push esi
        call SimDefenseCandidate::CompletionThreshold
        add esp,8
        cmp [esp+1ch],eax
        popad
        jge missed
        jmp dword ptr [gComplete]
    missed:
        jmp dword ptr [gIncomplete]
    }
}
__declspec(naked) void EarlyGain(){
    QB_OBS_SAVE(6)
    __asm {
#ifdef MADDEN_SIM_LONG_PASS_TRIAL
        add esi,edi
        jle resume
        cmp dword ptr [ebp+4a84h],-30
        jle resume
        cmp dword ptr [ebp+4a6ch],1
        ja compress_gain
        cmp esi,30
        jge compress_gain
        cmp esi,15
        jge medium_long_gain
        add esi,2
        jmp compress_gain
    medium_long_gain:
        inc esi
    compress_gain:
        cmp esi,15
        jle position_gain
        push ecx
        push edx
#ifdef MADDEN_SIM_DRIVE_DECISION_TRIAL
        lea eax,[esi-9]
        xor edx,edx
        mov ecx,12
        div ecx
        // Both EDX and ECX are saved by the existing hook. The old cut was
        // floor((g-11)/8) for g>15. Count mechanical yards recovered, pre-clip.
        mov edx,esi
        sub edx,11
        shr edx,3
        sub edx,eax
        lock inc dword ptr [Trial76PassLongEligible]
        lock add dword ptr [Trial76PassLongRecovered],edx
#else
        lea eax,[esi-13]
        xor edx,edx
        mov ecx,5
        div ecx
#endif
        sub esi,eax
        pop edx
        pop ecx
    position_gain:
#ifdef MADDEN_SIM_PLAYER_ALLOCATION_TRIAL
        cmp dword ptr [ebx+4],4
        je te_gain
        cmp dword ptr [ebx+4],1
        jne resume
        cmp esi,3
        jl resume
        dec esi
        jmp resume
    te_gain:
        cmp esi,10
        jl te_one_yard
        inc esi
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
        inc esi
#endif
    te_one_yard:
        inc esi
#endif
#else
        add esi,edi
        // EBP is the game context; positive yards only, early down, outside opponent 20.
        jle resume
        cmp dword ptr [ebp+4a6ch],1
        ja resume
#ifdef MADDEN_SIM_FIELD_PASS_TRIAL
        cmp dword ptr [ebp+4a84h],-30
        jle resume
        cmp esi,30
        jge resume
        cmp esi,15
        jge medium_gain
        add esi,2
        jmp resume
    medium_gain:
        inc esi
#else
        cmp dword ptr [ebp+4a84h],-30
        jl resume
        add esi,2
#endif
#endif
    resume:
        pushfd
        pushad
        push esi
        push ebp
        call SimDefenseCandidate::CompletionGain
        add esp,8
        mov [esp+4],eax
        popad
        popfd
    }
    QB_OBS_SAVE(7)
    __asm {
        push ebx
        push esi
        mov eax,ebp
        jmp dword ptr [gGainResume]
    }
}
bool Match(unsigned char* image,const void* addr,const void* expected,std::size_t size){
    MEMORY_BASIC_INFORMATION mbi{};
    if(!VirtualQuery(addr,&mbi,sizeof mbi)||mbi.AllocationBase!=image||
        mbi.State!=MEM_COMMIT||(mbi.Protect&(PAGE_NOACCESS|PAGE_GUARD)))return false;
    const auto delta=reinterpret_cast<std::uintptr_t>(addr)-reinterpret_cast<std::uintptr_t>(mbi.BaseAddress);
    return size<=mbi.RegionSize&&delta<=mbi.RegionSize-size&&!std::memcmp(addr,expected,size);
}
}
Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& ctx){
    using S=Gameplay::ModuleStatus;static bool active=false;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6)return {S::Unsupported};
    if(active)return {S::Active};
    if(!ctx.startup)return {S::Failed,L"Down-specific passing requires startup"};
    using namespace SimPassing;
    auto* image=ctx.image;auto* c=image+CompletionGateRva;auto* g=image+EarlyGainRva;
    if(!Match(image,c,CompletionGate.data(),CompletionGate.size())||!Match(image,g,EarlyGainStock.data(),EarlyGainStock.size()))
        return {S::Pending,L"Waiting for exact completion and gain context"};
    constexpr auto completion=CompletionCandidate();
    if(!Match(image,image+CompletionRva,completion.data(),completion.size()))return {S::Pending,L"Waiting for current passing trial"};
#ifdef MADDEN_SIM_PLAYER_ALLOCATION_TRIAL
    if(!Match(image,image+SimAllocation::PositionCacheRva,SimAllocation::PositionCacheStock.data(),SimAllocation::PositionCacheStock.size())||
       !Match(image,image+SimAllocation::PassPositionRva,SimAllocation::PassPositionStock.data(),SimAllocation::PassPositionStock.size()))
        return {S::Pending,L"Waiting for exact receiver package position context"};
#endif
    auto* cs=c+LateGateOffset;auto* gs=g+EarlyGainOffset;
    const auto cp=RedirectSpan(CompletionGate,LateGateOffset,LateGateSpan,
        static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(cs)),
        static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&LateCompletion)));
    const auto gp=RedirectSpan(EarlyGainStock,EarlyGainOffset,EarlyGainSpan,
        static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(gs)),
        static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&EarlyGain)));
    DWORD co=0,go=0,temp=0;
    if(!VirtualProtect(cs,LateGateSpan,PAGE_EXECUTE_READWRITE,&co))return {S::Failed,L"Cannot protect late completion"};
    if(!VirtualProtect(gs,EarlyGainSpan,PAGE_EXECUTE_READWRITE,&go)){
        VirtualProtect(cs,LateGateSpan,co,&temp);return {S::Failed,L"Cannot protect early gain"};
    }
    gComplete=reinterpret_cast<std::uintptr_t>(image+0x9b1d);
    gIncomplete=reinterpret_cast<std::uintptr_t>(image+0x9bda);
    gGainResume=reinterpret_cast<std::uintptr_t>(image+0x6156);
    std::memcpy(cs,cp.data()+LateGateOffset,LateGateSpan);
    std::memcpy(gs,gp.data()+EarlyGainOffset,EarlyGainSpan);
    bool ok=!std::memcmp(c,cp.data(),cp.size())&&!std::memcmp(g,gp.data(),gp.size())&&
        FlushInstructionCache(GetCurrentProcess(),cs,LateGateSpan)&&FlushInstructionCache(GetCurrentProcess(),gs,EarlyGainSpan);
    auto rollback=[&](){
        std::memcpy(cs,CompletionGate.data()+LateGateOffset,LateGateSpan);
        std::memcpy(gs,EarlyGainStock.data()+EarlyGainOffset,EarlyGainSpan);
        FlushInstructionCache(GetCurrentProcess(),cs,LateGateSpan);FlushInstructionCache(GetCurrentProcess(),gs,EarlyGainSpan);
    };
    if(!ok)rollback();
    bool cRestored=VirtualProtect(cs,LateGateSpan,co,&temp)!=FALSE,gRestored=VirtualProtect(gs,EarlyGainSpan,go,&temp)!=FALSE;
    if(!cRestored||!gRestored){
        if(VirtualProtect(cs,LateGateSpan,PAGE_EXECUTE_READWRITE,&temp)){std::memcpy(cs,CompletionGate.data()+LateGateOffset,LateGateSpan);FlushInstructionCache(GetCurrentProcess(),cs,LateGateSpan);VirtualProtect(cs,LateGateSpan,co,&temp);}
        if(VirtualProtect(gs,EarlyGainSpan,PAGE_EXECUTE_READWRITE,&temp)){std::memcpy(gs,EarlyGainStock.data()+EarlyGainOffset,EarlyGainSpan);FlushInstructionCache(GetCurrentProcess(),gs,EarlyGainSpan);VirtualProtect(gs,EarlyGainSpan,go,&temp);}
        return {S::Failed,L"Down-specific passing protection restore failed"};
    }
    if(!ok)return {S::Failed,L"Down-specific passing readback failed"};
#ifdef MADDEN_SIM_LONG_PASS_TRIAL
#ifdef MADDEN_SIM_LATE_DOWN_TRIAL
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    if(!QBObservation::Install(image))return {S::Failed,L"QB temporary-injury policy signature or rollback failure; do not run"};
    if(!SimDefenseCandidate::Install(image))
        return {S::Failed,L"Defensive candidate signature or rollback failure; do not run"};
    active=true;return {S::Active,L"Defensive coaching candidate with comprehensive parent: red zone -4; third -13, fourth -22; outside20 excess-15 compression 1/12 (test only)"};
#else
    active=true;return {S::Active,L"Third completion -13, fourth -22; other field completion and one-eighth long gain retained (test only)"};
#endif
#elif defined(MADDEN_SIM_DRIVE_DECISION_TRIAL)
    active=true;return {S::Active,L"Field completion retained; outside opponent 20, compress completed gains above 15 by one eighth of excess (test only)"};
#else
    active=true;return {S::Active,L"Field-position completion retained; outside opponent 20, compress completed gains above 15 by 20 percent of excess (test only)"};
#endif
#elif defined(MADDEN_SIM_FIELD_PASS_TRIAL)
    active=true;return {S::Active,L"Late-down completion -10; red-zone completion -8; early field +4; early completed gain +2/+1/0 by distance (test only)"};
#else
    active=true;return {S::Active,L"Third/fourth-down completion threshold -10; positive first/second-down completed gain +2 outside opponent 20 (test only)"};
#endif
}
}
#endif

