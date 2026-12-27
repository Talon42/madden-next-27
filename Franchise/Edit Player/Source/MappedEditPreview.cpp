#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../Gameplay/Runtime/Diagnostics.h"
#include <cstring>
#include <cstdint>

int __cdecl TestCommit(int);
void SetCommitTarget(unsigned char*);
Gameplay::ModuleResult CommitGuardTick(const Gameplay::ModuleContext& ctx) {
    using Status=Gameplay::ModuleStatus;
    static bool installed=false;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6) return {Status::Unsupported};
    if(installed) return {Status::Active};
    auto* site=ctx.image+0x24ce2e;
    constexpr unsigned char before[]={0x6a,0x01,0xe8,0x9b,0xf7,0xff,0xff,0x83,0xc4,0x04};
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(site,&m,sizeof m) || m.State!=MEM_COMMIT || m.AllocationBase!=ctx.image ||
       (m.Protect&(PAGE_GUARD|PAGE_NOACCESS)) ||
       reinterpret_cast<std::uintptr_t>(site)-reinterpret_cast<std::uintptr_t>(m.BaseAddress)+sizeof(before)>m.RegionSize ||
       std::memcmp(site,before,sizeof before))
        return {ctx.startup?Status::Pending:Status::Failed,L"Preview commit barrier could not match the native editor"};
    DWORD old=0;
    if(!VirtualProtect(site+2,5,PAGE_EXECUTE_READWRITE,&old))
        return {Status::Failed,L"Preview commit barrier could not be applied"};
    SetCommitTarget(ctx.image+0x24c5d0);
    const auto relative=reinterpret_cast<std::uintptr_t>(&TestCommit)-reinterpret_cast<std::uintptr_t>(site+7);
    static_assert(sizeof(relative)==4);
    std::memcpy(site+3,&relative,4);
    FlushInstructionCache(GetCurrentProcess(),site+2,5);
    DWORD unused=0;
    if(!VirtualProtect(site+2,5,old,&unused))
        Gameplay::Log(L"Editor preview: could not restore original page protection.");
    installed=true;
    return {Status::Active,L"Franchise commit guard"};
}
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../Gameplay/Runtime/Diagnostics.h"
#include <detours.h>
#include <wincrypt.h>
#include <cstring>
#include <cwchar>
#include <cstdio>
#include <initializer_list>
#include "../../../Rosters/Portraits/Source/PortraitBound.h"
#include "../../../Rosters/Portraits/Source/PortraitArchiveGuard.h"
#include "../../../Rosters/Portraits/Source/CoachTeamInfoLayout.h"
#include <tlhelp32.h>
#include "StableFeelingsNative.h"
namespace ManualExtension { bool ConsumeExtensionScene(unsigned,unsigned,unsigned*); bool FinishExtensionScene(const unsigned char*); void ObserveContractScene(unsigned,unsigned,const unsigned char*); }
#ifdef MADDEN_ROOKIE_SCALE_TRIAL
#include "../../../Franchise/Budgets/Source/RookieAutoSignScene.h"
#include "../../../Franchise/Budgets/Source/RookieCoachManagementScene.h"
#include "../../../Franchise/Budgets/Source/RookieSkipScene.h"
namespace RookieScaleTrial { bool RookieSceneEligible(); void RookieSceneActivated(unsigned char* clone); bool RookieCoachManagementReady(); bool RookieSkipSceneEligible(); void RookieSkipSceneActivated(unsigned char* clone); }
#endif
#ifdef MADDEN_FULLBACK_UI_TRIAL
#include "../../../Playbooks/Source/FullbackFantasyScene.h"
#include "BreakdownBacking.h"
namespace FullbackUiTrial { bool SceneEnabled(); }
#endif

#ifdef MADDEN_EDIT_MAP_DIAGNOSTIC
#include "CaptureEditorMap.h"
#endif

