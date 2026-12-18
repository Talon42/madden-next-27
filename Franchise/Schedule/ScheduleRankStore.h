#pragma once
#include <windows.h>
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>
#include <map>
#include <utility>
#include <cwchar>
#include "../../Franchise/Owner Mode/NextBundleFormat.h"

namespace ScheduleRanks {
struct Ranks { unsigned clubs[8][4]; };
static_assert(sizeof(Ranks)==128,"Unexpected standings snapshot size");

inline bool Valid(const Ranks& ranks) {
    unsigned seen=0;
    for(const auto& division:ranks.clubs) for(const auto id:division) {
        if(id>=32 || (seen&(1u<<id)))return false;
        seen|=1u<<id;
    }
    return seen==0xffffffffu;
}
inline bool Same(const Ranks& a,const Ranks& b) {
    return std::memcmp(&a,&b,sizeof a)==0;
}
struct Handle {
    HANDLE value;
    explicit Handle(HANDLE h):value(h){}
    ~Handle(){if(ok())CloseHandle(value);}
    Handle(const Handle&)=delete;
    Handle& operator=(const Handle&)=delete;
    bool ok() const {return value!=INVALID_HANDLE_VALUE;}
};
inline bool PlainFile(HANDLE h) {
    BY_HANDLE_FILE_INFORMATION i{};
    return GetFileInformationByHandle(h,&i) &&
        !(i.dwFileAttributes&(FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DIRECTORY));
}
inline bool PlainDir(const std::wstring& dir) {
    const auto a=GetFileAttributesW(dir.c_str());
    return a!=INVALID_FILE_ATTRIBUTES && (a&FILE_ATTRIBUTE_DIRECTORY) &&
        !(a&FILE_ATTRIBUTE_REPARSE_POINT);
}
// One immutable record per existing season key: tag, uint64 key, 128 standings
// bytes, CRC32 of the preceding bytes. Partial final records can be discarded;
// a bad complete record is never silently overwritten.
constexpr DWORD RecordSize=144;
constexpr LONGLONG MaxSize=64ll*1024*1024;
using Index=std::map<std::uint64_t,Ranks>;
inline bool Decode(const unsigned char (&raw)[RecordSize],std::uint64_t& key,Ranks& rank) {
    if(std::memcmp(raw,"SRK1",4) || NextBundle::Word(raw+140)!=NextBundle::Crc(raw,140))return false;
    std::memcpy(&key,raw+4,sizeof key);
    std::memcpy(&rank,raw+12,sizeof rank);
    return Valid(rank);
}
inline void Encode(unsigned char (&raw)[RecordSize],std::uint64_t key,const Ranks& rank) {
    std::memcpy(raw,"SRK1",4);
    std::memcpy(raw+4,&key,sizeof key);
    std::memcpy(raw+12,&rank,sizeof rank);
    const auto crc=NextBundle::Crc(raw,140);
    std::memcpy(raw+140,&crc,sizeof crc);
}
inline bool Inspect(HANDLE h,Index& index,LARGE_INTEGER& boundary,bool strict=true) {
    LARGE_INTEGER size{},start{};
    if(!PlainFile(h)||!GetFileSizeEx(h,&size)||size.QuadPart<0||size.QuadPart>MaxSize||
       !SetFilePointerEx(h,start,nullptr,FILE_BEGIN))return false;
    boundary.QuadPart=size.QuadPart-(size.QuadPart%RecordSize);
    constexpr DWORD BlockRecords=128;
    unsigned char bytes[BlockRecords*RecordSize]{};
    for(LONGLONG at=0;at<boundary.QuadPart;) {
        const auto remain=boundary.QuadPart-at;
        const DWORD block=remain<static_cast<LONGLONG>(sizeof bytes)?static_cast<DWORD>(remain):static_cast<DWORD>(sizeof bytes);
        DWORD read=0;
        if(!ReadFile(h,bytes,block,&read,nullptr)||read!=block)return false;
        for(DWORD i=0;i<block;i+=RecordSize) {
            unsigned char raw[RecordSize];
            std::memcpy(raw,bytes+i,RecordSize);
            std::uint64_t key=0; Ranks rank{};
            if(!Decode(raw,key,rank)) {
                if(strict)return false;
                continue;
            }
            if(!index.emplace(key,rank).second)return false;
        }
        at+=block;
    }
    return true;
}
inline std::wstring StorePath(const std::wstring& root) {return root+L"Saves\\ScheduleRanks.bin";}
inline bool Lookup(const std::wstring& root,std::uint64_t key,Ranks& result) {
    if(PlainDir(root+L"Saves")) {
        Handle f(CreateFileW(StorePath(root).c_str(),GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE,
            nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL|FILE_FLAG_OPEN_REPARSE_POINT,nullptr));
        Index index; LARGE_INTEGER boundary{};
        if(f.ok() && Inspect(f.value,index,boundary,false)) {
            const auto i=index.find(key);
            if(i!=index.end()){result=i->second;return true;}
        }
    }
    return false;
}
inline bool Merge(const std::wstring& root,const Index& entries,Index* verified=nullptr) {
    if(entries.empty())return true;
    if(!PlainDir(root+L"Saves"))return false;
    Handle f(CreateFileW(StorePath(root).c_str(),GENERIC_READ|GENERIC_WRITE,FILE_SHARE_READ,nullptr,
        OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL|FILE_FLAG_OPEN_REPARSE_POINT,nullptr));
    Index before; LARGE_INTEGER boundary{};
    if(!f.ok() || !Inspect(f.value,before,boundary))return false;
    Index after=before;
    for(const auto& e:entries) {
        if(!Valid(e.second))return false;
        after.emplace(e);
    }
    if(after.size()>static_cast<std::size_t>(MaxSize/RecordSize))return false;
    if(after.size()!=before.size()) {
        if(!SetFilePointerEx(f.value,boundary,nullptr,FILE_BEGIN)||!SetEndOfFile(f.value))return false;
        for(const auto& e:entries) if(before.find(e.first)==before.end()) {
            unsigned char raw[RecordSize]; DWORD wrote=0;
            Encode(raw,e.first,e.second);
            if(!WriteFile(f.value,raw,RecordSize,&wrote,nullptr)||wrote!=RecordSize)return false;
        }
        if(!FlushFileBuffers(f.value))return false;
        Index readback;
        if(!Inspect(f.value,readback,boundary)||readback.size()!=after.size())return false;
        for(const auto& e:after) {
            const auto got=readback.find(e.first);
            if(got==readback.end()||!Same(got->second,e.second))return false;
        }
    }
    if(verified)*verified=std::move(after);
    return true;
}
inline bool Capture(const std::wstring& root,std::uint64_t key,const Ranks& rank) {
    if(!Valid(rank))return false;
    Index verified;
    return Merge(root,Index{{key,rank}},&verified) && Same(verified.at(key),rank);
}
} // namespace ScheduleRanks
