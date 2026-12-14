#include "ModuleRegistry.h"
#include "Diagnostics.h"
#include "GameVersion.h"
#include <cassert>
#include <cstring>
#include <cwchar>

using namespace Gameplay;
namespace {
int teeCalls=0,touchbackCalls=0;
}

Gameplay::ModuleResult KickoffFixture(const ModuleContext&) {
    ++teeCalls;
    return {ModuleStatus::Active,L"35-yard line"};
}
namespace Kickoff {
ModuleResult Tick(const ModuleContext& ctx) { return KickoffFixture(ctx); }
}
namespace Overtime { ModuleResult Tick(const ModuleContext&) {return {ModuleStatus::Stock};} }
namespace Touchbacks {
ModuleResult Tick(const ModuleContext& ctx) {
    ++touchbackCalls;
    return ctx.startup?ModuleResult{ModuleStatus::Pending}
                      :ModuleResult{ModuleStatus::Failed,L"stock placement retained"};
}
}

int main() {
    wchar_t exe[MAX_PATH]{};
    const auto length=GetModuleFileNameW(nullptr,exe,_countof(exe));
    assert(length && length<_countof(exe));
    auto* name=std::wcsrchr(exe,L'\\');
    assert(name);
    assert(!IsGameExecutable(exe));
    assert(DetectGameVersion(exe)==GameVersion::Unknown);
    assert(!wcscpy_s(name+1,_countof(exe)-(name+1-exe),L"mainapp.exe"));
    assert(IsGameExecutable(exe));

    wchar_t ini[MAX_PATH]{};
    assert(!wcscpy_s(ini,exe));
    auto* basename=std::wcsrchr(ini,L'\\')+1;
    assert(!wcscpy_s(basename,_countof(ini)-(basename-ini),L"Gameplay.ini"));
    assert(WritePrivateProfileStringW(L"Kickoff",L"YardLine",L"35",ini));
    assert(WritePrivateProfileStringW(L"Development",L"LiveReload",L"0",ini));
    Configuration config;
    assert(config.OpenBeside(exe));
    assert(config.IsValue(L"Kickoff",L"YardLine",L"35"));
    assert(!config.IsValue(L"Kickoff",L"TouchbackYardLine",L"35"));
    assert(!config.LiveReload());

    StartLog(exe);
    auto summary=TickRegisteredModules({nullptr,GameVersion::UsPatch6,config,false,true});
    assert(summary.pending && !summary.failed && teeCalls==1 && touchbackCalls==1);
    summary=TickRegisteredModules({nullptr,GameVersion::UsPatch6,config,false,true});
    assert(summary.pending && !summary.failed && teeCalls==1 && touchbackCalls==2);
    summary=TickRegisteredModules({nullptr,GameVersion::UsPatch6,config,false,false});
    assert(!summary.pending && summary.failed && teeCalls==1 && touchbackCalls==3);
    ReportInitialization(summary);
    summary=TickRegisteredModules({nullptr,GameVersion::UsPatch6,config,true,false});
    assert(!summary.pending && summary.failed && teeCalls==2 && touchbackCalls==4);

    assert(!wcscpy_s(basename,_countof(ini)-(basename-ini),L"Gameplay.log"));
    const auto f=CreateFileW(ini,GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,0,nullptr);
    assert(f!=INVALID_HANDLE_VALUE);
    char contents[2048]{};
    DWORD n=0;
    assert(ReadFile(f,contents,sizeof(contents)-1,&n,nullptr));
    CloseHandle(f);
    assert(std::strstr(contents,"kickoff-tee: ACTIVE - 35-yard line"));
    const auto* waiting=std::strstr(contents,"kickoff-touchback: WAITING");
    assert(waiting && !std::strstr(waiting+1,"kickoff-touchback: WAITING"));
    const auto* failed=std::strstr(contents,"kickoff-touchback: FAILED - stock placement retained");
    assert(failed && !std::strstr(failed+1,"kickoff-touchback: FAILED"));
    assert(std::strstr(contents,"WARNING: Initialization incomplete"));
    assert(!std::strstr(contents,"Initialization completed successfully."));
}