bool AppearanceTrialActive();
#ifdef MADDEN_FACE_RENDER_DIAGNOSTIC
#include "FaceRenderDiagnostic.h"
#endif
Gameplay::ModuleResult EditPlayerMenuTraceTick(const Gameplay::ModuleContext&);
static unsigned char* layoutBuffer=nullptr;
namespace {
#include "CanaryFingerprint.h"
using Load=void*(__cdecl*)(unsigned,unsigned);
Load fetchStock=nullptr;
bool hooked=false, enabled=false;
#ifndef MADDEN_EDIT_PLAYER_PRODUCTION
LONG loads=0;
#endif
constexpr unsigned char loaderSig[]={0x53,0x56,0x57,0x6a,0xff,0xe8,0xc6,0x6e,0x12,0,0x0f,0xb7,0x74,0x24,0x14,0xa1,0xa8,0x5a,0x92,0};
bool HasHash(const void* bytes,DWORD n,const unsigned char* expect) {
    HCRYPTPROV provider=0;
    HCRYPTHASH hash=0;
    bool ok=false;
    if(CryptAcquireContextW(&provider,nullptr,nullptr,PROV_RSA_AES,CRYPT_VERIFYCONTEXT) &&
       CryptCreateHash(provider,CALG_SHA_256,0,0,&hash)) {
        unsigned char actual[32]{};
        DWORD size=sizeof actual;
        __try {ok=CryptHashData(hash,static_cast<const BYTE*>(bytes),n,0) &&
                   CryptGetHashParam(hash,HP_HASHVAL,actual,&size,0) && size==sizeof actual &&
                   !std::memcmp(actual,expect,sizeof actual);}
        __except(EXCEPTION_EXECUTE_HANDLER) {ok=false;}
    }
    if(hash) CryptDestroyHash(hash);
    if(provider) CryptReleaseContext(provider,0);
    return ok;
}

// Verify fixed-layout compatible portrait archive at game startup, without editing it or
// adding any installed file. Stream the 161MB archive to avoid large x86 VA allocations.
bool VerifiedPortraitArchive(){
    wchar_t path[MAX_PATH]{};
    const DWORD length=GetModuleFileNameW(nullptr,path,MAX_PATH);
    if(!length||length>=MAX_PATH)return false;
    auto* leaf=wcsrchr(path,L'\\');
    if(!leaf||wcscpy_s(leaf+1,MAX_PATH-static_cast<size_t>(leaf+1-path),L"data0\\UIS_LIB_PLAYER_PORT.dat"))return false;
    const HANDLE file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_FLAG_SEQUENTIAL_SCAN,nullptr);
    if(file==INVALID_HANDLE_VALUE)return false;
    LARGE_INTEGER size{};
    const bool ok=GetFileSizeEx(file,&size)&&size.QuadPart>=0&&
      PortraitBound::VerifyMaskedArchive(static_cast<std::uint64_t>(size.QuadPart),
        [&](unsigned char* buffer,DWORD capacity,DWORD* got){return ReadFile(file,buffer,capacity,got,nullptr)!=FALSE;});
    CloseHandle(file);
    return ok;
}
// Exact native lookup seam: one Detours transaction, not two separate
// instruction-immediate writes. Every pre-existing process thread is
// enlisted; any open/enlist/attach/commit failure retains stock.
void* portraitClampStock=nullptr;
void* portraitClampContinue=reinterpret_cast<void*>(0x5703ac);
const unsigned portraitRawMaximum=PortraitBound::Max;
__declspec(naked) void PortraitClampHook(){
    __asm {
        inc eax
        cmp eax, dword ptr [portraitRawMaximum]
        mov dword ptr ds:[0x8afde4],ecx
        mov dword ptr ds:[0x8afdec],eax
        jbe portraitDone
        push edx
        mov edx,dword ptr [portraitRawMaximum]
        mov dword ptr ds:[0x8afdec],edx
        pop edx
    portraitDone:
        jmp dword ptr [portraitClampContinue]
    }
}
struct PortraitThreads {
    HANDLE handles[128]{};
    DWORD ids[128]{};
    unsigned used=0;
    ~PortraitThreads(){for(unsigned i=0;i<used;++i)CloseHandle(handles[i]);}
};
bool OpenPortraitThreads(PortraitThreads& t){
    const DWORD pid=GetCurrentProcessId(),self=GetCurrentThreadId();
    const HANDLE snap=CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD,0);
    if(snap==INVALID_HANDLE_VALUE)return false;
    THREADENTRY32 e{};e.dwSize=sizeof e;
    bool ok=Thread32First(snap,&e)!=FALSE;
    if(ok)do{
        if(e.th32OwnerProcessID==pid&&e.th32ThreadID!=self){
            if(t.used>=128){ok=false;break;}
            HANDLE h=OpenThread(THREAD_SUSPEND_RESUME|THREAD_GET_CONTEXT|THREAD_SET_CONTEXT|THREAD_QUERY_INFORMATION,FALSE,e.th32ThreadID);
            if(!h){ok=false;break;}
            t.ids[t.used]=e.th32ThreadID;t.handles[t.used++]=h;
        }
        e.dwSize=sizeof e;
    }while(Thread32Next(snap,&e)!=FALSE);
    if(ok&&GetLastError()!=ERROR_NO_MORE_FILES)ok=false;
    CloseHandle(snap);
    return ok;
}
bool AttachPortraitClamp(void* site){
    PortraitThreads t{};
    if(!OpenPortraitThreads(t))return false;
    portraitClampStock=site;
    LONG rc=DetourTransactionBegin();
    if(rc!=NO_ERROR)return false;
    // Construct the trampoline before enlisting other threads, then use
    // the single commit to publish the one guarded branch.
    rc=DetourAttach(reinterpret_cast<PVOID*>(&portraitClampStock),PortraitClampHook);
    if(rc==NO_ERROR)rc=DetourUpdateThread(GetCurrentThread());
    for(unsigned i=0;i<t.used&&rc==NO_ERROR;++i)rc=DetourUpdateThread(t.handles[i]);
    if(rc!=NO_ERROR){DetourTransactionAbort();return false;}
    return DetourTransactionCommit()==NO_ERROR;
}
void MaybeApplyPortraitBound(const Gameplay::ModuleContext& ctx){
    static bool attempted=false;
    if(attempted||!ctx.startup)return;
    auto* site=ctx.image+0x17038f;
    MEMORY_BASIC_INFORMATION m{};
    if(reinterpret_cast<std::uintptr_t>(ctx.image)!=0x400000||
       !VirtualQuery(site,&m,sizeof m)||m.State!=MEM_COMMIT||m.AllocationBase!=ctx.image||
       (m.Protect&(PAGE_GUARD|PAGE_NOACCESS))||
       reinterpret_cast<std::uintptr_t>(site)-reinterpret_cast<std::uintptr_t>(m.BaseAddress)+sizeof PortraitBound::StockCode>m.RegionSize||
       std::memcmp(site,PortraitBound::StockCode,sizeof PortraitBound::StockCode))return;
    attempted=true;
    if(!VerifiedPortraitArchive()){
        Gameplay::Log(L"Portrait bound: masked portrait layout or immutable bytes mismatch; native 1910 unchanged.");
        return;
    }
    if(!AttachPortraitClamp(site)){
        Gameplay::Log(L"Portrait bound: guarded native detour transaction failed; native 1910 unchanged.");
        return;
    }
    Gameplay::LogFormat(L"portrait-bound","compatible masked archive count=%u native raw max=%u guarded detour active",
        PortraitBound::Count,PortraitBound::Max);
}

