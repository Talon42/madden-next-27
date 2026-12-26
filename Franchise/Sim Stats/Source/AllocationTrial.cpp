#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstring>
#include "AllocationPatch.h"
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../Gameplay/Runtime/Diagnostics.h"
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
#include "InjuryTrace.inl"
#include "PassCallBalance.inl"
#endif

extern "C" {
    volatile LONG Trial76RoleHB1Draw=0,Trial76RoleRequested=0,Trial76RoleHB3=0,Trial76RoleHB2=0,Trial76RoleFallback=0;
}
namespace SimAllocationTrial {
namespace {
std::uintptr_t rStart,rEnd,pStart,pEnd,dStart,dEnd,resume,lookup,rng,rngObject,receiverTable,imageBase;
#ifdef MADDEN_NO_FULLBACK_SIM_TRIAL
std::uintptr_t rusherTable;
bool Assigned(const unsigned* result) {
    return result && *result!=0x7fffu && *result!=0xffffu && *result!=~0u;
}
unsigned* LookUpOffensiveSlot(SimAllocation::OffensiveSlot slot,unsigned team,void* sim,unsigned side) {
    unsigned* result;
    const unsigned formation=slot.formation,pos=slot.pos,depth=slot.depth;
    __asm {
        mov ebx,pos
        mov edi,depth
        mov edx,team
        mov ecx,formation
        mov eax,side
        mov esi,sim
        push eax
        push esi
        call dword ptr [lookup]
        add esp,8
        mov result,eax
    }
    return Assigned(result)?result:nullptr;
}
unsigned* __cdecl ResolveFullbackEvent(unsigned passing,unsigned team,void* sim,unsigned side) {
    using Draw=int(__cdecl*)(void*,int);
    const bool preferTE=passing &&
        reinterpret_cast<Draw>(rng)(*reinterpret_cast<void**>(rngObject),100)<50;
    auto* result=SimAllocation::FullbackReplacement<unsigned*>(passing!=0,preferTE,
        [&](SimAllocation::OffensiveSlot slot){return LookUpOffensiveSlot(slot,team,sim,side);});
    static LONG rushLogged=0, passLogged=0, fallbackLogged=0;
    if(result){
        auto* once=passing?&passLogged:&rushLogged;
        if(InterlockedCompareExchange(once,1,0)==0)
            Gameplay::LogFormat(L"no-fullback-sim","legacy FB %s routed to native position %u",
                passing?"target":"carry",result[1]);
    }else if(InterlockedCompareExchange(&fallbackLogged,1,0)==0){
        Gameplay::LogComponent(L"no-fullback-sim",L"No usable replacement in this personnel package; preserved native recovery path.");
    }
    return result;
}
#endif
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
std::uintptr_t adaptiveResume,hydrate,safetyPressureResume,roleLookupReturn;
int RawReceivingQuality(unsigned* p){
    if(!Assigned(p))return -1;
    auto* raw=reinterpret_cast<unsigned char*>(p);
    if(!raw[8]){
        __asm {
            mov ebx,p
            call dword ptr [hydrate]
        }
    }
    const auto* traits=reinterpret_cast<const short*>(raw+10);
    const int spd=traits[2],awr=traits[4],cth=traits[5];
    if(spd<0||spd>255||awr<0||awr>255||cth<0||cth>255)return -1;
    return SimAllocation::ReceivingQuality(cth,awr,spd);
}
// Exactly the native offensive package lookup, including its in-game availability.
// No substitute data: a sentinel, wrong pos or duplicated identity is not an alternate.
unsigned* __cdecl HBRushingRole(unsigned draw,const unsigned* cumulative,void* sim,unsigned team,unsigned side,unsigned caller){
    if(!SimAllocation::RushSelectionReturn(caller)||side!=0||!sim||!cumulative||team>31)return nullptr;
    std::array<unsigned,4> c{};for(unsigned i=0;i<c.size();++i)c[i]=cumulative[i];
    if(!SimAllocation::ValidRushingCutoffs(c)||draw>c[0]||draw>255)return nullptr;
    InterlockedIncrement(&Trial76RoleHB1Draw);
    const unsigned prefer=SimAllocation::HBRushAlternateDepth(draw,c);
    if(!prefer)return nullptr;
    InterlockedIncrement(&Trial76RoleRequested);
    unsigned selectedDepth=0;
    auto* chosen=SimAllocation::ResolveHBRushAlternate<unsigned*>(prefer,
        [&](SimAllocation::OffensiveSlot slot){
            auto* p=LookUpOffensiveSlot(slot,team,sim,side);
            if(slot.formation==2)selectedDepth=slot.depth;
            return p;
        },
        [](const unsigned* p,const unsigned* primary,bool verifyingPrimary){
            return Assigned(p)&&p[0]<0x7fffu&&p[1]==1&&
                (verifyingPrimary||(p!=primary&&p[0]!=primary[0]));
        });
    if(!chosen){InterlockedIncrement(&Trial76RoleFallback);return nullptr;}
    InterlockedIncrement(selectedDepth==2?&Trial76RoleHB3:&Trial76RoleHB2);
    return chosen;
}
unsigned __cdecl OriginalAdaptiveReceivingDraw(unsigned draw,const unsigned* cumulative,void* sim,unsigned team,unsigned side,unsigned caller){
    if(!SimAllocation::PassSelectionReturn(caller)||side!=0||!sim||!cumulative||team>31)return draw;
    std::array<unsigned,8> c{};for(unsigned i=0;i<c.size();++i)c[i]=cumulative[i];
    if(draw>c[2]||c[2]>256)return draw;
    auto* wr1=LookUpOffensiveSlot({0,3,0},team,sim,side);
    auto* wr2=LookUpOffensiveSlot({0,3,1},team,sim,side);
    auto* te=LookUpOffensiveSlot({0,4,0},team,sim,side);
    if(!wr1||!wr2||!te||wr1==wr2||wr1==te||wr2==te||wr1[0]==wr2[0]||wr1[0]==te[0]||wr2[0]==te[0]||wr1[1]!=3||wr2[1]!=3||te[1]!=4)return draw;
    const int w1=RawReceivingQuality(wr1),w2=RawReceivingQuality(wr2),t=RawReceivingQuality(te);
    if(w1<0||w2<0||t<0)return draw;
    const unsigned result=SimAllocation::RemapReceivingDraw(draw,c,t,w1,w2);
    static LONG once=0;
    if(result!=draw&&InterlockedCompareExchange(&once,1,0)==0)Gameplay::LogComponent(L"franchise-sim-player-allocation-trial",L"Adaptive TE/WR target selection exercised; native draw conserved.");
    return result;
}
unsigned __cdecl AdaptiveReceivingDraw(unsigned draw,const unsigned* cumulative,void* sim,unsigned team,unsigned side,unsigned caller){
    const unsigned result=OriginalAdaptiveReceivingDraw(draw,cumulative,sim,team,side,caller);
    if(SimAllocation::PassSelectionReturn(caller)&&side==0&&sim&&cumulative&&team<=31)
        SimOpportunity::RecordReceiver(draw,result,cumulative);
    return result;
}
unsigned* __cdecl SafetyPressure(unsigned* selected,void* sim){
    if(!Assigned(selected)||selected[1]!=12||!sim)return selected;
    const unsigned team=*reinterpret_cast<const unsigned*>(static_cast<const unsigned char*>(sim)+0x4a68);
    if(team>31)return selected;
    using Draw=int(__cdecl*)(void*,int);
    const auto pos=SimAllocation::SafetyPressureRole(reinterpret_cast<Draw>(rng)(*reinterpret_cast<void**>(rngObject),100));
    if(pos==12)return selected;
    auto* replacement=LookUpOffensiveSlot({0,pos,0},team,sim,1);
    if(!replacement||replacement[0]==selected[0]||replacement[1]!=pos)return selected;
    static LONG once=0;
    if(InterlockedCompareExchange(&once,1,0)==0)Gameplay::LogComponent(L"franchise-sim-player-allocation-trial",L"DT pressure opportunity reassigned to native safety.");
    return replacement;
}
__declspec(naked) void SafetyPressureDraw(){
    __asm {
        pushad
        push esi
        push eax
        call SafetyPressure
        add esp,8
        mov [esp+1ch],eax
        popad
        add esp,4
        mov ecx,esi
        mov [esp+18h],eax
        jmp dword ptr [safetyPressureResume]
    }
}
__declspec(naked) void AdaptiveDraw(){
    __asm {
        cmp ebp,dword ptr [rusherTable]
        jne checkReceivingDraw
        // Same verified argument extraction as the existing adaptive receiver gate.
        // At entry RNG args remain on stack, EAX is the original draw, ESI cutoffs.
        pushad
        mov edx,[esp+38h]
        sub edx,dword ptr [imageBase]
        push edx
        push dword ptr [esp+48h]
        push dword ptr [esp+48h]
        push dword ptr [esp+48h]
        push esi
        push eax
        call HBRushingRole
        add esp,18h
        test eax,eax
        jz role_original
        // Validated replacement pointer: emulate successful native row-0 lookup
        // return, using the exact original stack layout, not a second lookup.
        mov [esp+1ch],eax
        popad
        add esp,8
        mov edx,[esp+1ch]  // original offense-side argument
        mov ebx,1          // native HB1 row position
        mov edi,0          // native HB1 row depth
        mov esi,ebp        // native HB1 row descriptor
        mov ecx,0          // native HB1 row formation
        push edx           // same native lookup side arg
        mov edx,[esp+1ch]  // same native club
        push dword ptr [esp+18h] // same native sim arg
        jmp dword ptr [roleLookupReturn] // exact 0x4055, original CALL return
    role_original:
        popad              // NO mutation: original EAX/other regs restored
        jmp nativeDraw
    checkReceivingDraw:
        cmp ebp,dword ptr [receiverTable]
        jne nativeDraw
        pushad
        mov edx,[esp+38h]
        sub edx,dword ptr [imageBase]
        push edx
        push dword ptr [esp+48h]
        push dword ptr [esp+48h]
        push dword ptr [esp+48h]
        push esi
        push eax
        call AdaptiveReceivingDraw
        add esp,18h
        mov [esp+1ch],eax
        popad
    nativeDraw:
        mov edx,[esi]
        add esp,8
        xor ecx,ecx
        jmp dword ptr [adaptiveResume]
    }
}
#endif
__declspec(naked) void Influence(){
    __asm {
        mov ecx,eax
        sub ecx,[edx+edi*8+4]
        imul ecx,[esp+3ch]
        cmp ebp,dword ptr [rStart]
        jb pressure
        cmp ebp,dword ptr [rEnd]
        jae pressure
        cmp byte ptr [ebp],3
        jne done
        cmp edi,2
        jae done
        jmp strong
    pressure:
        cmp ebp,dword ptr [pStart]
        jb defense
        cmp ebp,dword ptr [pEnd]
        jb pressureStrong
    defense:
        cmp ebp,dword ptr [dStart]
        jb done
        cmp ebp,dword ptr [dEnd]
        jae done
        jmp strong
    pressureStrong:
        imul ecx,7
        sar ecx,2
        jmp done
    strong:
        lea ecx,[ecx+ecx*2]
        sar ecx,1
    done:
        jmp dword ptr [resume]
    }
}
// At the native CALL: EBX=KR position 21, EDI=depth 0, ECX=package 4,
// EDX=team, two native stack arguments. Return the same kind of player pointer.
__declspec(naked) void KickRole(){
    __asm {
        pushfd
        pushad
        mov eax,dword ptr [rngObject]
        push 100
        push dword ptr [eax]
        call dword ptr [rng]
        add esp,8
        cmp eax,30
        jae primary
        mov dword ptr [esp],1
        popad
        popfd
        push dword ptr [esp+8]
        push dword ptr [esp+8]
        call dword ptr [lookup]
        add esp,8
        test eax,eax
        je fallback
        cmp dword ptr [eax],7fffh
        je fallback
        cmp dword ptr [eax],0ffffh
        je fallback
        cmp dword ptr [eax],-1
        je fallback
        ret
    fallback:
        xor edi,edi
        mov ecx,4
        mov edx,[ebp+4a64h]
        mov ebx,15h
        jmp dword ptr [lookup]
    primary:
        popad
        popfd
        jmp dword ptr [lookup]
    }
}
// The common selection helper is also used by other pools. Only redirect the
// verified primary-HB and TE slots of the receiving table. Re-use native lookups.
__declspec(naked) void ReceiverRole(){
    __asm {
        pushfd
#ifdef MADDEN_NO_FULLBACK_SIM_TRIAL
        cmp ebx,2
        jne stockReceiverRotation
        test edi,edi
        jne stockReceiverRotation
        push eax
        mov eax,[esp+24h]
        sub eax,dword ptr [imageBase]
        cmp ebp,dword ptr [rusherTable]
        jne checkReceivingPool
        cmp ecx,0
        jne notLegacyRole
        cmp eax,0a5dch
        je legacyRush
        cmp eax,0a639h
        je legacyRush
        jmp notLegacyRole
    checkReceivingPool:
        cmp ebp,dword ptr [receiverTable]
        jne notLegacyRole
        cmp ecx,0
        jne notLegacyRole
        cmp eax,0a639h
        je legacyRush
        cmp eax,4fb1h
        je legacyCatch
        cmp eax,4ff3h
        je legacyCatch
        cmp eax,500bh
        je legacyCatch
        cmp eax,503fh
        je legacyCatch
        cmp eax,507bh
        je legacyCatch
        cmp eax,509ch
        je legacyCatch
    notLegacyRole:
        pop eax
        jmp stockReceiverRotation
    legacyRush:
        pop eax
        pushad
        xor ebp,ebp
        jmp handleLegacyRole
    legacyCatch:
        pop eax
        pushad
        mov ebp,1
    handleLegacyRole:
        // Re-use the same Sim Game state, club and offense flag.
        push dword ptr [esp+2ch]
        push dword ptr [esp+2ch]
        push edx
        push ebp
        call ResolveFullbackEvent
        add esp,10h
        test eax,eax
        je restoreOriginal
        mov [esp+1ch],eax
        popad
        popfd
        ret
    stockReceiverRotation:
#endif
        cmp ebp,dword ptr [receiverTable]
        jne original
        // Native helper shares the same receiver table on an occasional rush.
        // Four saved registers, two lookup args, and this call's return precede
        // its caller address; pushfd and the temporary EAX push add 8 bytes.
        push eax
        mov eax,[esp+24h]
        sub eax,dword ptr [imageBase]
        cmp eax,4fb1h
        je passCaller
        cmp eax,4ff3h
        je passCaller
        cmp eax,500bh
        je passCaller
        cmp eax,503fh
        je passCaller
        cmp eax,507bh
        je passCaller
        cmp eax,509ch
        je passCaller
        pop eax
        jmp original
    passCaller:
        pop eax
        cmp ebx,1
        je recognized
        cmp ebx,4
        jne original
    recognized:
        test edi,edi
        jne original
        test ecx,ecx
        jne original
        pushad
        mov eax,dword ptr [rngObject]
        push 100
        push dword ptr [eax]
        call dword ptr [rng]
        add esp,8
        mov ebx,[esp+10h]
        cmp ebx,4
        je teAlternate
        cmp eax,35
        jae restoreOriginal
        mov ecx,2
        mov edi,1
        cmp eax,12
        jae lookupAlternate
        mov edi,2
        jmp lookupAlternate
    teAlternate:
        cmp eax,24
        jae restoreOriginal
        mov ecx,3
        mov edi,1
    lookupAlternate:
        mov edx,[esp+14h]
        push dword ptr [esp+2ch]
        push dword ptr [esp+2ch]
        call dword ptr [lookup]
        add esp,8
        test eax,eax
        je restoreOriginal
        cmp dword ptr [eax],7fffh
        je restoreOriginal
        cmp dword ptr [eax],0ffffh
        je restoreOriginal
        cmp dword ptr [eax],-1
        je restoreOriginal
        mov [esp+1ch],eax
        popad
        popfd
        ret
    restoreOriginal:
        popad
    original:
        popfd
        jmp dword ptr [lookup]
    }
}
bool Match(unsigned char* image,const void* p,const void* expected,std::size_t len){
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(p,&m,sizeof m)||m.AllocationBase!=image||m.State!=MEM_COMMIT||
       (m.Protect&(PAGE_NOACCESS|PAGE_GUARD)))return false;
    const auto off=reinterpret_cast<std::uintptr_t>(p)-reinterpret_cast<std::uintptr_t>(m.BaseAddress);
    return len<=m.RegionSize&&off<=m.RegionSize-len&&!std::memcmp(p,expected,len);
}
}
Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& ctx){
    using S=Gameplay::ModuleStatus;using namespace SimAllocation;
    static bool active=false;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6)return {S::Unsupported};
    if(active)return {S::Active};
    if(!ctx.startup)return {S::Failed,L"Player allocation requires startup"};
    auto* image=ctx.image;auto* data=image+DataRva;auto* code=image+InfluenceRva;auto* kick=image+KickRoleRva;auto* receiver=image+ReceiverRoleRva;
    constexpr auto stock=ProfileStock();
    if(!Match(image,data,stock.data(),stock.size())||
       !Match(image,image+BuilderRva,Builder.data(),Builder.size())||
       !Match(image,code,InfluenceStock.data(),InfluenceStock.size())||
       !Match(image,kick,KickRoleStock.data(),KickRoleStock.size())||
       !Match(image,image+KickFormationRva,KickFormation.data(),KickFormation.size())||
       !Match(image,receiver,ReceiverRoleStock.data(),ReceiverRoleStock.size())||
       !Match(image,image+SelectorRva,SelectorStock.data(),SelectorStock.size())||
       !Match(image,image+SecondaryTEFormationRva,SecondaryTEFormation.data(),SecondaryTEFormation.size()))
        return {S::Pending,L"Waiting for exact native allocation rows and builder"};
    for(auto ret:PassSelectorReturns){
        const auto expected=ReceiverRedirect(static_cast<std::uint32_t>(ret-5),SelectorRva);
        if(!Match(image,image+ret-5,expected.data(),expected.size()))
            return {S::Pending,L"Waiting for exact passing selector call sites"};
    }
