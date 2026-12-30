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
bool MatchesFile(const wchar_t* name,const unsigned char (&expected)[32],const unsigned char* alternate=nullptr) {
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
                match=CryptGetHashParam(hash,HP_HASHVAL,result,&count,0)&&count==sizeof result&&(!std::memcmp(expected,result,sizeof result)||(alternate&&!std::memcmp(alternate,result,sizeof result)));
                break;
            }
            if(!CryptHashData(hash,block,n,0))break;
        }
    }
    if(hash)CryptDestroyHash(hash);if(provider)CryptReleaseContext(provider,0);CloseHandle(file);
    return match;
}
constexpr unsigned char Templates[]={0x23,0x52,0x7e,0xce,0x55,0x9b,0xbe,0x0b,0xa0,0xb6,0x9a,0x2f,0xef,0x60,0x12,0x74,0x82,0x7a,0x08,0x18,0xd2,0x8d,0xb6,0x59,0x76,0x04,0xcf,0xe7,0xff,0x99,0xe3,0xc5};
// Exact approved local test template only; both SBHY tables are byte-identical to the release FDPL-only template.
constexpr unsigned char TemplatesTest[]={0x12,0x06,0x4a,0x7b,0x90,0x6b,0xa7,0x4e,0x05,0xfc,0xed,0x35,0x37,0x53,0x22,0x41,0x83,0x85,0x2c,0xf1,0x99,0x62,0x36,0xf3,0x76,0x55,0x67,0x71,0xcd,0x9d,0x8b,0x0d};
constexpr unsigned char Events[]={0x72,0xad,0xd8,0x94,0x64,0x5f,0xfa,0xbf,0xf5,0x8e,0x51,0xcd,0x23,0xb6,0x13,0xd8,0xc3,0xda,0x56,0x1d,0x7a,0x6c,0x3d,0x7c,0x49,0xd4,0x43,0x27,0x42,0xc1,0x82,0x32};
constexpr unsigned char Teams[]={0x67,0x2b,0x01,0xb6,0xe8,0x0c,0x5d,0xb0,0x08,0xc7,0x06,0xcb,0x65,0x9b,0xaa,0x24,0x16,0xa1,0xb9,0x81,0x72,0x2a,0x91,0xf2,0x69,0x12,0xb5,0x5f,0xc6,0x42,0xb1,0x3d};
}
inline bool Install(unsigned char* image) {
    using namespace SuperBowlLogoSelector;
    if(reinterpret_cast<std::uintptr_t>(image)!=0x400000)return false;
    auto* site=image+Rva;MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(site,&m,sizeof m)||m.AllocationBase!=image||m.State!=MEM_COMMIT||
       (m.Protect&(PAGE_GUARD|PAGE_NOACCESS)))return false;
    const auto offset=reinterpret_cast<std::uintptr_t>(site)-reinterpret_cast<std::uintptr_t>(m.BaseAddress);
    if(offset>m.RegionSize||sizeof Before>m.RegionSize-offset||std::memcmp(site,Before,sizeof Before))return false;
    if(!MatchesFile(L"data0\\DB_TEMPLATES.dat",Templates,TemplatesTest)||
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
