#pragma once
#include <windows.h>
#include <atomic>
#include <cwchar>
#include <cstdlib>
#include <cstring>

namespace GameplayLoader {
using TickV1 = BOOL (WINAPI*)();
inline INIT_ONCE once = INIT_ONCE_STATIC_INIT;
inline TickV1 tick = nullptr;
inline std::atomic<bool> finished{false};

inline BOOL CALLBACK Load(PINIT_ONCE, PVOID, PVOID*) {
    wchar_t path[MAX_PATH]{};
    const auto n = GetModuleFileNameW(nullptr,path,_countof(path));
    if (!n || n>=_countof(path)) return TRUE;
    auto* name = wcsrchr(path,L'\\');
    if (!name || _wcsicmp(name+1,L"mainapp.exe")) return TRUE;
    if (wcscpy_s(name+1,_countof(path)-(name+1-path),L"Gameplay.dll")) return TRUE;
    HMODULE module = LoadLibraryExW(path,nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
    if (!module) return TRUE;
    FARPROC symbol = GetProcAddress(module,"MaddenGameplayTickV1");
    if (!symbol) { FreeLibrary(module); return TRUE; }
    static_assert(sizeof tick==sizeof symbol);
    std::memcpy(&tick,&symbol,sizeof tick);
    // Keep the module loaded for this process; game rules may reference its code.
    return TRUE;
}

inline void Tick() {
    if (finished.load(std::memory_order_relaxed)) return;
    if (!InitOnceExecuteOnce(&once,Load,nullptr,nullptr)) return;
    if (!tick || !tick()) finished.store(true,std::memory_order_relaxed);
}
}