#include "Flow.inc"
#include "TeamManagementBacking.h"
#include "TeamManagementCap.h"
#ifdef MADDEN_EDIT_PLAYER_PRODUCTION
#include "ReadOnlyNames.inc"
#endif
void* __cdecl OpenStockOrPreview(unsigned group,unsigned scene) {
    auto* stock=static_cast<unsigned char*>(fetchStock(group,scene));
    group &= 65535;
    scene &= 65535;
    // Exact stock Team Information scene: shift the coach sprite only.
    if(CoachTeamInfoLayout::Scope(group,scene) && stock) {
        MEMORY_BASIC_INFORMATION mem{};
        if(!VirtualQuery(stock,&mem,sizeof mem)||mem.State!=MEM_COMMIT||
           (mem.Protect&(PAGE_GUARD|PAGE_NOACCESS))) return stock;
        const auto offset=reinterpret_cast<std::uintptr_t>(stock)-reinterpret_cast<std::uintptr_t>(mem.BaseAddress);
        if(offset>mem.RegionSize || CoachTeamInfoLayout::Size>mem.RegionSize-offset ||
           !HasHash(stock,static_cast<DWORD>(CoachTeamInfoLayout::Size),CoachTeamInfoLayout::Hash)) return stock;
        auto* dst=static_cast<unsigned char*>(HeapAlloc(GetProcessHeap(),0,CoachTeamInfoLayout::Size));
        if(!dst) return stock;
        std::memcpy(dst,stock,CoachTeamInfoLayout::Size);
        if(!CoachTeamInfoLayout::Patch(group,scene,dst,CoachTeamInfoLayout::Size)) {
            HeapFree(GetProcessHeap(),0,dst);
            return stock;
        }
        return dst;
    }
#ifdef MADDEN_ROOKIE_SCALE_TRIAL
    // Two exact stock routes share the Coach Management child graph.
    if(RookieCoachManagementScene::Route(group,scene) && RookieScaleTrial::RookieCoachManagementReady() && stock) {
        MEMORY_BASIC_INFORMATION mem{};
        if(!VirtualQuery(stock,&mem,sizeof mem) || mem.State!=MEM_COMMIT ||
           (mem.Protect&(PAGE_GUARD|PAGE_NOACCESS))) return stock;
        const auto offset=reinterpret_cast<std::uintptr_t>(stock)-reinterpret_cast<std::uintptr_t>(mem.BaseAddress);
        if(offset>mem.RegionSize || RookieCoachManagementScene::Size>mem.RegionSize-offset ||
           !HasHash(stock,static_cast<DWORD>(RookieCoachManagementScene::Size),RookieCoachManagementScene::Hash)) return stock;
        auto* dst=static_cast<unsigned char*>(HeapAlloc(GetProcessHeap(),0,RookieCoachManagementScene::Size));
        if(!dst) return stock;
        std::memcpy(dst,stock,RookieCoachManagementScene::Size);
        if(!RookieCoachManagementScene::Patch(dst,RookieCoachManagementScene::Size)) {
            HeapFree(GetProcessHeap(),0,dst);
            return stock;
        }
        return dst;
    }
    // Exact offseason schedule scene; only the confirmed Skip All route.
    if(group==16 && scene==8 && RookieScaleTrial::RookieSkipSceneEligible() && stock) {
        MEMORY_BASIC_INFORMATION mem{};
        if(!VirtualQuery(stock,&mem,sizeof mem) || mem.State!=MEM_COMMIT ||
           (mem.Protect&(PAGE_GUARD|PAGE_NOACCESS))) return stock;
        const auto offset=reinterpret_cast<std::uintptr_t>(stock)-reinterpret_cast<std::uintptr_t>(mem.BaseAddress);
        if(offset>mem.RegionSize || RookieSkipScene::Size>mem.RegionSize-offset ||
           !HasHash(stock,static_cast<DWORD>(RookieSkipScene::Size),RookieSkipScene::Hash)) return stock;
        auto* dst=static_cast<unsigned char*>(HeapAlloc(GetProcessHeap(),HEAP_ZERO_MEMORY,RookieSkipScene::PatchedSize));
        if(!dst) return stock;
        std::memcpy(dst,stock,RookieSkipScene::Size);
        if(!RookieSkipScene::Patch(dst,RookieSkipScene::PatchedSize)) {
            HeapFree(GetProcessHeap(),0,dst);
            return stock;
        }
        RookieScaleTrial::RookieSkipSceneActivated(dst);
        return dst;
    }
    // The off-season Sign Draft Picks scene is the only automatic rookie
    // signing UI route. Native stock and all other scenes remain unchanged.
    if(group==16 && scene==14 && RookieScaleTrial::RookieSceneEligible() && stock) {
        MEMORY_BASIC_INFORMATION mem{};
        if(!VirtualQuery(stock,&mem,sizeof mem) || mem.State!=MEM_COMMIT ||
           (mem.Protect&(PAGE_GUARD|PAGE_NOACCESS))) return stock;
        const auto offset=reinterpret_cast<std::uintptr_t>(stock)-reinterpret_cast<std::uintptr_t>(mem.BaseAddress);
        if(offset>mem.RegionSize || RookieAutoSignScene::Size>mem.RegionSize-offset ||
           !HasHash(stock,static_cast<DWORD>(RookieAutoSignScene::Size),RookieAutoSignScene::Hash)) return stock;
        auto* dst=static_cast<unsigned char*>(HeapAlloc(GetProcessHeap(),HEAP_ZERO_MEMORY,RookieAutoSignScene::PatchedSize));
        if(!dst) return stock;
        std::memcpy(dst,stock,RookieAutoSignScene::Size);
        if(!RookieAutoSignScene::Patch(dst,RookieAutoSignScene::PatchedSize)) {
            HeapFree(GetProcessHeap(),0,dst);
            return stock;
        }
        RookieScaleTrial::RookieSceneActivated(dst);
        return dst;
    }
#endif
    ManualExtension::ObserveContractScene(group,scene,stock);
    // Observation only. No replacement data, no new allocation, no
    // relocation or descriptor edits, no release callback detour.
    if(group==12&&scene==1){
        unsigned year=0;
        if(ManualExtension::ConsumeExtensionScene(group,scene,&year)){
            const bool ok=ManualExtension::FinishExtensionScene(stock);
            Gameplay::LogFormat(L"manual-extension","stock negotiation scene 12/1 table scope=%u season=%u",ok?1u:0u,year);
        }
    }
#ifdef MADDEN_FULLBACK_UI_TRIAL
    const bool breakdown=(group==3 && scene==18) || (group==4 && scene==10) || (group==7 && scene==4);
    if(stock && breakdown && FullbackUiTrial::SceneEnabled()) {
        MEMORY_BASIC_INFORMATION mem{};
        if(!VirtualQuery(stock,&mem,sizeof mem) || mem.State!=MEM_COMMIT ||
           (mem.Protect&(PAGE_GUARD|PAGE_NOACCESS)) ||
           FullbackUi::BreakdownSize>mem.RegionSize-static_cast<size_t>(stock-static_cast<unsigned char*>(mem.BaseAddress)) ||
           !HasHash(stock,FullbackUi::BreakdownSize,FullbackUi::BreakdownHash)) return stock;
        auto* dst=static_cast<unsigned char*>(HeapAlloc(GetProcessHeap(),0,FullbackUi::BreakdownSize));
        if(!dst) return stock;
        std::memcpy(dst,stock,FullbackUi::BreakdownSize);
        if(!FullbackUi::HideBreakdownRow(dst,FullbackUi::BreakdownSize)) {
            HeapFree(GetProcessHeap(),0,dst);
            return stock;
        }
        Gameplay::LogComponent(L"fullback-ui-test",BreakdownBacking::Patch(dst,FullbackUi::BreakdownSize)?L"Roster Breakdown: removed orphan FB fill only":L"Roster Breakdown: orphan fill signature mismatch, stock retained");
        Gameplay::LogComponent(L"fullback-ui-test",L"Roster Breakdown: bypassed only FB presentation row.");
        return dst;
    }
    if(stock && group==3 && scene==30 && FullbackUiTrial::SceneEnabled()) {
        MEMORY_BASIC_INFORMATION mem{};
        if(!VirtualQuery(stock,&mem,sizeof mem) || mem.State!=MEM_COMMIT ||
           (mem.Protect&(PAGE_GUARD|PAGE_NOACCESS)) ||
           FullbackUi::FantasySize>mem.RegionSize-static_cast<size_t>(stock-static_cast<unsigned char*>(mem.BaseAddress)) ||
           !HasHash(stock,FullbackUi::FantasySize,FullbackUi::FantasyHash)) return stock;
        auto* dst=static_cast<unsigned char*>(HeapAlloc(GetProcessHeap(),0,FullbackUi::FantasyPatchedSize));
        if(!dst) return stock;
        std::memcpy(dst,stock,FullbackUi::FantasySize);
        if(!FullbackUi::HideFantasySummary(dst,FullbackUi::FantasyPatchedSize)) {
            HeapFree(GetProcessHeap(),0,dst);
            return stock;
        }
        Gameplay::LogComponent(L"fullback-ui-test",L"Fantasy Draft only: retired FB summary presentation.");
        return dst;
    }
#endif
#ifdef MADDEN_EDIT_PLAYER_PRODUCTION
    if(enabled && stock && group==7 && scene==11 && AppearanceTrialActive()) {
        MEMORY_BASIC_INFORMATION mem{};
        if(!VirtualQuery(stock,&mem,sizeof mem) || mem.State!=MEM_COMMIT ||
           mem.Protect!=PAGE_READWRITE ||
           infoSize>mem.RegionSize-static_cast<size_t>(stock-static_cast<unsigned char*>(mem.BaseAddress)) ||
           !HasHash(stock,static_cast<DWORD>(infoSize),infoSha)) {
            Gameplay::Log(L"Franchise Edit Player: name controls not locked (Information scene mismatch)");
            return stock;
        }
        // Never mutate the shared Information asset used by standalone Create/Edit.
        auto* dst=static_cast<unsigned char*>(HeapAlloc(GetProcessHeap(),0,infoSize));
        if(!dst) return stock;
        std::memcpy(dst,stock,infoSize);
        ApplyReadOnlyNames(dst);
        return dst;
    }
#endif
    if(enabled && stock && group==7 && scene==5 && AppearanceTrialActive()) {
        static constexpr unsigned char expected[]={220,232,188,77,87,188,3,17,22,172,206,171,251,8,186,242,56,174,217,27,4,49,200,192,149,240,198,74,146,162,4,117};
        MEMORY_BASIC_INFORMATION mem{};
        if(VirtualQuery(stock+0x57c00,&mem,sizeof mem) && mem.State==MEM_COMMIT && mem.Protect==PAGE_READWRITE &&
           stock+0x5a210<=static_cast<unsigned char*>(mem.BaseAddress)+mem.RegionSize && HasHash(stock,371154,expected)) {
            {static constexpr unsigned char bytes[]={16,8,0,0,0,64}; std::memcpy(stock+368975,bytes,sizeof bytes);}
            {static constexpr unsigned char bytes[]={16,8,0,0,0,64}; std::memcpy(stock+369011,bytes,sizeof bytes);}
            {static constexpr unsigned char bytes[]={16,8,0,0,0,64}; std::memcpy(stock+369113,bytes,sizeof bytes);}
            Gameplay::Log(L"Franchise Edit Player: patched three tab activation gates");
        } else Gameplay::Log(L"Franchise Edit Player: editor scene already loaded or signature unavailable");
        return stock;
    }
    if(!enabled || !stock || !((group==16 && scene==7)||(group==7 && scene==14))) return stock;
#ifndef MADDEN_EDIT_PLAYER_PRODUCTION
    const LONG n=InterlockedIncrement(&loads);

    wchar_t msg[192]{};
    swprintf_s(msg,L"TopPreview %llu load=%ld group=%u/%u buffer=%p",GetTickCount64(),n,group,scene,stock);
    Gameplay::Log(msg);
#endif
    MEMORY_BASIC_INFORMATION m{};
    auto* first=stock+0x9ce1d;
    if(!VirtualQuery(first,&m,sizeof m) || m.State!=MEM_COMMIT ||
       m.Protect!=PAGE_READWRITE ||
       stock+0xae1a1>static_cast<unsigned char*>(m.BaseAddress)+m.RegionSize ||
       !HasHash(stock,stockSize,stockSha)) {
        Gameplay::Log(L"Franchise Edit Player: unchanged menu (asset mismatch or already loaded)");
        return stock;
    }
    if(group==16) {
        auto* dst=static_cast<unsigned char*>(HeapAlloc(GetProcessHeap(),HEAP_ZERO_MEMORY,topSize));
        if(!dst) return stock;
        // Scene pointers can survive a menu transition. Keep each supplied buffer alive for the process.
        std::memcpy(dst,stock,stockSize);
        ApplyTop(dst);
        const bool backingReady=TeamManagementBacking::Patch(dst,topSize);
        Gameplay::Log(backingReady?L"Team Management: full-width tab backing applied before native relocation":L"Team Management: tab backing stock fallback (clone signature mismatch)");
        if(backingReady) Gameplay::Log(TeamManagementCap::Patch(dst,topSize)?L"Team Management: legacy red tab end cap hidden":L"Team Management: legacy cap guard mismatch, stock retained");

        Gameplay::Log(L"Franchise Edit Player: loaded Team Management actions");
        return dst;
    }
    #include "Cancel.inc"
    Gameplay::Log(group==16?L"Popup layout: installed guarded mode-1 Franchise Edit":
                            L"Popup layout: suppressed standalone index 8 candidate");
    return stock;
}
}
Gameplay::ModuleResult LabelTraceTick(const Gameplay::ModuleContext& ctx) {
    using S=Gameplay::ModuleStatus;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6) return {S::Unsupported};
    MaybeApplyPortraitBound(ctx);
    if(enabled) return {S::Active};
    const auto context=EditPlayerMenuTraceTick(ctx);
    if(context.status!=S::Active) return context;
    auto* target=ctx.image+0x1750b0;
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(target,&m,sizeof m) || m.State!=MEM_COMMIT || m.AllocationBase!=ctx.image ||
       (m.Protect&(PAGE_GUARD|PAGE_NOACCESS)) || std::memcmp(target,loaderSig,sizeof loaderSig))
        return {ctx.startup?S::Pending:S::Failed,L"Native scene-loader signature unavailable; kept original"};
    const auto guard=CommitGuardTick(ctx);
    if(guard.status!=S::Active) return guard;
    if(!hooked) {

        fetchStock=reinterpret_cast<Load>(target);
        auto rc=DetourTransactionBegin();
        if(rc!=NO_ERROR) return {S::Failed,L"Could not start preview setup"};
        rc=DetourUpdateThread(GetCurrentThread());
        if(rc==NO_ERROR) rc=DetourAttach(reinterpret_cast<PVOID*>(&fetchStock),OpenStockOrPreview);
        if(rc!=NO_ERROR){DetourTransactionAbort();return {S::Failed,L"Could not attach preview scene adapter"};}
        if(DetourTransactionCommit()!=NO_ERROR) return {S::Failed,L"Could not activate preview scene adapter"};
        hooked=true;
    }
    enabled=true;
    Gameplay::Log(StableFeelings::Install(ctx.image)?L"Player Feelings: stable phrase selection; native RNG continuity":L"Player Feelings: stock fallback (native signature or install guard)");
