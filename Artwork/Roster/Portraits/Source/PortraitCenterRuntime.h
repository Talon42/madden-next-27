#pragma once
#include "PortraitRoutes.generated.h"
#include "../../../../Rosters/Portraits/Source/PortraitBound.h"
namespace PortraitCenter {
using DrawFn=void(__cdecl*)(const void*,const void*);
constexpr uintptr_t Target=0x6df250,Caller=0x6dc0be,RegistryGlobal=0xe3f850;
constexpr uint8_t Prologue[]={0x83,0xec,0x08,0x53,0x56,0x8b,0x74,0x24,0x14,0x32,0xdb};
constexpr uint8_t CallSite[]={0x53,0x56,0xe8,0x92,0x31,0x00,0x00,0x83,0xc4,0x08};
constexpr uint8_t RegistryCode[]={0x8b,0x44,0x24,0x04,0x8b,0x04,0x85,0x4c,0xf8,0xe3,0x00,0xc3};
DrawFn stock=reinterpret_cast<DrawFn>(Target);bool tried=false,installed=false;
uint8_t reports[26][84]{};
inline uint16_t U16(const uint8_t* p){uint16_t v=0;memcpy(&v,p,2);return v;}
inline void Put16(uint8_t* p,uint16_t v){memcpy(p,&v,2);}
inline uint32_t U32(uintptr_t p){uint32_t v=0;memcpy(&v,reinterpret_cast<const void*>(p),4);return v;}
inline bool Safe(uintptr_t p,unsigned n){return ButtonTrial::ReadSpan(reinterpret_cast<const void*>(p),n);}
inline bool AllowedMember(unsigned m){return m<PortraitBound::Count&&(PortraitBound::EditableBitmap[m>>3]&(1u<<(m&7)))!=0;}
struct Lookup {const PortraitRoutes::Route* routes[26][84]{};constexpr Lookup(){for(const auto& r:PortraitRoutes::routes)if(r.group<26&&r.member<84)routes[r.group][r.member]=&r;}};
constexpr Lookup Map{};
struct Owner{const PortraitRoutes::Route* r=nullptr;uintptr_t base=0;unsigned offset=0,variant=0;};
Owner Locate(const uint8_t* p,const uintptr_t (&globals)[4]=ButtonTrial::VmGlobals){
    Owner out{};const auto w=reinterpret_cast<uintptr_t>(p);uintptr_t contexts[4]{};
    __try{for(unsigned j=0;j<4;j++){
      if(!Safe(globals[j],4))continue;uintptr_t ctx=U32(globals[j]);if(!ctx||!Safe(ctx+0x44,8))continue;
      bool repeat=false;for(unsigned k=0;k<j;k++)if(contexts[k]==ctx)repeat=true;if(repeat)continue;contexts[j]=ctx;
      unsigned n=U32(ctx+0x44);uintptr_t rows=U32(ctx+0x48);if(!n||n>224||!Safe(rows,n*20))continue;
      for(unsigned i=0;i<n;i++){uintptr_t row=rows+i*20;unsigned gm=U32(row+4),g=gm&0xffff,m=gm>>16;
        if(g>=26||m>=84)continue;const auto* r=Map.routes[g][m];if(!r)continue;
        uintptr_t base=U32(row+16);if(!base||w<base||((w-base>=r->size)&&!(g==16&&m==7&&w-base<759923)))continue;
        const unsigned off=unsigned(w-base);bool authorized=false;
        for(unsigned l=r->first;l<r->first+r->count;++l)if(PortraitRoutes::entries[l].offset==off){authorized=true;break;}
        if(!authorized||!Safe(base,16))continue;
        const bool original=w-base<r->size&&U32(base)==r->objects&&U32(base+4)==base+r->objectOffset&&U32(base+8)==r->descriptors&&U32(base+12)==base+r->descriptorOffset;
        const bool editClone=g==16&&m==7&&w-base<759923&&U32(base)==1421&&U32(base+4)==base+0xafd00&&U32(base+8)==779&&U32(base+12)==base+0xb6e00&&Safe(base+16,8)&&U32(base+16)==190&&U32(base+20)==base+0xb92fc;
        if(!original&&!editClone)continue;
        for(unsigned l=r->first;l<r->first+r->count;l++){const auto& e=PortraitRoutes::entries[l];if(e.offset!=off)continue;
          if(out.r&&(out.r!=r||out.base!=base))return {};out={r,base,off,e.variant};break;}
      }
    }}__except(EXCEPTION_EXECUTE_HANDLER){return {};}
    return out;
}
// Resource proof mirrors native 6D9200 + 6D9C50 (already invoked by caller 6DC07D).
// No engine calls/loads and no writes. Only the *currently resolved* member cache entry is accepted.
bool ResourceMatch(const uint8_t* p,const void* resource,uintptr_t regGlobal=RegistryGlobal){
    const unsigned member=U16(p+4),slot=U16(p+2);const uintptr_t r=reinterpret_cast<uintptr_t>(resource);
    if(!r||!Safe(regGlobal,4)||!Safe(r,0x2c)||!AllowedMember(member)||U16(p+6)!=3)return false;
    __try{
      uintptr_t bank=U32(regGlobal);if(!Safe(bank,16))return false;uintptr_t libs=U32(bank+0xc);if(!Safe(libs,4*36))return false;
      uintptr_t lib=libs+3*36;unsigned count=U16(reinterpret_cast<const uint8_t*>(lib+0x1e));uintptr_t cache=U32(lib+0x20);
      if(!count||member>=count||count>32767||!Safe(cache+member*8,8)||U32(cache+member*8+4)!=r)return false;
      // Resource+0x28 is an alternate direct surface; the standard native MMAP table is mandatory.
      if(U32(r+0x28))return false;unsigned textureCount=U32(r+0x10);uintptr_t textures=U32(r+0x14),groups=U32(r+0x24);
      // One portrait = one texture, one texture-group slot; exact ordinary slot 0 only.
      if(textureCount!=1||slot!=0||!Safe(groups,16)||U16(reinterpret_cast<const uint8_t*>(groups+8))!=0||!Safe(textures,36))return false;
      return U16(reinterpret_cast<const uint8_t*>(textures+0x14))==256&&U16(reinterpret_cast<const uint8_t*>(textures+0x16))==256;
    }__except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
constexpr uint16_t common[]={3,3,190,3,190,190,3,190},alternate[]={5,9,181,9,181,190,5,190};
inline int Variant(const uint8_t* p){if(!memcmp(p+36,common,16))return 0;if(!memcmp(p+36,alternate,16))return 1;return -1;}
struct Info{Owner owner{};unsigned member=0,reason=0;};
bool Select(const void* quad,const void* resource,uintptr_t ip,uint8_t (&local)[76],Info& info,const uintptr_t (&globals)[4]=ButtonTrial::VmGlobals,uintptr_t regGlobal=RegistryGlobal){
    info={};if(ip!=Caller||!quad)return false;
    const auto* p=static_cast<const uint8_t*>(quad);
    __try{
      if(!(p[0]&2)||(p[0]&8)||U16(p+6)!=3||!AllowedMember(U16(p+4)))return false;
      if(!Safe(reinterpret_cast<uintptr_t>(quad),76))return false;
      int v=Variant(p);if(v<0)return false;info.member=U16(p+4);info.owner=Locate(p,globals);if(!info.owner.r||info.owner.variant!=unsigned(v)){info.reason=1;return false;}
      if(!ResourceMatch(p,resource,regGlobal)){info.reason=2;return false;}
      memcpy(local,p,76);const unsigned delta=v?28:24;for(unsigned i=0;i<4;i++)Put16(local+36+i*4,uint16_t(U16(p+36+i*4)+delta));info.reason=3;return true;
    }__except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
#include "../../../UI/Header Icons/Source/HeaderCircleRuntime.h"
#include "../../../UI/Header Icons/Source/HeaderBackdropRuntime.h"
#include "../../../UI/Player Info/Source/PlayerInfoRuntime.h"
#include "../../../../Borderless Window/Native Display/TextureCandidateDispatch.h"
void __cdecl Hook(const void* p,const void* r){
    const auto ip=reinterpret_cast<uintptr_t>(_ReturnAddress());if(ip!=Caller||!installed){stock(p,r);return;}
    uint8_t copy[76]{};Info info{};bool changed=false,matteCircle=false,playerInfo=false;
    {
      const auto kind=TextureKindFor(p); // disjoint exact IDs; no resource/scene lookup for unrelated draws.
      NativeReadMemo::Scope memory(kind!=TextureKind::None);
      if(kind==TextureKind::Portrait){
        changed=Select(p,r,ip,copy,info);
        if(info.owner.r&&info.reason){const auto& s=*info.owner.r;uint8_t bit=uint8_t(1u<<info.reason);if(!(reports[s.group][s.member]&bit)){reports[s.group][s.member]|=bit;Log("PortraitCenter: route %u/%u member=%u offset=%u variant=%u %s.",s.group,s.member,info.member,info.owner.offset,info.owner.variant,changed?"exact HD resource verified, horizontal UV centered":"stock retained (guard)");}}
      }else if(kind==TextureKind::Circle&&HeaderCircle::enabled){
        HeaderCircle::Info ci{};changed=HeaderCircle::Select(p,r,ip,copy,ci);matteCircle=changed;HeaderCircle::Report(ci,changed);
        if(!changed)playerInfo=PlayerInfoCircle::Select(p,r,ip);
      }else if(kind==TextureKind::Icon&&HeaderCircle::enabled){
        HeaderIcon::Info hi{};changed=HeaderIcon::Select(p,r,nullptr,ip,copy,hi);HeaderIcon::Report(hi,changed);
      }else if(kind==TextureKind::Backdrop&&HeaderCircle::enabled){
        HeaderBackdrop::Info bi{};changed=HeaderBackdrop::Select(p,r,ip,copy,bi);HeaderBackdrop::Report(bi,changed);
      }
    }
    TextureLab::HeaderCircleArt::NativeScope matteScope(matteCircle,playerInfo);
    stock(changed?copy:p,r);
}
bool Install(){
    if(tried)return installed;tried=true;if(GetModuleHandleW(nullptr)!=reinterpret_cast<HMODULE>(0x400000))return false;
    constexpr uint8_t portraitHash[]={0xdc,0x37,0x43,0xa1,0x8e,0x82,0x33,0x3d,0x1b,0xb9,0xa9,0x41,0x22,0xf3,0x83,0x3f,0x50,0x17,0x88,0x9c,0x48,0x27,0xd8,0x2f,0x98,0x20,0x88,0x11,0xbf,0xa2,0x15,0x81};
    if(!ButtonTrial::ArchivesExact()||!ButtonTrial::ArchiveExact(L"data0\\UIS_LIB_PLAYER_PORT.dat",161610876,portraitHash)){Log("PortraitCenter: exact archive mismatch; stock retained.");return false;}
    HeaderCircle::enabled=HeaderCircle::VerifyArchive();Log("HeaderCircle: exact FRONT_END archive %s.",HeaderCircle::enabled?"verified":"mismatch; stock retained");
    if(!Safe(Target,sizeof Prologue)||!Safe(Caller-7,sizeof CallSite)||!Safe(0x6d9200,sizeof RegistryCode))return false;
    __try{if(memcmp(reinterpret_cast<const void*>(Target),Prologue,sizeof Prologue)||memcmp(reinterpret_cast<const void*>(Caller-7),CallSite,sizeof CallSite)||memcmp(reinterpret_cast<const void*>(0x6d9200),RegistryCode,sizeof RegistryCode)){Log("PortraitCenter: native signature mismatch; stock retained.");return false;}}__except(EXCEPTION_EXECUTE_HANDLER){return false;}
    HANDLE list[128]{};unsigned n=0;bool safe=true;HANDLE snap=CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD,0);if(snap==INVALID_HANDLE_VALUE)return false;
    THREADENTRY32 e{};e.dwSize=sizeof e;if(!Thread32First(snap,&e))safe=false;else do{if(e.th32OwnerProcessID!=GetCurrentProcessId()||e.th32ThreadID==GetCurrentThreadId())continue;if(n>=sizeof(list)/sizeof(list[0])){safe=false;break;}auto h=OpenThread(THREAD_SUSPEND_RESUME|THREAD_GET_CONTEXT|THREAD_SET_CONTEXT|THREAD_QUERY_INFORMATION,FALSE,e.th32ThreadID);if(!h){safe=false;break;}list[n++]=h;}while(Thread32Next(snap,&e));
    if(safe&&GetLastError()!=ERROR_NO_MORE_FILES)safe=false;CloseHandle(snap);
    if(safe&&DetourTransactionBegin()==NO_ERROR){bool ok=DetourAttach(reinterpret_cast<PVOID*>(&stock),reinterpret_cast<PVOID>(&Hook))==NO_ERROR;if(ok)ok=DetourUpdateThread(GetCurrentThread())==NO_ERROR;for(unsigned i=0;i<n&&ok;i++)ok=DetourUpdateThread(list[i])==NO_ERROR;if(ok)installed=DetourTransactionCommit()==NO_ERROR;else DetourTransactionAbort();}
    for(unsigned i=0;i<n;i++)CloseHandle(list[i]);Log("PortraitCenter: exact HD player portrait native renderer hook %s.",installed?"active":"failed closed");return installed;
}
}