#ifdef MADDEN_NO_FULLBACK_SIM_TRIAL
    for(auto ret:RushSelectorReturns){
        const auto expected=ReceiverRedirect(static_cast<std::uint32_t>(ret-5),SelectorRva);
        if(!Match(image,image+ret-5,expected.data(),expected.size()))
            return {S::Pending,L"Waiting for the two exact rushing selector call sites"};
    }
#endif
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    auto* adaptive=image+AdaptiveDrawRva;auto* safetyPressure=image+SafetyPressureRva;
    if(!SimOpportunity::Verify(image))return {S::Pending,L"Waiting for exact quicksim ordinary run/pass clamp and draw"};
    if(!Match(image,adaptive,AdaptiveDrawStock.data(),AdaptiveDrawStock.size())||
       !Match(image,image+HydrateRva,HydrateStock.data(),HydrateStock.size())||
       !Match(image,image+LookupRva,LookupStock.data(),LookupStock.size())||
       !Match(image,image+RawTraitsRva,RawTraits,sizeof(RawTraits)-1)||
       !Match(image,safetyPressure-5,SafetyPressureStock.data(),SafetyPressureStock.size()))
        return {S::Pending,L"Waiting for exact adaptive receiver draw and raw skill layout"};
#endif
    unsigned formationMatches=0;
    for(unsigned i=0x494400;i+SecondaryHBFormation.size()<=KickFormationRva;++i)
        if(Match(image,image+i,SecondaryHBFormation.data(),SecondaryHBFormation.size()))++formationMatches;
    if(formationMatches!=1)return {S::Pending,L"Waiting for exact secondary HB formation"};
    constexpr auto candidate=ProfileCandidate();
    const auto base=reinterpret_cast<std::uintptr_t>(image);
    imageBase=base;receiverTable=base+DataRva;
