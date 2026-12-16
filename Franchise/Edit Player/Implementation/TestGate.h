#include <windows.h>
#include <detours.h>
#include <cwchar>
#include "../../../Gameplay/Runtime/Diagnostics.h"

namespace {
constexpr wchar_t target[]=LR"(\\?\F:\Madden 05\MaddenNext27\Saves\Saved\EDITTEST.fra)";
decltype(&ReadFile) realRead=ReadFile;
volatile LONG loaded=0, used=0, generation=0;
LONG opened=0;
bool fromLeague=false;
using NativeCommit=int(__cdecl*)(int);
NativeCommit nativeCommit=nullptr;
SRWLOCK readLock=SRWLOCK_INIT;
HANDLE pending=INVALID_HANDLE_VALUE;
LONGLONG nextOffset=0;
BOOL WINAPI TrackRead(HANDLE file,LPVOID dst,DWORD size,LPDWORD got,LPOVERLAPPED async) {
    BOOL rc=realRead(file,dst,size,got,async);
    DWORD error=GetLastError();
    LARGE_INTEGER length{},pos{},zero{};
    if(rc && !async && got && *got && GetFileType(file)==FILE_TYPE_DISK &&
       GetFileSizeEx(file,&length) && length.QuadPart>=1000000 &&
       SetFilePointerEx(file,zero,&pos,FILE_CURRENT) &&
       (pos.QuadPart==*got || length.QuadPart==2087880)) {
        wchar_t name[1024]{};
        DWORD n=GetFinalPathNameByHandleW(file,name,1024,0);
        if(n>4 && n<1024 && !_wcsicmp(name+n-4,L".fra")) {
            bool completed=false;
            AcquireSRWLockExclusive(&readLock);
            if(pos.QuadPart==*got) {
                InterlockedExchange(&loaded,0);
                InterlockedIncrement(&generation);
                pending=INVALID_HANDLE_VALUE;
                nextOffset=0;
                if(!_wcsicmp(name,target) && length.QuadPart==2087880 && *got>=4 &&
                   !std::memcmp(dst,"DB\0\x08",4)) pending=file;
            }
            if(file==pending && !_wcsicmp(name,target) && nextOffset+*got==pos.QuadPart) {
                nextOffset=pos.QuadPart;
                if(nextOffset==2087880) {
                    pending=INVALID_HANDLE_VALUE;
                    InterlockedExchange(&loaded,generation);
                    completed=true;
                }
            }
            ReleaseSRWLockExclusive(&readLock);
            if(completed) Gameplay::Log(L"Persistence test: observed complete EDITTEST read");
        }
    }
    SetLastError(error);
    return rc;
}
}
