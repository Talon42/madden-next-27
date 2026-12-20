// Opt-in observation build only. No command is created, modified or replayed.
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../Gameplay/Runtime/Diagnostics.h"
#include <detours.h>
#include <cstdint>
#include <cstring>
#include <cwchar>
#include <intrin.h>

namespace {
using Dispatch = bool (__cdecl *)(unsigned, const void*, const void*, void*);
using Save = int (__cdecl *)(unsigned, const void*, unsigned, unsigned);
Dispatch dispatch = nullptr;
using Menu = bool (__cdecl *)(unsigned, unsigned, const void*, const void*, void*);
Menu menu = nullptr;
Save save = nullptr;
unsigned char* image = nullptr;
volatile LONG actionsRemaining = 4096, savesRemaining = 4096, menusRemaining = 2048;
bool installed = false;

constexpr unsigned dispatchRva = 0x25ff70, saveRva = 0x1e6f80, menuRva = 0x273340;
constexpr unsigned char menuSig[] = {0x0f,0xb7,0x44,0x24,0x04,0x83,0xf8,0x1b,0x0f,0x87,0xdc,0x02,0x00,0x00,0xff,0x24,0x85,0x30,0x36,0x67,0x00};
constexpr unsigned char dispatchSig[] = {0x8b,0x44,0x24,0x04,0x53,0x05,0xff,0xff,0xff,0x7f,0x83,0xf8,0x38,0x56,0x57,0x0f,0x87,0xb6,0x09,0x00,0x00};
constexpr unsigned char saveSig[] = {0x81,0xec,0x84,0x01,0x00,0x00,0x56,0x57,0x6a,0x40,0x68,0x47,0xaa,0x80,0x00};
template<size_t N> bool verified(unsigned rva, const unsigned char (&sig)[N]) {
    auto* p = image + rva;
    MEMORY_BASIC_INFORMATION m{};
    if (!VirtualQuery(p, &m, sizeof m) || m.State != MEM_COMMIT || m.AllocationBase != image ||
        m.Type != MEM_IMAGE || (m.Protect & PAGE_GUARD)) return false;
    const auto prot = m.Protect & 0xff;
    if (prot != PAGE_EXECUTE_READ && prot != PAGE_EXECUTE_READWRITE &&
        prot != PAGE_EXECUTE_WRITECOPY) return false;
    const auto end = reinterpret_cast<uintptr_t>(m.BaseAddress) + m.RegionSize;
    return end >= reinterpret_cast<uintptr_t>(p) + N && std::memcmp(p, sig, N) == 0;
}
unsigned callerRva(void* ret) {
    auto ptr = reinterpret_cast<uintptr_t>(ret), base = reinterpret_cast<uintptr_t>(image);
    return ptr >= base && ptr - base < 0x494000u ? static_cast<unsigned>(ptr - base) : 0u;
}
void event(const wchar_t* action, const wchar_t* edge, unsigned code, unsigned caller, int result) {
    wchar_t line[160]{};
    swprintf_s(line, L"SimTrace %llu tid=%lu %s %s code=%08X caller=%08X result=%d",
                GetTickCount64(), GetCurrentThreadId(), action, edge, code, caller, result);
    Gameplay::Log(line);
}
struct MenuHit {
    unsigned selector, command, caller;
    ULONGLONG tick;
};
thread_local MenuHit recent[128]{};
thread_local unsigned nextRecent = 0;

bool shouldLogMenu(unsigned selector, unsigned command, unsigned caller) {
    if (!caller || menusRemaining <= 0) return false;
    const auto now = GetTickCount64();
    for (auto& hit : recent) {
        if (hit.caller == caller && hit.selector == selector && hit.command == command) {
            if (now - hit.tick < 1500) return false;
            hit.tick = now;
            return InterlockedDecrement(&menusRemaining) >= 0;
        }
    }
    recent[nextRecent++ % _countof(recent)] = {selector, command, caller, now};
    return InterlockedDecrement(&menusRemaining) >= 0;
}

void menuEvent(const wchar_t* edge, unsigned selector, unsigned command, unsigned caller, int result) {
    wchar_t line[208]{};
    swprintf_s(line, L"SimTrace %llu tid=%lu menu %s selector=%08X code=%08X caller=%08X result=%d",
               GetTickCount64(), GetCurrentThreadId(), edge, selector, command, caller, result);
    Gameplay::Log(line);
}

bool __cdecl menuObserver(unsigned selector, unsigned command, const void* a, const void* b, void* c) {
    const auto caller = callerRva(_ReturnAddress());
    const bool trace = shouldLogMenu(selector, command, caller);
    if (trace) menuEvent(L"begin", selector, command, caller, -1);
    const bool result = menu(selector, command, a, b, c);
    if (trace) menuEvent(L"end", selector, command, caller, result);
    return result;
}

bool __cdecl dispatchObserver(unsigned cmd, const void* a, const void* b, void* c) {
    // Observe native franchise operations, not the renderer's repeated UI queries.
    const bool trace = ((cmd >= 0x80000023u && cmd <= 0x80000026u) || cmd == 0x80000020u || cmd == 0x8000002cu) &&
        InterlockedDecrement(&actionsRemaining) >= 0;
    const auto caller = trace ? callerRva(_ReturnAddress()) : 0u;
    if (trace) event(L"dispatch", L"begin", cmd, caller, -1);
    const bool result = dispatch(cmd, a, b, c);
    if (trace) event(L"dispatch", L"end", cmd, caller, result);
    return result;
}
int __cdecl saveObserver(unsigned type, const void* buffer, unsigned a, unsigned b) {
    const bool trace = (type & 0xffffu) == 12 && InterlockedDecrement(&savesRemaining) >= 0;
    const auto caller = trace ? callerRva(_ReturnAddress()) : 0u;
    if (trace) event(L"save", L"begin", type, caller, -1);
    const int result = save(type, buffer, a, b);
    if (trace) event(L"save", L"end", type, caller, result);
    return result;
}
}