#ifdef MADDEN_NO_FULLBACK_SIM_TRIAL
    rusherTable=base+RusherDataRva;
#endif
    rStart=base+0x494525;rEnd=base+0x494554;
    pStart=base+0x49459d;pEnd=base+0x49462e;
    dStart=base+0x494649;dEnd=base+0x494744;
    resume=base+InfluenceRva+InfluenceSpan;
    lookup=base+0x3dd0;rng=base+0x298620;rngObject=base+0x4e6a10;
    const auto jump=Redirect(static_cast<std::uint32_t>(base+InfluenceRva),
        static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&Influence)));
    const auto kj=KickRedirect(static_cast<std::uint32_t>(base+KickRoleRva+KickRoleCall),
        static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&KickRole)));
    const auto rj=ReceiverRedirect(static_cast<std::uint32_t>(base+ReceiverRoleRva),
        static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&ReceiverRole)));
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    adaptiveResume=base+AdaptiveDrawRva+AdaptiveDrawSpan;hydrate=base+HydrateRva;
    roleLookupReturn=base+ReceiverRoleRva+ReceiverRoleStock.size();
    const auto aj=AdaptiveJump(static_cast<std::uint32_t>(base+AdaptiveDrawRva),static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&AdaptiveDraw)));
    safetyPressureResume=base+SafetyPressureRva+SafetyPressureSpan;
    const auto sj=SafetyPressureJump(static_cast<std::uint32_t>(base+SafetyPressureRva),static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&SafetyPressureDraw)));
    DWORD ap=0,sp=0;
