#pragma once
#include "OpportunityPolicy.h"
// Test-only direct native quicksim probability calibration; no native calls, RNG, stat or medical writes.
extern "C" {
volatile LONG Trial45PassEligible=0,Trial45PassWidth=0,Trial45PassConverted=0,Trial45ParentRun=0,Trial45CandidateRun=0,Trial45PassClamp=0,Trial45PassScopeError=0;
volatile LONG Trial45RecDraws=0,Trial45RecWR=0,Trial45RecTE=0,Trial45RecHB=0,Trial45RecLegacy=0,Trial45RecInvalid=0,Trial45RecAdaptiveChanged=0;
}
namespace SimOpportunity {
static std::uintptr_t clampBelow{},clampAbove{},drawResume{};
struct Pending {int old{},next{};bool valid=false;};
static thread_local Pending pending{};
static void __cdecl Capture(int raw,unsigned context){
 const DWORD err=GetLastError();
 if(pending.valid)InterlockedIncrement(&Trial45PassScopeError);
 pending={};
 if(context!=Context||!ValidRaw(raw)){InterlockedIncrement(&Trial45PassScopeError);SetLastError(err);return;}
 pending.old=ClampRun(raw);pending.next=ClampRun(NewRaw(raw));pending.valid=true;
 SetLastError(err);
}
static void __cdecl ObserveDraw(unsigned draw,int threshold,unsigned context){
 const DWORD err=GetLastError();
 if(!pending.valid||context!=Context||draw>255||threshold!=pending.next){InterlockedIncrement(&Trial45PassScopeError);pending={};SetLastError(err);return;}
 const int old=pending.old,next=pending.next;pending={};
 const LONG n=InterlockedIncrement(&Trial45PassEligible);
 InterlockedExchangeAdd(&Trial45PassWidth,old-next);
 if(old-next<RunShift)InterlockedIncrement(&Trial45PassClamp);
 if(draw<unsigned(old))InterlockedIncrement(&Trial45ParentRun);
 if(draw<unsigned(next))InterlockedIncrement(&Trial45CandidateRun);
 if(draw>=unsigned(next)&&draw<unsigned(old))InterlockedIncrement(&Trial45PassConverted);
 if(n==1||n%4096==0)Gameplay::LogFormat(L"sim-opportunity","eligible=%ld width=%ld converted=%ld parent_run=%ld candidate_run=%ld clamp=%ld scope_error=%ld rec_draws=%ld rec_wr=%ld rec_te=%ld rec_hb=%ld rec_legacy=%ld rec_invalid=%ld rec_adaptive=%ld",Trial45PassEligible,Trial45PassWidth,Trial45PassConverted,Trial45ParentRun,Trial45CandidateRun,Trial45PassClamp,Trial45PassScopeError,Trial45RecDraws,Trial45RecWR,Trial45RecTE,Trial45RecHB,Trial45RecLegacy,Trial45RecInvalid,Trial45RecAdaptiveChanged);
 SetLastError(err);
}
static void RecordReceiver(unsigned original,unsigned mapped,const unsigned* cumulative){
 if(!cumulative){InterlockedIncrement(&Trial45RecInvalid);return;}
 std::array<unsigned,8>c{};for(unsigned j=0;j<8;++j)c[j]=cumulative[j];
 const int which=Slot(mapped,c);
 if(which<0||Slot(original,c)<0){InterlockedIncrement(&Trial45RecInvalid);return;}
 InterlockedIncrement(&Trial45RecDraws);
 if(mapped!=original)InterlockedIncrement(&Trial45RecAdaptiveChanged);
 volatile LONG* dst=nullptr;
 switch(Group(which)){case 0:dst=&Trial45RecWR;break;case 1:dst=&Trial45RecTE;break;case 2:dst=&Trial45RecHB;break;case 3:dst=&Trial45RecLegacy;break;default:break;}
 if(dst)InterlockedIncrement(dst);else InterlockedIncrement(&Trial45RecInvalid);
}
// Save all volatile/nonvolatile GPRs, flags and x87/SSE/MXCSR. Native stack is not touched by C calls.
#define OPP_SAVE __asm pushfd __asm pushad __asm cld __asm mov ebp,esp __asm sub esp,210h __asm and esp,0fffffff0h __asm fxsave [esp]
#define OPP_RESTORE __asm fxrstor [esp] __asm mov esp,ebp __asm popad __asm popfd
__declspec(naked) void ClampGate(){
 OPP_SAVE
 __asm {push dword ptr[ebp+4] // ESI native quicksim context
        push dword ptr[ebp]   // EDI raw threshold before stock clamp
        call Capture
        add esp,8}
 OPP_RESTORE
 __asm {cmp esi,8e6a20h
        jne nativeClamp
        cmp edi,-4096
        jl nativeClamp
        cmp edi,4096
        jg nativeClamp
        sub edi,4
    nativeClamp:
        cmp edi,19h          // original displaced compare
        jge above
        jmp dword ptr[clampBelow] // stock 4078C1
    above:
        jmp dword ptr[clampAbove] // stock 4078C8
 }
}
__declspec(naked) void DrawGate(){
 OPP_SAVE
 __asm {push dword ptr[ebp+4] // ESI context
        push dword ptr[ebp]   // EDI clamped threshold
        push dword ptr[ebp+1ch] // EAX existing native draw
        call ObserveDraw
        add esp,12}
 OPP_RESTORE
 __asm {add esp,8            // exact stock cleanup
        cmp eax,edi          // exact original compare, successor setl DL
        jmp dword ptr[drawResume]}
}
#undef OPP_SAVE
#undef OPP_RESTORE
static bool Match(unsigned char* image,const unsigned char* p,const unsigned char* bytes,unsigned n){
 MEMORY_BASIC_INFORMATION m{};if(!VirtualQuery(p,&m,sizeof m)||m.AllocationBase!=image||m.State!=MEM_COMMIT||(m.Protect&(PAGE_NOACCESS|PAGE_GUARD)))return false;
 auto off=reinterpret_cast<std::uintptr_t>(p)-reinterpret_cast<std::uintptr_t>(m.BaseAddress);
 return n<=m.RegionSize&&off<=m.RegionSize-n&&!std::memcmp(p,bytes,n);
}
static bool Verify(unsigned char* image){
 return IsProcessorFeaturePresent(PF_XMMI_INSTRUCTIONS_AVAILABLE)&&Match(image,image+GateRva,ClampStock.data(),unsigned(ClampStock.size()))&&Match(image,image+GateRva+ClampStock.size(),DrawPathStock.data(),unsigned(DrawPathStock.size()));
}
static bool Write(unsigned char* p,const unsigned char* b,unsigned n){
 DWORD old=0,tmp=0;if(!VirtualProtect(p,n,PAGE_EXECUTE_READWRITE,&old))return false;
 std::memcpy(p,b,n);const bool ok=!std::memcmp(p,b,n)&&FlushInstructionCache(GetCurrentProcess(),p,n);
 return (VirtualProtect(p,n,old,&tmp)!=FALSE)&&ok;
}
static bool InstallAt(unsigned char* image){
 if(!Verify(image))return false;
 const auto base=reinterpret_cast<std::uintptr_t>(image);
 clampBelow=base+0x78c1;clampAbove=base+0x78c8;drawResume=base+0x78f3;
 const auto a=Jump(static_cast<std::uint32_t>(base+GateRva),static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&ClampGate)));
 const auto b=Jump(static_cast<std::uint32_t>(base+DrawRva),static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&DrawGate)));
 if(!Write(image+GateRva,a.data(),5)||!Write(image+DrawRva,b.data(),5)){
  const bool x=Write(image+GateRva,ClampStock.data(),5),y=Write(image+DrawRva,DrawStock.data(),5);
  Gameplay::LogFormat(L"sim-opportunity","installation failed, rollback=%u",unsigned(x&&y));return false;
 }
 Gameplay::LogComponent(L"sim-opportunity",L"install_ok sites=2 ordinary run threshold -4; WR1/WR2 -1 each, TE/HB +1 each; same native draw, clamp and receiver safeguards");
 return true;
}
static bool Install(unsigned char* image){return reinterpret_cast<std::uintptr_t>(image)==0x400000&&InstallAt(image);}
}
