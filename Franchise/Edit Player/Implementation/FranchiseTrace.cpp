#include <intrin.h>
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../Gameplay/Runtime/Diagnostics.h"
#include <detours.h>
#include <cstring>
#include <cwchar>

void RecordTopGeometry();
namespace {
using Dispatch = bool(__cdecl*)(unsigned, unsigned, const void*, const void*, void*);
Dispatch original = nullptr, franchise=nullptr;
volatile unsigned* selection=nullptr;
constexpr unsigned char franchiseSig[]={0x0f,0xb7,0x44,0x24,4,0x83,0xf8,0x1b,0x0f,0x87,0xdc,2,0,0,0xff,0x24,0x85,0x30,0x36,0x67,0};
constexpr unsigned char getter[]={0xa1,0x58,0x27,0x91,0,0xc3};
bool installed = false;
constexpr unsigned routerRva=0x24a1a0;
constexpr unsigned char expected[]={0x0f,0xb7,0x44,0x24,0x04,0x48,0x83,0xf8,0x15,0x0f,0x87,0xf4,0x01,0x00,0x00,0xff,0x24,0x85,0xa8,0xa3,0x64,0x00};


constexpr unsigned char querySig[]={0xa1,0x00,0xa6,0xe1,0x00,0x8b,0x15,0x04,0xa6,0xe1,0x00,0x83,0xec,0x0c,0x53,0x8b,0x5c,0x24,0x14,0x55,0x56,0x8b,0xf0,0x0f};

using Query=int(__cdecl*)(void*,const char*,...);
Query query=nullptr;



using NativeCommit=int(__cdecl*)(int);
NativeCommit nativeCommit=nullptr;
bool franchiseSelection=false;
bool franchiseEditor=false;
unsigned editorPlayer=0;

bool ReadMorale(unsigned player, unsigned& morale) {
    constexpr char sql[]="select 'ROMP' into \x85 from 'YALP' where ('DIGP' = \x85)\n";
    constexpr char countSql[]="select count(*) into \x82 from 'YALP' where ('DIGP' = \x85)\n";
    unsigned count=0;
    return query && !query(nullptr,countSql,&count,player) && count==1 &&
           !query(nullptr,sql,&morale,player) && morale<=127;
}

template<bool league>
bool __cdecl Record(unsigned selector,unsigned command,const void* a,const void* b,void* c) {
    unsigned screen=selector&65535;
    if(league && screen==7) franchiseSelection=true;
    if(!league && screen==14) franchiseSelection=false;
    if(!league && screen==17 && command==0x80000001) {
        franchiseEditor=franchiseSelection;
        editorPlayer=*selection;
    }
    const bool handled=(league?franchise:original)(selector,command,a,b,c);
    if(!league && screen==17 && command==0x80000002) {
        franchiseEditor=false;
        franchiseSelection=false;
        editorPlayer=0;
    }
    return handled;
}
}
Gameplay::ModuleResult EditPlayerMenuTraceTick(const Gameplay::ModuleContext& ctx) {
    using Gameplay::ModuleStatus;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6) return {ModuleStatus::Unsupported};
    if(installed) return {ModuleStatus::Active};
    auto* site=ctx.image+routerRva;
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(site,&m,sizeof(m)) || m.State!=MEM_COMMIT || m.AllocationBase!=ctx.image ||
       (m.Protect&(PAGE_GUARD|PAGE_NOACCESS)) || std::memcmp(site,expected,sizeof(expected)))
        return {ctx.startup?ModuleStatus::Pending:ModuleStatus::Failed,L"Verified menu selector signature unavailable"};

    auto* root=ctx.image+0x273340;
    auto* slot=ctx.image+0x512758;
    if(std::memcmp(root,franchiseSig,sizeof franchiseSig) ||
       std::memcmp(ctx.image+0x170a10,getter,sizeof getter) ||
       !VirtualQuery(slot,&m,sizeof m) || m.State!=MEM_COMMIT || (m.Protect!=PAGE_READWRITE && m.Protect!=PAGE_EXECUTE_READWRITE && m.Protect!=PAGE_WRITECOPY && m.Protect!=PAGE_READONLY && m.Protect!=PAGE_EXECUTE_WRITECOPY && m.Protect!=PAGE_EXECUTE_READ) ||
       m.AllocationBase!=ctx.image || reinterpret_cast<unsigned>(slot)!=0x912758u)
        return {ctx.startup?ModuleStatus::Pending:ModuleStatus::Failed,L"Selection trace signatures unavailable"};
    if(!std::memcmp(ctx.image+0x2b5eb0,querySig,sizeof querySig))
        query=reinterpret_cast<Query>(ctx.image+0x2b5eb0);
    else Gameplay::Log(L"League audit: query signature unavailable");
    selection=reinterpret_cast<volatile unsigned*>(slot);
    franchise=reinterpret_cast<Dispatch>(root);
    original=reinterpret_cast<Dispatch>(site);
    if(!query) return {ModuleStatus::Failed,L"Franchise player query signature unavailable"};
    if(DetourTransactionBegin()!=NO_ERROR) return {ModuleStatus::Failed};
    if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR ||
       DetourAttach(reinterpret_cast<PVOID*>(&original),Record<false>)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<PVOID*>(&franchise),Record<true>)!=NO_ERROR) {
        DetourTransactionAbort();
        return {ModuleStatus::Failed};
    }
    if(DetourTransactionCommit()!=NO_ERROR) return {ModuleStatus::Failed};
    installed=true;
    return {ModuleStatus::Active,L"Franchise and standalone editor context"};
}

int __cdecl TestCommit(int mode) {
    if(!installed) return 0;
    if(!franchiseEditor) return nativeCommit(mode);
    const unsigned player=editorPlayer;
    unsigned morale=0;
    if(mode!=1 || !player || player!=*selection || !ReadMorale(player,morale)) {
        Gameplay::Log(L"Franchise Edit: commit blocked, player context unavailable");
        return 0;
    }
    const int result=nativeCommit(mode);
    unsigned after=0;
    constexpr char sql[]="update 'YALP' set 'ROMP' = \x85 where ('DIGP' = \x85)\n";
    if(player!=*selection || !ReadMorale(player,after) ||
       (after!=morale && (query(nullptr,sql,morale,player) ||
                          !ReadMorale(player,after) || after!=morale))) {
        Gameplay::Log(L"Franchise Edit: morale verification failed");
    } else Gameplay::Log(L"Franchise Edit: native commit completed, morale preserved");
    return result;
}
void SetCommitTarget(unsigned char* p) { nativeCommit=reinterpret_cast<NativeCommit>(p); }
bool AppearanceTrialActive() { return installed && (franchiseEditor || franchiseSelection); }
