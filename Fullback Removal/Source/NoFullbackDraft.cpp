#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include "NoFullbackDraft.h"
#include "../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../Gameplay/Runtime/Diagnostics.h"
#include <cwchar>
#include <cstring>

namespace {
using NativeRange = unsigned(__cdecl*)(unsigned, unsigned);
NativeRange originalRange = nullptr;

unsigned __cdecl PickLeftoverPosition(unsigned, unsigned) {
    return NoFullbackDraft::Pick(originalRange, [](unsigned replacement) {
        static volatile LONG exclusions = 0;
        const auto sample = InterlockedIncrement(&exclusions);
        if (sample > 4) return;
        wchar_t line[144]{};
        swprintf_s(line, L"Generated draft leftover exclusion %ld: native FB (2) -> position %u",
                   sample, replacement);
        Gameplay::Log(line);
    });
}

template<std::size_t N>
bool Matches(const unsigned char* image, const unsigned char* site,
             const std::array<std::uint8_t, N>& expected) {
    MEMORY_BASIC_INFORMATION memory{};
    if (!VirtualQuery(site, &memory, sizeof memory) || memory.State != MEM_COMMIT ||
        memory.AllocationBase != image || (memory.Protect & (PAGE_GUARD | PAGE_NOACCESS))) return false;
    const auto offset = reinterpret_cast<std::uintptr_t>(site) -
                        reinterpret_cast<std::uintptr_t>(memory.BaseAddress);
    return N <= memory.RegionSize && offset <= memory.RegionSize - N &&
           std::memcmp(site, expected.data(), N) == 0;
}
}

Gameplay::ModuleResult FullbackRemovalDraftTick(const Gameplay::ModuleContext& ctx) {
    using S = Gameplay::ModuleStatus;
    using namespace NoFullbackDraft;
    static bool active = false;
    if (ctx.version != Gameplay::GameVersion::UsPatch6) return {S::Unsupported};
    if (active) return {S::Active};
    if (!ctx.startup) return {S::Failed, L"Draft leftover patch requires startup"};

    auto* const call = ctx.image + FillCallRva;
    auto* const range = ctx.image + RangeRva;
    if (!Matches(ctx.image, call - 4, FillStock) ||
        !Matches(ctx.image, call + 12, FillLoopStock) ||
        !Matches(ctx.image, range, RangeStock))
        return {S::Pending, L"Waiting for verified generated draft leftover loop"};

    const auto jump = Call(static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(call)),
                           static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&PickLeftoverPosition)));
    DWORD old = 0;
    if (!VirtualProtect(call, jump.size(), PAGE_EXECUTE_READWRITE, &old))
        return {S::Failed, L"Cannot protect generated draft leftover call"};

    originalRange = reinterpret_cast<NativeRange>(range);
    std::memcpy(call, jump.data(), jump.size());
    const auto restore = [call, &jump] {
        std::memcpy(call, FillStock.data() + 4, jump.size());
        FlushInstructionCache(GetCurrentProcess(), call, jump.size());
    };
    const bool written = std::memcmp(call, jump.data(), jump.size()) == 0 &&
                         FlushInstructionCache(GetCurrentProcess(), call, jump.size());
    if (!written) restore();

    DWORD ignored = 0;
    if (!VirtualProtect(call, jump.size(), old, &ignored)) {
        restore();
        VirtualProtect(call, jump.size(), old, &ignored);
        return {S::Failed, L"Could not restore draft leftover call page protection"};
    }
    if (!written) return {S::Failed, L"Generated draft leftover call failed verification"};
    active = true;
    return {S::Active, L"Generated draft leftover slots draw from 20 positions without fullbacks"};
}
