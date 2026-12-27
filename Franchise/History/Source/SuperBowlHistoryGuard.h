#pragma once
// Native selector patch is coupled to the exact three verified installed assets.
// Re-pin subsequent DB/archive revisions (or add exact SBHY scoped verification).
#include <windows.h>
#include <wincrypt.h>
#include <cstring>
#include "F:/Madden 05/Madden Mods/Gameplay/Runtime/InstalledFeatures.h"
#include "F:/Madden 05/Madden Mods/Franchise/History/Source/SuperBowlLogoSelector.h"
namespace SuperBowlHistory {
namespace {
bool MatchesFile(const wchar_t* name,const unsigned char (&expected)[32]) {
    wchar_t path[MAX_PATH]{};
    if(!Gameplay::GameRootFile(name,path))return false;
    const HANDLE file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,
        FILE_FLAG_SEQUENTIAL_SCAN|FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
    if(file==INVALID_HANDLE_VALUE)return false;
    HCRYPTPROV provider=0;HCRYPTHASH hash=0;bool match=false;
    BY_HANDLE_FILE_INFORMATION info{};
    if(GetFileInformationByHandle(file,&info)&&!(info.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT))&&
       CryptAcquireContextW(&provider,nullptr,nullptr,PROV_RSA_AES,CRYPT_VERIFYCONTEXT)&&CryptCreateHash(provider,CALG_SHA_256,0,0,&hash)){
        unsigned char block[16384];DWORD n=0;
        for(;;){
            if(!ReadFile(file,block,sizeof block,&n,nullptr))break;
            if(!n){
                unsigned char result[32]{};DWORD count=sizeof result;
                match=CryptGetHashParam(hash,HP_HASHVAL,result,&count,0)&&count==sizeof result&&!std::memcmp(expected,result,sizeof result);
                break;
            }
            if(!CryptHashData(hash,block,n,0))break;
        }
    }
    if(hash)CryptDestroyHash(hash);if(provider)CryptReleaseContext(provider,0);CloseHandle(file);
    return match;
}
constexpr unsigned char Templates[]={0x41,0x96,0x62,0x83,0x49,0xfe,0xdf,0x97,0x2f,0x6d,0xcf,0x6f,0x7c,0x5a,0xf5,0xce,0xa7,0xe9,0xfc,0x60,0x80,0x51,0xeb,0x06,0xf3,0xd7,0x7d,0x53,0xd6,0x6f,0xe9,0x16};
constexpr unsigned char Events[]={0x72,0xad,0xd8,0x94,0x64,0x5f,0xfa,0xbf,0xf5,0x8e,0x51,0xcd,0x23,0xb6,0x13,0xd8,0xc3,0xda,0x56,0x1d,0x7a,0x6c,0x3d,0x7c,0x49,0xd4,0x43,0x27,0x42,0xc1,0x82,0x32};
constexpr unsigned char Teams[]={0x4f,0x8a,0x0e,0xe0,0xa1,0xde,0xfa,0x92,0xce,0x98,0xbb,0xc3,0xf7,0xf5,0x5d,0x5b,0x50,0xb5,0xba,0x9d,0xa8,0xda,0xdd,0x54,0xf2,0x80,0x56,0x68,0x52,0xd0,0xbf,0xf0};
}
inline bool Install(unsigned char* image) {
    using namespace SuperBowlLogoSelector;
    if(reinterpret_cast<std::uintptr_t>(image)!=0x400000)return false;
    auto* site=image+Rva;MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(site,&m,sizeof m)||m.AllocationBase!=image||m.State!=MEM_COMMIT||
       (m.Protect&(PAGE_GUARD|PAGE_NOACCESS)))return false;
    const auto offset=reinterpret_cast<std::uintptr_t>(site)-reinterpret_cast<std::uintptr_t>(m.BaseAddress);
    if(offset>m.RegionSize||sizeof Before>m.RegionSize-offset||std::memcmp(site,Before,sizeof Before))return false;
    if(!MatchesFile(L"data0\\DB_TEMPLATES.dat",Templates)||
       !MatchesFile(L"data0\\UIS_LIB_SUPERBOWL_LOGOS.dat",Events)||
       !MatchesFile(L"data0\\UIS_LIB_TEAM_LOGOS.dat",Teams))return false;
    DWORD old=0,ignored=0;
    if(!VirtualProtect(site,sizeof Before,PAGE_EXECUTE_READWRITE,&old))return false;
    const bool patched=PatchBytes(site,sizeof Before);
    if(patched)FlushInstructionCache(GetCurrentProcess(),site,sizeof Before);
    const bool restored=VirtualProtect(site,sizeof Before,old,&ignored)!=FALSE;
    return patched&&restored;
}
}