#endif
    DWORD dp=0,cp=0,kp=0,rp=0,tmp=0;
    if(!VirtualProtect(data,stock.size(),PAGE_READWRITE,&dp))return {S::Failed,L"Allocation table protection"};
    if(!VirtualProtect(code,InfluenceSpan,PAGE_EXECUTE_READWRITE,&cp)){
        VirtualProtect(data,stock.size(),dp,&tmp);return {S::Failed,L"Allocation influence protection"};
    }
    if(!VirtualProtect(kick+KickRoleCall,5,PAGE_EXECUTE_READWRITE,&kp)){
        VirtualProtect(data,stock.size(),dp,&tmp);VirtualProtect(code,InfluenceSpan,cp,&tmp);
        return {S::Failed,L"Kickoff role protection"};
    }
    if(!VirtualProtect(receiver,5,PAGE_EXECUTE_READWRITE,&rp)){
        VirtualProtect(kick+KickRoleCall,5,kp,&tmp);VirtualProtect(data,stock.size(),dp,&tmp);
        VirtualProtect(code,InfluenceSpan,cp,&tmp);return {S::Failed,L"Receiving role protection"};
    }
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    if(!VirtualProtect(adaptive,AdaptiveDrawSpan,PAGE_EXECUTE_READWRITE,&ap)){
        VirtualProtect(receiver,5,rp,&tmp);VirtualProtect(kick+KickRoleCall,5,kp,&tmp);VirtualProtect(data,stock.size(),dp,&tmp);VirtualProtect(code,InfluenceSpan,cp,&tmp);return {S::Failed,L"Adaptive draw protection"};
    }
    if(!VirtualProtect(safetyPressure,SafetyPressureSpan,PAGE_EXECUTE_READWRITE,&sp)){
        VirtualProtect(adaptive,AdaptiveDrawSpan,ap,&tmp);VirtualProtect(receiver,5,rp,&tmp);VirtualProtect(kick+KickRoleCall,5,kp,&tmp);VirtualProtect(data,stock.size(),dp,&tmp);VirtualProtect(code,InfluenceSpan,cp,&tmp);return {S::Failed,L"Safety pressure protection"};
    }
    std::memcpy(safetyPressure,sj.data(),sj.size());
    std::memcpy(adaptive,aj.data(),aj.size());