namespace FranchiseSimTrace {
Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& ctx) {
    using Gameplay::ModuleStatus;
    if (installed) return {ModuleStatus::Active};
    if (ctx.version != Gameplay::GameVersion::UsPatch6) return {ModuleStatus::Unsupported};
    image = ctx.image;
    if (!verified(dispatchRva, dispatchSig) || !verified(saveRva, saveSig) || !verified(menuRva, menuSig))
        return {ctx.startup ? ModuleStatus::Pending : ModuleStatus::Failed,
                L"Known menu, dispatch and save bytes did not match"};
    menu = reinterpret_cast<Menu>(image + menuRva);
    dispatch = reinterpret_cast<Dispatch>(image + dispatchRva);
    save = reinterpret_cast<Save>(image + saveRva);
    if (DetourTransactionBegin() != NO_ERROR)
        return {ModuleStatus::Failed, L"Could not begin passive observer setup"};
    if (DetourUpdateThread(GetCurrentThread()) != NO_ERROR ||
        DetourAttach(reinterpret_cast<PVOID*>(&menu), menuObserver) != NO_ERROR ||
        DetourAttach(reinterpret_cast<PVOID*>(&dispatch), dispatchObserver) != NO_ERROR ||
        DetourAttach(reinterpret_cast<PVOID*>(&save), saveObserver) != NO_ERROR) {
        DetourTransactionAbort();
        return {ModuleStatus::Failed, L"Could not attach passive observer"};
    }
    if (DetourTransactionCommit() != NO_ERROR)
        return {ModuleStatus::Failed, L"Could not commit passive observer setup"};
    installed = true;
    return {ModuleStatus::Active, L"Logging menu, franchise action and save entry/return; no automation"};
}
}
