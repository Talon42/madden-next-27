#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstring>
#include "PassingPatch.h"
#include "PacePatch.h"
#include "../../../Gameplay/Runtime/ModuleRegistry.h"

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
    auto* completion=image+CompletionRva; auto* interception=image+InterceptionRva;
    if(!Match(image,image+SimPace::ClockRva,pace.data(),pace.size())||
       !Match(image,completion,CompletionStock.data(),CompletionStock.size())||
       !Match(image,interception,InterceptionStock.data(),InterceptionStock.size())||
       !Match(image,image+CompletionGateRva,CompletionGate.data(),CompletionGate.size())||
       !Match(image,image+DeflectionGateRva,DeflectionGate.data(),DeflectionGate.size()))
        return {S::Pending,L"Waiting for exact native passing gates and pace trial"};
    const auto span=static_cast<std::size_t>(interception-completion)+InterceptionStock.size();
    DWORD old=0;
    if(!VirtualProtect(completion,span,PAGE_EXECUTE_READWRITE,&old))
        return {S::Failed,L"Passing probability page was not writable"};
    completion[CompletionOffset]=CompletionTrial;
    interception[InterceptionOffset]=InterceptionTrial;
    constexpr auto cc=CompletionCandidate(); constexpr auto ic=InterceptionCandidate();
    bool ok=!std::memcmp(completion,cc.data(),cc.size()) && !std::memcmp(interception,ic.data(),ic.size()) &&
        FlushInstructionCache(GetCurrentProcess(),completion,span);
    if(!ok) {
        completion[CompletionOffset]=CompletionBase;interception[InterceptionOffset]=InterceptionBase;
        FlushInstructionCache(GetCurrentProcess(),completion,span);
    }
    DWORD ignored=0;
    if(!VirtualProtect(completion,span,old,&ignored)){
        completion[CompletionOffset]=CompletionBase;interception[InterceptionOffset]=InterceptionBase;
        FlushInstructionCache(GetCurrentProcess(),completion,span);
        VirtualProtect(completion,span,old,&ignored);
        return {S::Failed,L"Passing probability page protection restore failed"};
    }
    if(!ok)return {S::Failed,L"Passing probability readback failed"};
    active=true;
#ifdef MADDEN_SIM_LONG_PASS_TRIAL
    return {S::Active,L"Completion threshold +9; conditional interception threshold -10 (test only)"};
#else
    return {S::Active,L"Completion threshold +9; conditional interception threshold -8 (test only)"};
#endif
}
}

#ifdef MADDEN_SIM_DOWN_PASS_TRIAL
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
        sub edi,8
#else
        cmp dword ptr [esi+4a6ch],2
        jb native_compare
        cmp dword ptr [esi+4a6ch],3
        ja native_compare
        sub edi,10
#endif
    native_compare:
        cmp eax,edi
        jge missed
        jmp dword ptr [gComplete]
    missed:
        jmp dword ptr [gIncomplete]
    }
}
__declspec(naked) void EarlyGain(){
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
        jle resume
        push ecx
        push edx
#ifdef MADDEN_SIM_DRIVE_DECISION_TRIAL
        lea eax,[esi-11]
        xor edx,edx
        mov ecx,8
#else
        lea eax,[esi-13]
        xor edx,edx
        mov ecx,5
#endif
        div ecx
        sub esi,eax
        pop edx
        pop ecx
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
    active=true;return {S::Active,L"Third completion -13, fourth -22; other field completion and one-eighth long gain retained (test only)"};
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
