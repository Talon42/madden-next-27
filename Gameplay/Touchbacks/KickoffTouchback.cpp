#include "TouchbackRule.h"
#include "../Runtime/ModuleRegistry.h"
#include <detours.h>
#include <cstring>
static void* resolveDown;
static volatile LONG touchback35;
static bool touchbackHookActive;

static void __cdecl AfterDown(unsigned char* result) {
    if (!InterlockedCompareExchange(&touchback35,0,0) || !result) return;
    const auto base = reinterpret_cast<const unsigned char*>(GetModuleHandleW(nullptr));
    const auto state = *reinterpret_cast<const unsigned char* const*>(base+0x510a20);
    if (!state) return;
    unsigned int down, pre, flags, longitudinal;
    std::memcpy(&down,state+0x40,4);
    std::memcpy(&pre,state+0x10,4);
    std::memcpy(&flags,result+0x14,4);
    std::memcpy(&longitudinal,result+8,4);
    const auto changed = Touchbacks::TouchbackSpot(35,down,pre,result[0x18],flags,longitudinal);
    if (changed != longitudinal) std::memcpy(result+8,&changed,4);
}

static __declspec(naked) void ResolveWrapper() {
    __asm {
        push edi
        call dword ptr [resolveDown]
        pushfd
        pushad
        mov eax, [esp+36]
        push eax
        call AfterDown
        add esp, 4
        popad
        popfd
        lea esp, [esp+4]
        ret
    }
}

static bool SetupTouchback(unsigned char* base) {


    if (touchbackHookActive) return true;
    auto entry=base+0x32d60;
    auto caller=base+0x33457;
    MEMORY_BASIC_INFORMATION mb={}, mb2={};
    const unsigned char p[]={0x83,0xec,0x14,0x53,0x56,0x8b,0xf0,0xe8};
    const unsigned char q[]={0x8d,0x44,0x24,0x08,0xe8,0x00,0xf9,0xff,0xff,0xe8,0x2b,0x14,0x0f,0x00};
    if (!VirtualQuery(entry,&mb,sizeof mb) || !VirtualQuery(caller,&mb2,sizeof mb2) ||
        mb.AllocationBase!=base || mb2.AllocationBase!=base || mb.State!=MEM_COMMIT || mb2.State!=MEM_COMMIT ||
        (mb.Protect & (PAGE_GUARD|PAGE_NOACCESS)) || (mb2.Protect & (PAGE_GUARD|PAGE_NOACCESS)) ||
        (mb.Protect & 0xff)==PAGE_EXECUTE || (mb2.Protect & 0xff)==PAGE_EXECUTE) return false;
    if (std::memcmp(entry,p,sizeof p) || std::memcmp(caller,q,sizeof q)) return false;
    resolveDown=entry;
    // Install in the game process before a test play begins. Subsequent setting
    // changes leave the hook in place and switch only the guarded rule.
    if (DetourTransactionBegin()!=NO_ERROR) return false;
    if (DetourUpdateThread(GetCurrentThread())!=NO_ERROR ||
        DetourAttach(&resolveDown,reinterpret_cast<void*>(ResolveWrapper))!=NO_ERROR) {
        DetourTransactionAbort();
        return false;
    }
    touchbackHookActive=(DetourTransactionCommit()==NO_ERROR);
    return touchbackHookActive;
}
namespace Touchbacks { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }

Gameplay::ModuleResult Touchbacks::Tick(const Gameplay::ModuleContext& ctx) {
    using Gameplay::ModuleStatus;
    if (ctx.version!=Gameplay::GameVersion::UsPatch6)
        return {ModuleStatus::Unsupported,L"requires US Patch 6"};
    static const bool initial=ctx.config.IsValue(L"Kickoff",L"TouchbackYardLine",L"35");
    const bool move=ctx.liveReload?ctx.config.IsValue(L"Kickoff",L"TouchbackYardLine",L"35"):initial;
    InterlockedExchange(&touchback35,move?1:0);
    if ((move || ctx.liveReload) && !touchbackHookActive && ctx.startup)
        SetupTouchback(ctx.image);
    if (!touchbackHookActive && (move || (ctx.liveReload && ctx.startup)))
        return ctx.startup?Gameplay::ModuleResult{ModuleStatus::Pending}
                          :Gameplay::ModuleResult{ModuleStatus::Failed,L"kickoff touchback hook unavailable; stock placement retained"};
    return move?Gameplay::ModuleResult{ModuleStatus::Active,L"35-yard line for regular kickoff touchbacks"}
               :Gameplay::ModuleResult{ModuleStatus::Stock,L"20-yard line"};
}
