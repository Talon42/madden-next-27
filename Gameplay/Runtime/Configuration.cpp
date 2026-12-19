#include "Configuration.h"
#include <cwchar>

bool Gameplay::Configuration::OpenBeside(const wchar_t* executable) {
    path_[0]=L'\0';
    const auto* filename=std::wcsrchr(executable,L'\\');
    if (!filename) return false;
#ifdef MADDEN_COMBINED_RUNTIME
    constexpr wchar_t name[]=L"MaddenMods.ini";
#else
    constexpr wchar_t name[]=L"Gameplay.ini";
#endif
    const auto prefix=static_cast<size_t>(filename-executable)+1;
    if (prefix+_countof(name)>_countof(path_)) return false;
    std::wmemcpy(path_,executable,prefix);
    std::wmemcpy(path_+prefix,name,_countof(name));
    const auto attributes=GetFileAttributesW(path_);
    return attributes!=INVALID_FILE_ATTRIBUTES && !(attributes & FILE_ATTRIBUTE_DIRECTORY);
}

bool Gameplay::Configuration::IsValue(const wchar_t* section,const wchar_t* key,const wchar_t* value) const {
    wchar_t buffer[16]{};
    if (!path_[0]) return false;
    const auto length=GetPrivateProfileStringW(section,key,L"",buffer,_countof(buffer),path_);
    return length<_countof(buffer)-1 && std::wcscmp(buffer,value)==0;
}

bool Gameplay::Configuration::LiveReload() const {
    return GetPrivateProfileIntW(L"Development",L"LiveReload",0,path_)==1;
}
