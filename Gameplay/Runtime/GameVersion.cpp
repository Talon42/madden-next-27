#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <wincrypt.h>
#include <cwchar>
#include <cstring>
#include "GameVersion.h"

bool Gameplay::IsGameExecutable(const wchar_t* path) {
    const auto* name=std::wcsrchr(path,L'\\');
    return name && !_wcsicmp(name+1,L"mainapp.exe");
}
namespace { bool MatchesSha256(const wchar_t* path,const unsigned char (&expected)[32]) {
    HANDLE file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_FLAG_SEQUENTIAL_SCAN,nullptr);
    if (file==INVALID_HANDLE_VALUE) return false;
    HCRYPTPROV provider=0;
    HCRYPTHASH hash=0;
    bool match=false;
    if (CryptAcquireContextW(&provider,nullptr,nullptr,PROV_RSA_AES,CRYPT_VERIFYCONTEXT) &&
        CryptCreateHash(provider,CALG_SHA_256,0,0,&hash)) {
        unsigned char block[16384];
        DWORD n=0;
        for (;;) {
            if (!ReadFile(file,block,sizeof block,&n,nullptr)) break;
            if (!n) {
                unsigned char result[sizeof expected];
                DWORD size=sizeof result;
                match=CryptGetHashParam(hash,HP_HASHVAL,result,&size,0) && size==sizeof expected &&
                      !std::memcmp(expected,result,sizeof expected);
                break;
            }
            if (!CryptHashData(hash,block,n,0)) break;
        }
    }
    if (hash) CryptDestroyHash(hash);
    if (provider) CryptReleaseContext(provider,0);
    CloseHandle(file);
    return match;
}
}
Gameplay::GameVersion Gameplay::DetectGameVersion(const wchar_t* path) {
    constexpr unsigned char expected[]={0xd8,0x09,0x32,0x10,0x38,0xae,0xfa,0x0e,0x0c,0xeb,0xa4,0x39,0x47,0x58,0x20,0x29,0x3f,0x5d,0xc1,0x7a,0x50,0x96,0xa5,0x2d,0x4f,0x0e,0x5d,0xd4,0xf1,0x33,0xcf,0xeb};
    return MatchesSha256(path,expected)?GameVersion::UsPatch6:GameVersion::Unknown;
}
#ifdef MADDEN_FINANCE_CANDIDATE
bool Gameplay::HasFinanceTemplate() {
    static const bool matches=[](){
        wchar_t path[MAX_PATH]{};
        const auto n=GetModuleFileNameW(nullptr,path,(sizeof path/sizeof path[0]));
        if(!n||n>=(sizeof path/sizeof path[0]))return false;
        auto* leaf=std::wcsrchr(path,L'\\');
        if(!leaf||wcscpy_s(leaf+1,(sizeof path/sizeof path[0])-(leaf+1-path),L"data0\\DB_TEMPLATES.dat"))return false;
        constexpr unsigned char expected[]={0x3c,0xe6,0xb2,0x5f,0xdb,0x93,0x79,0x12,0x6a,0x6c,0x01,0x47,0x23,0x88,0x2f,0x56,0x22,0x98,0xd2,0x13,0x13,0x51,0x0d,0x86,0x35,0xa3,0xd1,0x3b,0x6c,0x81,0xa4,0x8d};
        return MatchesSha256(path,expected);
    }();
    return matches;
}
#endif
