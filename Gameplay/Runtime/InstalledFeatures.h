#pragma once
#include <windows.h>
#include <cwchar>
#include <vector>
#include "../../Franchise/Owner Mode/Source/NextBundleFormat.h"

namespace Gameplay {
// A FEAT section records installer membership, not user settings.
// Only a pre-bundle or original OUIM-only install can use legacy markers.
enum class InstalledFeature : unsigned { Franchise=1, History=2, SkipVideos=4 };

inline bool GameRootFile(const wchar_t* name, wchar_t (&path)[MAX_PATH]) {
    const auto n=GetModuleFileNameW(nullptr,path,MAX_PATH);
    if(!n || n>=MAX_PATH) return false;
    auto* slash=std::wcsrchr(path,L'\\');
    return slash && !wcscpy_s(slash+1,MAX_PATH-(slash+1-path),name);
}
inline unsigned ReadFeatureMask() {
    constexpr unsigned Legacy=8;
    wchar_t path[MAX_PATH]{};
    if(!GameRootFile(L"MaddenMods.NEXT",path)) return 0;
    const auto file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,
        FILE_ATTRIBUTE_NORMAL|FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
    if(file==INVALID_HANDLE_VALUE) return GetLastError()==ERROR_FILE_NOT_FOUND ? Legacy : 0;
    unsigned mask=0;
    BY_HANDLE_FILE_INFORMATION info{};
    LARGE_INTEGER size{};
    if(GetFileInformationByHandle(file,&info) &&
        !(info.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT)) &&
        GetFileSizeEx(file,&size) && size.QuadPart>=16 &&
        static_cast<unsigned long long>(size.QuadPart)<=NextBundle::MaxBytes) {
        try {
            std::vector<unsigned char> bytes(static_cast<std::size_t>(size.QuadPart));
            DWORD count=0;
            NextBundle::Span feature;
            if(ReadFile(file,bytes.data(),static_cast<DWORD>(bytes.size()),&count,nullptr) &&
                count==bytes.size() && NextBundle::Find(bytes.data(),bytes.size(),"FEAT",feature)) {
                if(feature.data && feature.size==4) {
                    const auto value=NextBundle::Word(feature.data);
                    if(value<=7)mask=value;
                } else if(!feature.data) {
                    NextBundle::Span owner;
                    if(NextBundle::Word(bytes.data()+8)==1 &&
                        NextBundle::Find(bytes.data(),bytes.size(),"OUIM",owner) &&
                        NextBundle::OwnerData(owner)) mask=Legacy;
                }
            }
        } catch (const std::bad_alloc&) {}
    }
    CloseHandle(file);
    return mask;
}
inline bool FeatureInstalled(InstalledFeature feature, const wchar_t* legacy) {
    static const auto mask=ReadFeatureMask();
    if(mask!=8)return (mask&static_cast<unsigned>(feature))!=0;
    wchar_t path[MAX_PATH]{};
    if(!GameRootFile(legacy,path)) return false;
    const auto attrs=GetFileAttributesW(path);
    return attrs!=INVALID_FILE_ATTRIBUTES && !(attrs&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT));
}
}
