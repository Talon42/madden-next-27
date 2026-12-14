#include "Diagnostics.h"
#include <cwchar>

namespace {
wchar_t path[MAX_PATH]{};

HANDLE OpenLog(DWORD access,DWORD disposition) {
    if (!path[0]) return INVALID_HANDLE_VALUE;
    const auto file=CreateFileW(path,access,FILE_SHARE_READ, nullptr,disposition,
        FILE_ATTRIBUTE_NORMAL|FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
    if (file==INVALID_HANDLE_VALUE) return file;
    BY_HANDLE_FILE_INFORMATION info{};
    if (GetFileType(file)==FILE_TYPE_DISK && GetFileInformationByHandle(file,&info) &&
        info.nNumberOfLinks==1 &&
        !(info.dwFileAttributes & (FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DIRECTORY))) return file;
    CloseHandle(file);
    return INVALID_HANDLE_VALUE;
}
}

void Gameplay::StartLog(const wchar_t* executable) {
    const auto* filename=std::wcsrchr(executable,L'\\');
    if (!filename) return;
    const auto prefix=static_cast<size_t>(filename-executable)+1;
    constexpr wchar_t name[]=L"Gameplay.log";
    if (prefix+_countof(name)>_countof(path)) return;
    std::wmemcpy(path,executable,prefix);
    std::wmemcpy(path+prefix,name,_countof(name));
    const auto file=OpenLog(GENERIC_WRITE|FILE_READ_ATTRIBUTES,OPEN_ALWAYS);
    if (file==INVALID_HANDLE_VALUE) { path[0]=0; return; }
    const auto reset=SetEndOfFile(file);
    CloseHandle(file);
    if (!reset) { path[0]=0; return; }
    Log(L"Madden 05 Next Gameplay");
}

void Gameplay::Log(const wchar_t* line) {
    OutputDebugStringW(line);
    OutputDebugStringW(L"\n");
    // Never leave a log handle open. Logging failure must not stop gameplay.
    const auto file=OpenLog(FILE_APPEND_DATA|FILE_READ_ATTRIBUTES,OPEN_EXISTING);
    if (file==INVALID_HANDLE_VALUE) return;
    char utf8[1024]{};
    const int n=WideCharToMultiByte(CP_UTF8,0,line,-1,utf8,_countof(utf8)-1,nullptr,nullptr);
    if (n>0) {
        utf8[n-1]='\r'; utf8[n]='\n';
        DWORD written=0;
        WriteFile(file,utf8,n+1,&written,nullptr);
    }
    CloseHandle(file);
}

void Gameplay::ReportStatus(const wchar_t* id,ModuleResult result) {
    const wchar_t* message=L"NOT RUN";
    switch (result.status) {
    case ModuleStatus::Unsupported: message=L"UNSUPPORTED"; break;
    case ModuleStatus::Stock: message=L"STOCK"; break;
    case ModuleStatus::Pending: message=L"WAITING for verified game code"; break;
    case ModuleStatus::Active: message=L"ACTIVE"; break;
    case ModuleStatus::Failed: message=L"FAILED"; break;
    case ModuleStatus::NotRun: break;
    }
    wchar_t line[256]{};
    if (swprintf_s(line,L"%ls: %ls%ls%ls",id,message,result.detail?L" - ":L"",
        result.detail?result.detail:L"")>0) Log(line);
}

void Gameplay::ReportInitialization(ModuleSummary summary) {
    Log(summary.failed || summary.pending
        ? L"WARNING: Initialization incomplete; one or more gameplay rules did not apply."
        : L"Initialization completed successfully.");
}
