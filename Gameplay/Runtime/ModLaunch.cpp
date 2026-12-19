// Test launcher entry point. Not involved in game authentication or registry setup.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <detours.h>
#include <cwchar>
#include <cstring>

static_assert(sizeof(void*)==4,"The Madden launcher and game are both x86.");
namespace {
bool FileIsPlain(const wchar_t* path) {
    DWORD a=GetFileAttributesW(path);
    return a!=INVALID_FILE_ATTRIBUTES && !(a&(FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DIRECTORY));
}
bool OwnBase(HMODULE module,wchar_t (&path)[MAX_PATH],const wchar_t* leaf) {
    const DWORD n=GetModuleFileNameW(module,path,MAX_PATH);
    if(!n || n>=MAX_PATH) return false;
    auto* name=std::wcsrchr(path,L'\\');
    if(!name || _wcsicmp(name+1,leaf)!=0 || !FileIsPlain(path)) return false;
    *name=0;
    return true;
}
BOOL WINAPI LaunchGameOnly(LPCWSTR application,LPWSTR command,LPSECURITY_ATTRIBUTES processAttributes,
    LPSECURITY_ATTRIBUTES threadAttributes,BOOL inherit,DWORD flags,LPVOID environment,
    LPCWSTR directory,LPSTARTUPINFOW startup,LPPROCESS_INFORMATION process) {
    // WithDllEx accepts an application callback. Reject its cross-bitness rundll32
    // fallback entirely: this supported path is same-bitness and starts one child.
    const auto* slash=application?std::wcsrchr(application,L'\\'):nullptr;
    if(!slash || _wcsicmp(slash+1,L"mainapp.exe")!=0 || !directory ||
       std::wcslen(directory)!=static_cast<size_t>(slash-application) ||
       _wcsnicmp(application,directory,slash-application)!=0) {
        SetLastError(ERROR_ACCESS_DENIED);
        return FALSE;
    }
    return CreateProcessW(application,command,processAttributes,threadAttributes,inherit,flags,
                          environment,directory,startup,process);
}
}

extern "C" DWORD WINAPI MaddenModsLaunchV1(DWORD* childExitCode) {
    if(!childExitCode) return ERROR_INVALID_PARAMETER;
    *childExitCode=0;
    HMODULE self=nullptr;
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                           reinterpret_cast<LPCWSTR>(&MaddenModsLaunchV1),&self)) return GetLastError();
    wchar_t root[MAX_PATH]{}, moduleRoot[MAX_PATH]{};
    if(!OwnBase(nullptr,root,L"MaddenNext27.exe") || !OwnBase(self,moduleRoot,L"MaddenMods.dll") ||
       _wcsicmp(root,moduleRoot)!=0 || std::wcslen(root)+16u>=MAX_PATH) return ERROR_BAD_PATHNAME;
    wchar_t game[MAX_PATH]{}, dll[MAX_PATH]{}, command[MAX_PATH+32]{};
    if(swprintf_s(game,L"%s\\mainapp.exe",root)<0 || swprintf_s(dll,L"%s\\MaddenMods.dll",root)<0 ||
       swprintf_s(command,L"\"%s\" -launcher",game)<0 ||
       !FileIsPlain(game) || !FileIsPlain(dll)) return ERROR_BAD_PATHNAME;
    DWORD binary=0;
    if(!GetBinaryTypeW(game,&binary) || binary!=SCS_32BIT_BINARY) return ERROR_BAD_EXE_FORMAT;

    // Detours' application/arguments are Unicode, but its import path is narrow.
    char narrow[MAX_PATH*4]{};
    const UINT codePage=GetACP();
    BOOL substituted=FALSE;
    const int bytes=WideCharToMultiByte(codePage,
        codePage==CP_UTF8 ? WC_ERR_INVALID_CHARS : WC_NO_BEST_FIT_CHARS,dll,-1,narrow,
        static_cast<int>(sizeof narrow),nullptr,codePage==CP_UTF8 ? nullptr : &substituted);
    if(!bytes || substituted) return ERROR_NO_UNICODE_TRANSLATION;

    STARTUPINFOW startup{};
    startup.cb=sizeof startup;
    PROCESS_INFORMATION child{};
    if(!DetourCreateProcessWithDllExW(game,command,nullptr,nullptr,FALSE,CREATE_SUSPENDED,
                                    nullptr,root,&startup,&child,narrow,LaunchGameOnly)) {
        const auto error=GetLastError();
        return error?error:ERROR_DLL_INIT_FAILED;
    }
    DWORD error=0;
    if(ResumeThread(child.hThread)!=1u) {
        error=ERROR_DLL_INIT_FAILED;
        TerminateProcess(child.hProcess,error);
    }
    CloseHandle(child.hThread);
    const DWORD wait=WaitForSingleObject(child.hProcess,INFINITE);
    if(wait==WAIT_FAILED && !error) error=GetLastError();
    if(!error && !GetExitCodeProcess(child.hProcess,childExitCode)) error=GetLastError();
    CloseHandle(child.hProcess);
    return error;
}