#endif
    std::memcpy(receiver,rj.data(),5);
    std::memcpy(kick+KickRoleCall,kj.data()+KickRoleCall,5);
    std::memcpy(data,candidate.data(),candidate.size());
    std::memcpy(code,jump.data(),InfluenceSpan);
    bool ok=!std::memcmp(data,candidate.data(),candidate.size())&&!std::memcmp(code,jump.data(),jump.size())&&
        FlushInstructionCache(GetCurrentProcess(),code,InfluenceSpan)&&
        !std::memcmp(kick,kj.data(),kj.size())&&FlushInstructionCache(GetCurrentProcess(),kick+KickRoleCall,5)&&
        !std::memcmp(receiver,rj.data(),rj.size())&&FlushInstructionCache(GetCurrentProcess(),receiver,5);
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    ok=ok&&!std::memcmp(adaptive,aj.data(),aj.size())&&FlushInstructionCache(GetCurrentProcess(),adaptive,AdaptiveDrawSpan)&&!std::memcmp(safetyPressure,sj.data(),sj.size())&&FlushInstructionCache(GetCurrentProcess(),safetyPressure,SafetyPressureSpan);
#endif
    auto rollback=[&](){
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
        if(VirtualProtect(safetyPressure,SafetyPressureSpan,PAGE_EXECUTE_READWRITE,&tmp)){
            std::memcpy(safetyPressure,SafetyPressureStock.data()+5,SafetyPressureSpan);FlushInstructionCache(GetCurrentProcess(),safetyPressure,SafetyPressureSpan);VirtualProtect(safetyPressure,SafetyPressureSpan,sp,&tmp);
        }
        if(VirtualProtect(adaptive,AdaptiveDrawSpan,PAGE_EXECUTE_READWRITE,&tmp)){
            std::memcpy(adaptive,AdaptiveDrawStock.data(),AdaptiveDrawSpan);FlushInstructionCache(GetCurrentProcess(),adaptive,AdaptiveDrawSpan);VirtualProtect(adaptive,AdaptiveDrawSpan,ap,&tmp);
        }
#endif
        if(VirtualProtect(receiver,5,PAGE_EXECUTE_READWRITE,&tmp)){
            std::memcpy(receiver,ReceiverRoleStock.data(),5);
            FlushInstructionCache(GetCurrentProcess(),receiver,5);
            VirtualProtect(receiver,5,rp,&tmp);
        }
        if(VirtualProtect(kick+KickRoleCall,5,PAGE_EXECUTE_READWRITE,&tmp)){
            std::memcpy(kick+KickRoleCall,KickRoleStock.data()+KickRoleCall,5);
            FlushInstructionCache(GetCurrentProcess(),kick+KickRoleCall,5);
            VirtualProtect(kick+KickRoleCall,5,kp,&tmp);
        }
        if(VirtualProtect(data,stock.size(),PAGE_READWRITE,&tmp)){
            std::memcpy(data,stock.data(),stock.size());VirtualProtect(data,stock.size(),dp,&tmp);
        }
        if(VirtualProtect(code,InfluenceSpan,PAGE_EXECUTE_READWRITE,&tmp)){
            std::memcpy(code,InfluenceStock.data(),InfluenceSpan);FlushInstructionCache(GetCurrentProcess(),code,InfluenceSpan);
            VirtualProtect(code,InfluenceSpan,cp,&tmp);
        }
    };
    const bool d=VirtualProtect(data,stock.size(),dp,&tmp)!=FALSE;
    const bool c=VirtualProtect(code,InfluenceSpan,cp,&tmp)!=FALSE;
    const bool k=VirtualProtect(kick+KickRoleCall,5,kp,&tmp)!=FALSE;
    const bool r=VirtualProtect(receiver,5,rp,&tmp)!=FALSE;
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    ok=(VirtualProtect(adaptive,AdaptiveDrawSpan,ap,&tmp)!=FALSE)&&ok;
    ok=(VirtualProtect(safetyPressure,SafetyPressureSpan,sp,&tmp)!=FALSE)&&ok;
#endif
    if(!ok||!d||!c||!k||!r){rollback();return {S::Failed,L"Allocation transaction failed"};}
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    if(!SimOpportunity::Install(image)){rollback();return {S::Failed,L"Opportunity balance transaction failed; do not run"};}
#endif
    active=true;
#ifdef MADDEN_SIM_POSITION_BALANCE_TRIAL
    if(!SimInjuryTrace::Install(image))Gameplay::LogComponent(L"injury-trace",L"Diagnostic trace not installed; native injury mechanics unchanged.");
    return {S::Active,L"SIM045 Opportunity: ordinary run threshold -4, WR1/2 -1 each, TE/HB +1 each; HB1 role remap and injury unchanged (test only)"};
#elif defined(MADDEN_NO_FULLBACK_SIM_TRIAL)
    return {S::Active,L"Quick Sim: legacy FB carries to RB; targets to RB/TE; other allocations kept"};
#else
    return {S::Active,L"WR target curve, HB2/HB3/TE2 receiving rotation, QB/FB carries, defensive skill influence and KR2 rotation (test only)"};
#endif
}
}
