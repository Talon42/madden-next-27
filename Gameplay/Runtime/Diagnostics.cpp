#include "Diagnostics.h"
#include <cwchar>
#include <cstdio>
#include <cstdarg>

namespace {
wchar_t path[MAX_PATH]{};
SRWLOCK logLock=SRWLOCK_INIT;
bool started=false;
struct LogLock { LogLock(){AcquireSRWLockExclusive(&logLock);} ~LogLock(){ReleaseSRWLockExclusive(&logLock);} };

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
    {
        LogLock guard;
        if(started) return;
        started=true;
        const auto* filename=std::wcsrchr(executable,L'\\');
        if (!filename) return;
        const auto prefix=static_cast<size_t>(filename-executable)+1;
#ifdef MADDEN_COMBINED_RUNTIME
        constexpr wchar_t name[]=L"MaddenMods.log";
#else
        constexpr wchar_t name[]=L"Gameplay.log";
#endif
        if (prefix+_countof(name)>_countof(path)) return;
        std::wmemcpy(path,executable,prefix);
        std::wmemcpy(path+prefix,name,_countof(name));
        const auto file=OpenLog(GENERIC_WRITE|FILE_READ_ATTRIBUTES,OPEN_ALWAYS);
        if (file==INVALID_HANDLE_VALUE) { path[0]=0; return; }
        const auto reset=SetEndOfFile(file);
        CloseHandle(file);
        if (!reset) { path[0]=0; return; }
    }
#ifdef MADDEN_COMBINED_RUNTIME
    LogComponent(L"Runtime",L"Madden NEXT 27 Mods");
#else
    LogComponent(L"Runtime",L"Madden 05 Next Gameplay");
#endif
}

void Gameplay::LogComponent(const wchar_t* component,const wchar_t* line) {
    if (!component || !line) return;
    wchar_t message[2048]{};
    // Each record has one timestamp and category regardless of its caller.
    const int used=_snwprintf_s(message,_countof(message),_TRUNCATE,L"[%llu] [%ls] %ls",
        GetTickCount64(),component,line);
    const auto n=used<0 ? std::wcslen(message) : static_cast<size_t>(used);
    size_t end=n;
    while(end && (message[end-1]==L'\r' || message[end-1]==L'\n')) message[--end]=0;
    OutputDebugStringW(message);
    OutputDebugStringW(L"\n");
    LogLock guard;
    // No persistent handle, no interleaved partial writes, no game dependency on logging.
    const auto file=OpenLog(FILE_APPEND_DATA|FILE_READ_ATTRIBUTES,OPEN_EXISTING);
    if (file==INVALID_HANDLE_VALUE) return;
    char utf8[8192]{};
    const int bytes=WideCharToMultiByte(CP_UTF8,0,message,-1,utf8,_countof(utf8)-1,nullptr,nullptr);
    if (bytes>0) {
        utf8[bytes-1]='\r'; utf8[bytes]='\n';
        DWORD written=0;
        WriteFile(file,utf8,bytes+1,&written,nullptr);
    }
    CloseHandle(file);
}
void Gameplay::Log(const wchar_t* line) { LogComponent(L"Gameplay",line); }
void Gameplay::LogFormatV(const wchar_t* component,const char* format,va_list args) {
    char buffer[1536]{};
    vsnprintf_s(buffer,_countof(buffer),_TRUNCATE,format,args);
    wchar_t wide[1536]{};
    if(MultiByteToWideChar(CP_ACP,0,buffer,-1,wide,_countof(wide)))
        LogComponent(component,wide);
}
void Gameplay::LogFormat(const wchar_t* component,const char* format,...) {
    va_list args; va_start(args,format); LogFormatV(component,format,args); va_end(args);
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
