// Opt-in Patch 6 trial; only already-picked rookies enter this pricing path.
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../Gameplay/Runtime/Diagnostics.h"
#include "RookieScale.h"
#include "RookieAutoSignScene.h"
#include "RookieSkipScene.h"
#include <cstdio>
#include <detours.h>
#include <intrin.h>
#include <cstring>
#include "ManualExtension.inl"

namespace RookieScaleTrial {
namespace {
using Quote=int (__cdecl*)(unsigned,unsigned,unsigned,unsigned,unsigned*,unsigned*,unsigned*);
using Offer=int (__cdecl*)(unsigned,unsigned,unsigned,unsigned,unsigned*,unsigned*,unsigned*);
using Clamp=int (__cdecl*)(unsigned,unsigned,unsigned,unsigned,unsigned*,unsigned*);
using BonusBound=int (__cdecl*)(unsigned,unsigned,unsigned,unsigned*);
using Query=int (__cdecl*)(int,const char*,...);
using Floor=int (__cdecl*)(unsigned,unsigned*);
using Allocate=void (__cdecl*)(unsigned,unsigned,unsigned,unsigned,unsigned*);
Quote nativeQuote=nullptr;
Offer nativeOffer=nullptr;
Clamp nativeClamp=nullptr;
BonusBound nativeBonusBound=nullptr;
Query query=nullptr;
Floor minimum=nullptr;
Allocate allocate=nullptr;
void* nativeUI=nullptr;
void* nativeTerm=nullptr;
constexpr char kPickQuery[]="select 'MNPD' into \x85 from 'LPRD' where ('DIGP' = \x85)\n";
constexpr char kCapQuery[]="select 'DACS' into \x85 and 'UMAS' into \x85 from 'IRLS'\n";

bool InDraftUI() {return *reinterpret_cast<const volatile unsigned*>(0x8af248)==2u;}
bool Fits(unsigned total,unsigned bonus,const unsigned (&floor)[4]){
    unsigned a[7]{};
    allocate(total,bonus,4,0,a);
    for(unsigned i=0;i<4;++i){
        if(a[i]<floor[i] || a[i]>65535 || a[i]+bonus/4>131071)return false;
    }
    return true;
}
RookieScale::Deal PickPrice(unsigned player){
    unsigned pick=511,cap=0,unit=0;
    if(player>=32767 || query(0,kPickQuery,&pick,player) || pick>=RookieScale::kSlots ||
        query(0,kCapQuery,&cap,&unit))return {};
    auto d=RookieScale::Price(pick+1,cap,unit);
    if(!d.total)return {};
    unsigned floor[4]{};
    for(unsigned i=0;i<4;++i)if(minimum(i,&floor[i]))return {};
    if(!Fits(d.total,d.bonus,floor)){
        // Keep the native backloaded schedule, increasing only the
        // below-minimum late picks enough for the four annual base floors.
        const unsigned hiBound=d.total+1024;
        if(hiBound>=262144 || !Fits(hiBound,d.bonus,floor))return {};
        unsigned lo=d.total+1,hi=hiBound;
        while(lo<hi){
            const unsigned mid=lo+(hi-lo)/2;
            if(Fits(mid,d.bonus,floor))hi=mid;else lo=mid+1;
        }
        d.total=lo;
    }
    return d;
}
#include "RookieAutoSign.inl"
bool QuoteCaller(std::uintptr_t site){
    return site==0x56274a || site==0x56326a || site==0x730414 ||
           site==0x72f944 || site==0x72fc07;
}
int __cdecl QuoteHook(unsigned player,unsigned bon,unsigned years,unsigned kind,
                       unsigned* outTotal,unsigned* outBonus,unsigned* outYears){
    if(QuoteCaller(reinterpret_cast<std::uintptr_t>(_ReturnAddress()))){
        const auto x=PickPrice(player);
        if(x.total){
            if(outTotal)*outTotal=x.total;
            if(outBonus)*outBonus=x.bonus;
            if(outYears)*outYears=4;
            return 0;
        }
    }
    return nativeQuote(player,bon,years,kind,outTotal,outBonus,outYears);
}
int __cdecl OfferHook(unsigned player,unsigned total,unsigned bonus,unsigned years,
                       unsigned* outTotal,unsigned* outBonus,unsigned* outYears){
    const auto site=reinterpret_cast<std::uintptr_t>(_ReturnAddress());
    if(InDraftUI() && (site==0x56290c || site==0x563443)){
        const auto x=PickPrice(player);
        if(x.total){
            if(outTotal)*outTotal=x.total;
            if(outBonus)*outBonus=x.bonus;
            if(outYears)*outYears=4;
            return 0;
        }
    }
    return nativeOffer(player,total,bonus,years,outTotal,outBonus,outYears);
}
int __cdecl ClampHook(unsigned total,unsigned bonus,unsigned years,unsigned pro,
                       unsigned* outTotal,unsigned* outBonus){
    if(InDraftUI() && reinterpret_cast<std::uintptr_t>(_ReturnAddress())==0x563475){
        const auto player=*reinterpret_cast<const volatile unsigned*>(0x8af250);
        const auto x=PickPrice(player);
        if(x.total){*outTotal=x.total;*outBonus=x.bonus;return 0;}
    }
    return nativeClamp(total,bonus,years,pro,outTotal,outBonus);
}
// The ordinary display control caps its displayed slider position at
// 40%, even though DROS can store the exact slot bonus. Match that
// control's upper bound to the fixed offer solely at rookie UI entry.
int __cdecl BonusBoundHook(unsigned total,unsigned years,unsigned pro,unsigned* bound){
    if(InDraftUI() && reinterpret_cast<std::uintptr_t>(_ReturnAddress())==0x5634f1 && bound){
        const auto player=*reinterpret_cast<const volatile unsigned*>(0x8af250);
        const auto x=PickPrice(player);
        if(x.total && x.total==total && years==4){*bound=x.bonus;return 0;}
    }
    return nativeBonusBound(total,years,pro,bound);
}
// The aggregate change callback is native EAX-based. Return without applying
// its proposed salary, bonus, term or tag delta only on the drafted UI.
__declspec(naked) void UIHook(){
    __asm {
        pushfd
        cmp dword ptr ds:[08af248h], 2
        jne stock
        popfd
        ret
    stock:
        popfd
        jmp dword ptr [nativeUI]
    }
}
// Stock passes the zero-based draft slot in ESI, and the three
// optional output pointers on the stack. Preserve the stock ABI.
__declspec(naked) void TermHook(){
    __asm {
        cmp esi, 224
        jae stock
        mov edx, dword ptr [esp+4]
        test edx, edx
        jz minterm
        mov dword ptr [edx], 4
    minterm:
        mov edx, dword ptr [esp+8]
        test edx, edx
        jz maxterm
        mov dword ptr [edx], 4
    maxterm:
        mov edx, dword ptr [esp+12]
        test edx, edx
        jz done
        mov dword ptr [edx], 4
    done:
        mov edx, 4
        xor eax, eax
        ret
    stock:
        jmp dword ptr [nativeTerm]
    }
}
bool Match(const void* p,const void* image,const unsigned char* pattern,std::size_t n){
    MEMORY_BASIC_INFORMATION r{};
    if(!VirtualQuery(p,&r,sizeof r)||r.AllocationBase!=image||r.State!=MEM_COMMIT ||
       (r.Protect&(PAGE_GUARD|PAGE_NOACCESS)))return false;
    const auto offset=reinterpret_cast<std::uintptr_t>(p)-reinterpret_cast<std::uintptr_t>(r.BaseAddress);
    return offset<=r.RegionSize && n<=r.RegionSize-offset && std::memcmp(p,pattern,n)==0;
}
}
bool RookieSceneEligible(){return AutoSign::Eligible();}
void RookieSceneActivated(unsigned char* scene){AutoSign::Activated(scene);}
bool RookieCoachManagementReady(){return AutoSign::hooksReady&&AutoSign::skipReady;}
bool RookieSkipSceneEligible(){return AutoSign::SkipEligible();}
void RookieSkipSceneActivated(unsigned char* scene){AutoSign::SkipActivated(scene);}
Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& c){
    using Gameplay::ModuleStatus;
    static bool installed;
    if(installed)return {ModuleStatus::Active};
    if(c.version!=Gameplay::GameVersion::UsPatch6 || reinterpret_cast<std::uintptr_t>(c.image)!=0x400000)
        return {ModuleStatus::Unsupported};
    const unsigned char qp[]={0x83,0xec,0x30,0x53,0x55,0x56,0x57};
    const unsigned char op[]={0x51,0xe8,0x2a,0x5a,0x0b,0x00,0x83,0xf8,0x01};
    const unsigned char cp[]={0x83,0xec,0x08,0x56,0x57,0x8b,0x7c,0x24,0x20};
    const unsigned char ui[]={0x51,0x56,0x57,0x8b,0xf8,0xa1,0x50,0xf2,0x8a,0x00};
    const unsigned char db[]={0xa1,0x00,0xa6,0xe1,0x00,0x8b,0x15};
    const unsigned char bb[]={0x51,0x8b,0x4c,0x24,0x10,0x57};
    const unsigned char tt[]={0x51,0x53,0x33,0xdb,0x83,0xfe,0x05};
    const unsigned char al[]={0x8b,0x54,0x24,0x08,0xdb,0x44,0x24,0x08};
    auto m=[&](unsigned a,const auto& bytes){
        return Match(reinterpret_cast<void*>(a),c.image,bytes,sizeof(bytes));
    };
    if(!m(0x72eff0,qp)||!m(0x570cd0,op)||!m(0x705320,cp)||!m(0x5636a0,ui)||
       !m(0x704c90,bb)||!m(0x6b5eb0,db)||!m(0x704d30,al)||!m(0x72e750,tt))
        return {ModuleStatus::Pending,L"Awaiting verified rookie gameplay code"};
    // The read-only service-floor helper belongs to the same verified image.
    MEMORY_BASIC_INFORMATION mr{};
    if(!VirtualQuery(reinterpret_cast<void*>(0x713d30),&mr,sizeof mr) || mr.AllocationBase!=c.image ||
       mr.State!=MEM_COMMIT || (mr.Protect&(PAGE_GUARD|PAGE_NOACCESS)))
        return {ModuleStatus::Pending};
    nativeQuote=reinterpret_cast<Quote>(0x72eff0);
    nativeOffer=reinterpret_cast<Offer>(0x570cd0);
    nativeClamp=reinterpret_cast<Clamp>(0x705320);
    nativeBonusBound=reinterpret_cast<BonusBound>(0x704c90);
    nativeUI=reinterpret_cast<void*>(0x5636a0);
    nativeTerm=reinterpret_cast<void*>(0x72e750);
    query=reinterpret_cast<Query>(0x6b5eb0);
    minimum=reinterpret_cast<Floor>(0x713d30);
    allocate=reinterpret_cast<Allocate>(0x704d30);
    if(DetourTransactionBegin()!=NO_ERROR)return {ModuleStatus::Failed};
    if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&nativeQuote),QuoteHook)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&nativeOffer),OfferHook)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&nativeClamp),ClampHook)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&nativeBonusBound),BonusBoundHook)!=NO_ERROR ||
       DetourAttach(&nativeUI,UIHook)!=NO_ERROR ||
       DetourAttach(&nativeTerm,TermHook)!=NO_ERROR){
        DetourTransactionAbort();
        return {ModuleStatus::Failed,L"Rookie hook transaction rejected"};
    }
    if(DetourTransactionCommit()!=NO_ERROR)return {ModuleStatus::Failed,L"Rookie hook transaction failed"};
    installed=true;
    // Independently attach the optional rookie UX; mismatch must never
    // disable the existing verified fixed-price or manual-extension system.
    const unsigned char val[]={0x83,0xec,0x6c,0x8a,0x8c,0x24,0x84,0,0,0};
    const unsigned char acc[]={0x81,0xec,0x84,0,0,0,0x53,0x55};

    const unsigned char pred[]={0x83,0xec,0x18,0x56,0x68,0xff,0x03,0,0};
    const unsigned char caller[]={0xe8,0xee,0xf3,0xff,0xff,0x8b,0x54,0x24,0x1c};
    const unsigned char assist[]={0x51,0xa1,0x1c,0x3f,0xda,0,0x85,0xc0,0x75,0x04};
    const unsigned char selected[]={0x51,0x3b,0x3d,0x20,0x3f,0xda,0,0x56};
    const unsigned char assistCaller[]={0xe8,0x25,0xf6,0xff,0xff,0x83,0xc4,0x04};
    const unsigned char selectedCaller[]={0xe8,0x94,0xfa,0xff,0xff,0x5f,0x5e,0xb0,0x01};
    if(m(0x72f770,val)&&m(0x72c170,acc)&&m(0x6406d0,pred)&&m(0x6412dd,caller)&&
       m(0x6408f0,assist)&&m(0x640d20,selected)&&m(0x6412c6,assistCaller)&&m(0x641287,selectedCaller)){
        AutoSign::validate=reinterpret_cast<AutoSign::Validate>(0x72f770);

        AutoSign::accept=reinterpret_cast<AutoSign::Accept>(0x72c170);
        AutoSign::stockPredicate=reinterpret_cast<AutoSign::Predicate>(0x6406d0);
        AutoSign::stockAssist=reinterpret_cast<AutoSign::Assist>(0x6408f0);
        AutoSign::stockSelected=reinterpret_cast<void*>(0x640d20);
        if(DetourTransactionBegin()==NO_ERROR){
            if(DetourUpdateThread(GetCurrentThread())==NO_ERROR&&
               DetourAttach(reinterpret_cast<void**>(&AutoSign::stockPredicate),AutoSign::AdvanceHook)==NO_ERROR&&
               DetourAttach(reinterpret_cast<void**>(&AutoSign::stockAssist),AutoSign::AssistHook)==NO_ERROR&&
               DetourAttach(&AutoSign::stockSelected,AutoSign::SelectedHook)==NO_ERROR)
                AutoSign::hooksReady=DetourTransactionCommit()==NO_ERROR;
            else DetourTransactionAbort();
        }
    }
    // Exact unused schedule-dispatch IDs 0x13/0x14, only emitted by the
    // hash-pinned scene8 confirmed Skip All loop. Stock IDs remain untouched.
    const unsigned char schedule[]={0x8b,0x44,0x24,0x04,0x05,0xff,0xff,0xff,0x7f,0x83,0xf8,0x11,0x57};
    const unsigned char scheduleStep[]={0xe8,0x99,0xfd,0xff,0xff,0xb0,0x01,0x5f,0xc3};
    if(AutoSign::hooksReady&&m(0x639b20,schedule)&&m(0x639b52,scheduleStep)){
        AutoSign::stockSchedule=reinterpret_cast<AutoSign::ScheduleDispatch>(0x639b20);
        if(DetourTransactionBegin()==NO_ERROR){
            if(DetourUpdateThread(GetCurrentThread())==NO_ERROR&&
               DetourAttach(reinterpret_cast<void**>(&AutoSign::stockSchedule),AutoSign::ScheduleHook)==NO_ERROR)
                AutoSign::skipReady=DetourTransactionCommit()==NO_ERROR;
            else DetourTransactionAbort();
        }
    }
    Gameplay::LogComponent(L"rookie-auto-sign",AutoSign::skipReady?
        L"Confirmed Skip All rookie preflight armed; awaiting exact schedule scene.":L"Stock direct offseason simulation retained.");
    Gameplay::LogComponent(L"rookie-auto-sign",AutoSign::hooksReady?
        L"Guarded Sign Draft Picks advance predicate armed; awaiting exact scene.":L"Stock rookie signing preserved.");
    Gameplay::LogComponent(L"manual-extension",ManualExtension::Install(c.image)?L"Manual human contract extension append policy armed; seven active years maximum.":L"Signature or attachment failed; stock contracts retained.");
    return {ModuleStatus::Active,L"Drafted rookies only: four years, fixed slot pay and bonus"};
}
}