#ifdef MADDEN_EDIT_MAP_DIAGNOSTIC
    CaptureEditorMap(ctx);
#endif
#ifdef MADDEN_FACE_RENDER_DIAGNOSTIC
    FaceRenderDiagnostic::Attach(ctx);
#endif
#ifndef MADDEN_EDIT_PLAYER_PRODUCTION
    for(unsigned rva:{0x273340u,0x170a10u,0x2dc77fu,0x2dc797u,0x2dc7afu,0x2dc7c7u,0x2dc7dfu}) {
        wchar_t line[160]{};
        swprintf_s(line,L"TopPreview signature %X ",rva);
        for(unsigned j=0;j<24;++j) {
            wchar_t pair[4]{};
            swprintf_s(pair,L"%02X",ctx.image[rva+j]);
            wcscat_s(line,pair);
        }
        Gameplay::Log(line);
    }
#endif
    return {S::Active,L"Franchise Edit Player: appearance, equipment, ratings and guarded positions"};
}



void RecordTopGeometry() {
    static unsigned samples=0;
    static ULONGLONG prev=0;
    auto* p=layoutBuffer;
    if(!p || samples>=12 || GetTickCount64()-prev<250) return;
    prev=GetTickCount64();
    ++samples;
    auto val=[p](unsigned pos){float x;std::memcpy(&x,p+pos,4);return static_cast<double>(x);};
    wchar_t msg[240]{};
    swprintf_s(msg,L"TopGeometry buffer sample %u parent x=%.2g scale=%.3g Progression x=%.5g width=%.5g Edit x=%.5g width=%.5g marker=%.5g",
        samples,val(0x5abfc+8),val(0x5abfc+44),val(0x5b954+8),val(0x5b954+0xbc),val(0x5d694+8),val(0x5d694+0xbc),val(0x5abfc+0x12c));
    Gameplay::Log(msg);
}
