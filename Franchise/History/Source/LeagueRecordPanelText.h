#pragma once
// Optional exact scene-local caption substitution, through the ALREADY OWNED native text-copy hook.
// No second detour, no scene writes, no user/player identity or ratings changes.
#include <windows.h>
#include <cstdint>
#include <cstring>
namespace LeagueRecordHistory::PanelText {
struct NativeText {unsigned type,length;const char* text;};
struct Token {unsigned step;std::uintptr_t scene;};
inline thread_local Token token{};
constexpr std::uintptr_t Caller=0x6dd25c;
constexpr unsigned Table=0x697f0,First=0x69a6c,Last=0x69a78,FirstText=0x6b8f8,LastText=0x6b8fc;
constexpr unsigned FirstVm=0x7b286,LastVm=0x7b2a6,LastSetter=0x716e8;
constexpr unsigned char FirstSig[]={0x10,0x35,0,0,0,0x6f,0x57,0xac,0x0e,0,0,0xe2,0xff,0x10,0x03,0,0,0,0x10,0x05,0,0,0,0x10,0x01,0,0,0,0x0a};
constexpr unsigned char LastSig[]={0x10,0x36,0,0,0,0x6f,0x57,0xb4,0x0e,0,0,0xe2,0xff,0x43,0xe8,0x16,0x07,0};
constexpr unsigned char SetterSig[]={0x41,0x10,0xfc,0xff,0xff,0xff,0x1a,0x57,0x74,0,0,0,0xfc,0xff,0x10,0x03,0,0,0,0x10,0x05,0,0,0,0x10,0x01,0,0,0,0x0a};
inline void Arm(bool historical){token={historical?1u:0u,0};}
inline bool Memory(std::uintptr_t p,size_t n,bool writable=false){
    if(!p||!n)return false;MEMORY_BASIC_INFORMATION m{};if(!VirtualQuery(reinterpret_cast<const void*>(p),&m,sizeof m)||m.State!=MEM_COMMIT||(m.Protect&(PAGE_GUARD|PAGE_NOACCESS))||(m.Protect&0xff)==PAGE_EXECUTE)return false;
    const auto prot=m.Protect&0xff;if(writable&&prot!=PAGE_READWRITE&&prot!=PAGE_WRITECOPY&&prot!=PAGE_EXECUTE_READWRITE&&prot!=PAGE_EXECUTE_WRITECOPY)return false;
    const auto delta=p-reinterpret_cast<std::uintptr_t>(m.BaseAddress);return delta<=m.RegionSize&&n<=m.RegionSize-delta;
}
inline bool Exact(std::uintptr_t p,const void* sig,size_t n){return Memory(p,n)&&!std::memcmp(reinterpret_cast<const void*>(p),sig,n);}
inline bool Scene(std::uintptr_t base){
    if(!Memory(base,16)||!Exact(base+FirstVm,FirstSig,sizeof FirstSig)||!Exact(base+LastVm,LastSig,sizeof LastSig)||!Exact(base+LastSetter,SetterSig,sizeof SetterSig))return false;
    return *reinterpret_cast<const unsigned*>(base)==0x487&&*reinterpret_cast<const unsigned*>(base+8)==0x271&&
           *reinterpret_cast<const std::uintptr_t*>(base+12)==base+Table;
}
// Existing shared CaptionCopyHook passes its original _ReturnAddress and native descriptors here.
// Returns immutable replacement only for the selected historical record and exact negative-PGID branch strings.
inline const char* Replacement(const void* destRaw,const void* srcRaw,std::uintptr_t caller){
    if(!token.step||caller!=Caller)return nullptr;
    const auto srcAddr=reinterpret_cast<std::uintptr_t>(srcRaw),dstAddr=reinterpret_cast<std::uintptr_t>(destRaw);
    if(!Memory(srcAddr,sizeof(NativeText))||!Memory(dstAddr,sizeof(NativeText)))return nullptr;
    const auto*src=static_cast<const NativeText*>(srcRaw);const auto*dst=static_cast<const NativeText*>(destRaw);
    const bool first=token.step==1;const auto off=first?First:Last;
    if(srcAddr<off)return nullptr;const auto base=srcAddr-off;
    if(!Scene(base)||(token.scene&&token.scene!=base)||src->type!=1||dst->type!=1||dst->length>1024||
      src->length!=(first?2u:7u)||reinterpret_cast<std::uintptr_t>(src->text)!=base+(first?FirstText:LastText)||
      !Exact(reinterpret_cast<std::uintptr_t>(src->text),first?"No":"PLAYERS",first?3u:8u))return nullptr;
    static constexpr char firstLabel[]="Historical",lastLabel[]="RECORD";
    const char*label=first?firstLabel:lastLabel;const auto length=std::strlen(label);
    if(!dst->text||dst->length<length||!Memory(reinterpret_cast<std::uintptr_t>(dst->text),length+1,true)){token={};return nullptr;}
    if(first){token={2,base};}else token={};
    return label;
}
}

