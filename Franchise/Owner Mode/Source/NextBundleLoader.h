#pragma once

namespace OwnerBundle {
enum class State { Unread, Absent, Loaded, Invalid };
State state=State::Unread;
std::vector<unsigned char> bytes;
NextBundle::Span logos;
bool RootFile(const wchar_t* name,wchar_t (&path)[MAX_PATH]){
    const auto n=GetModuleFileNameW(nullptr,path,MAX_PATH);
    if(!n||n>=MAX_PATH)return false;
    auto* slash=wcsrchr(path,L'\\');
    return slash&&!wcscpy_s(slash+1,MAX_PATH-(slash+1-path),name);
}
void Load(){
    if(state!=State::Unread)return;
    state=State::Invalid;
    wchar_t path[MAX_PATH]{};
    if(!RootFile(L"MaddenMods.NEXT",path))return;
    HANDLE f=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,
                         FILE_ATTRIBUTE_NORMAL|FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
    if(f==INVALID_HANDLE_VALUE){
        if(GetLastError()==ERROR_FILE_NOT_FOUND)state=State::Absent;
        if(state==State::Invalid)Log("MaddenMods.NEXT: could not open; Owner Mode bundle inactive");
        return;
    }
    BY_HANDLE_FILE_INFORMATION info{};
    LARGE_INTEGER size{};
    if(GetFileInformationByHandle(f,&info)&&
       !(info.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT))&&
       GetFileSizeEx(f,&size)&&size.QuadPart>=16&&
       static_cast<unsigned long long>(size.QuadPart)<=NextBundle::MaxBytes){
        try {
            bytes.resize(static_cast<std::size_t>(size.QuadPart));
            const auto count=static_cast<DWORD>(bytes.size());
            DWORD read=0;
            if(ReadFile(f,bytes.data(),count,&read,nullptr)&&read==count&&
               NextBundle::Find(bytes.data(),bytes.size(),"OUIM",logos)&&
               (!logos.data||NextBundle::OwnerData(logos)))
                state=State::Loaded;
        } catch (const std::bad_alloc&) {}
    }
    CloseHandle(f);
    if(state!=State::Loaded){
        bytes.clear();
        logos={};
        Log("MaddenMods.NEXT: invalid data; Owner Mode bundle inactive");
    } else if(logos.data)Log("MaddenMods.NEXT: Owner Mode data loaded");
}
bool Enabled(const wchar_t* legacy){
    Load();
    if(state==State::Loaded)return logos.data!=nullptr;
    if(state!=State::Absent)return false;
    wchar_t path[MAX_PATH]{};
    if(!RootFile(legacy,path))return false;
    const auto attrs=GetFileAttributesW(path);
    return attrs!=INVALID_FILE_ATTRIBUTES&&!(attrs&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT));
}
}
