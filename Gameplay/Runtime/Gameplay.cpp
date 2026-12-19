#define WIN32_LEAN_AND_MEAN
#include "ModuleRegistry.h"
#include "Diagnostics.h"
#include <cstdlib>

namespace {
INIT_ONCE once=INIT_ONCE_STATIC_INIT;
Gameplay::Configuration config;
Gameplay::GameVersion version=Gameplay::GameVersion::Unknown;
bool enabled=false, live=false, ticked=false, reported=false;
ULONGLONG started=0,last=0;
volatile LONG busy=0;

BOOL CALLBACK Initialize(PINIT_ONCE,PVOID,PVOID*) {
    wchar_t executable[MAX_PATH]{};
    const auto n=GetModuleFileNameW(nullptr,executable,_countof(executable));
    if (!n || n>=_countof(executable)) return TRUE;
    if (!Gameplay::IsGameExecutable(executable)) return TRUE;
    Gameplay::StartLog(executable);
    version=Gameplay::DetectGameVersion(executable);
    if (version==Gameplay::GameVersion::Unknown) {
        Gameplay::Log(L"Executable hash / game build: FAIL - unsupported or unreadable build");
        Gameplay::Log(L"Initialization stopped; no gameplay rules were applied.");
        return TRUE;
    }
    Gameplay::Log(L"Executable hash / game build: PASS - US Patch 6");
#ifdef MADDEN_COMBINED_RUNTIME
    constexpr const wchar_t* configMissing=L"Configuration: FAIL - MaddenMods.ini missing or unavailable";
    constexpr const wchar_t* configFound=L"Configuration: PASS - MaddenMods.ini found";
#else
    constexpr const wchar_t* configMissing=L"Configuration: FAIL - Gameplay.ini missing or unavailable";
    constexpr const wchar_t* configFound=L"Configuration: PASS - Gameplay.ini found";
#endif
    if (!config.OpenBeside(executable)) {
        Gameplay::Log(configMissing);
        Gameplay::Log(L"Initialization stopped; no gameplay rules were applied.");
        return TRUE;
    }
    Gameplay::Log(configFound);
    live=config.LiveReload();
    Gameplay::Log(live?L"Live reload: ENABLED":L"Live reload: DISABLED");
    started=GetTickCount64();
    enabled=true;
    return TRUE;
}
}

extern "C" BOOL WINAPI MaddenGameplayTickV1() {
    if (!InitOnceExecuteOnce(&once,Initialize,nullptr,nullptr) || !enabled) return FALSE;
    if (InterlockedCompareExchange(&busy,1,0)) return TRUE;
    struct Unlock { ~Unlock(){InterlockedExchange(&busy,0);} } unlock;
    const auto now=GetTickCount64();
    if (ticked && now-last<500 && (live || now-started<3000)) return TRUE;
    ticked=true;
    last=now;
    auto* image=reinterpret_cast<unsigned char*>(GetModuleHandleW(nullptr));
    if (!image) { Gameplay::Log(L"Initialization stopped; game image unavailable."); return FALSE; }
    const Gameplay::ModuleContext context{image,version,config,live,now-started<3000};
    const auto result=Gameplay::TickRegisteredModules(context);
    if (!reported && (!result.pending || !context.startup)) {
        Gameplay::ReportInitialization(result);
        reported=true;
    }
    return live || (context.startup && result.pending);
}
