#pragma once
#include "ButtonVectors.h"
#include "ButtonRoutes.generated.h"
namespace ButtonTrial {
using QuadFn=void(__cdecl*)(const void*);
constexpr uintptr_t Target=0x6de950, Caller=0x6df3e7, TransformGlobal=0x8d4f48;
constexpr uint8_t Prologue[]={0x81,0xec,0x0c,0x01,0x00,0x00,0xa1,0x00,0x61,0x8e,0x00};
constexpr uint8_t CallSite[]={0x56,0xe8,0x69,0xf5,0xff,0xff,0x83,0xc4,0x04};
constexpr uint8_t TransformCode[]={0xa1,0x48,0x4f,0x8d,0x00,0xc3};
QuadFn stock=reinterpret_cast<QuadFn>(Target);
bool tried=false,installed=false;
unsigned seen[26][84]{};
constexpr uintptr_t VmGlobals[]={0x925af4,0x925af8,0x925afc,0x925b00};
// Only committed readable spans, entirely in a single native memory region. No engine data writes.
bool ReadSpan(const void* p,unsigned n){return NativeReadMemo::Read(p,n);}
bool NativeCaller(uintptr_t ip){return ip==Caller;}
// Exact immutable archive inventory and live VM registration, not mutable raw draw geometry.
struct Owner {const ButtonRoutes::Route* route=nullptr;uintptr_t base=0;unsigned offset=0;int role=-1;unsigned reason=0;};
struct Lookup {const ButtonRoutes::Route* map[26][84]{};constexpr Lookup(){for(const auto& r:ButtonRoutes::routes)if(r.group<26&&r.member<84)map[r.group][r.member]=&r;}};
constexpr Lookup Routes{};
inline const ButtonRoutes::Route* Route(unsigned g,unsigned m){return g<26&&m<84&&!(g==11&&(m==56||m==74))?Routes.map[g][m]:nullptr;}
// Reason 1=seen scene header mismatch; 2=quad inside known scene but no exact offset;
// 3=descriptor resource no longer untextured; 4=unknown palette; 5=normal; 6=hover/focus;
// 7=dim/disabled; 8=active menu route but native quad outside known scene. Never emit every frame.
Owner Locate(const void* p,const uintptr_t (&globals)[4]=VmGlobals){
    Owner out{},recent{};const auto w=reinterpret_cast<uintptr_t>(p);if(!w)return out;
    __try{
        uintptr_t contexts[4]{};
        for(unsigned gi=0;gi<4;++gi){
            const auto ctx=*reinterpret_cast<const uintptr_t*>(globals[gi]);if(!ctx)continue;
            bool repeat=false;for(unsigned i=0;i<gi;++i)if(contexts[i]==ctx)repeat=true;
            if(repeat)continue;contexts[gi]=ctx;
            const auto n=*reinterpret_cast<const unsigned*>(ctx+0x44);const auto rows=*reinterpret_cast<const uintptr_t*>(ctx+0x48);
            if(!n||n>224||!rows)continue;
            for(unsigned i=0;i<n;++i){
                const auto row=rows+20*i;const auto base=*reinterpret_cast<const uintptr_t*>(row+16);
                if(!base)continue;
                const auto g=*reinterpret_cast<const uint16_t*>(row+4),m=*reinterpret_cast<const uint16_t*>(row+6);const auto* r=Route(g,m);
                if(!r)continue;
                if(!recent.route||gi==0)recent={r,base,0xffffffffu,-1,8};
                if(w<base||w-base>=r->size)continue;
                const unsigned off=unsigned(w-base);
                // Exact original relocated scene shape; no route16/7 expansion match because that route contains no registered button family.
                if(*reinterpret_cast<const unsigned*>(base)!=r->objects||*reinterpret_cast<const uintptr_t*>(base+4)!=base+r->objectOffset||*reinterpret_cast<const unsigned*>(base+8)!=r->descriptors||*reinterpret_cast<const uintptr_t*>(base+12)!=base+r->descriptorOffset){
                    if(!out.route)out={r,base,off,-1,1};continue;
                }
                const int role=ButtonRoutes::Role(*r,off);
                if(role<0){if(!out.route)out={r,base,off,-1,2};continue;}
                if(out.role>=0&&(out.base!=base||out.route!=r))return {};
                out={r,base,off,role,0};
            }
        }
    }__except(EXCEPTION_EXECUTE_HANDLER){return {};}
    return out.route?out:recent;
}
inline uint32_t Word(const uint8_t* p){uint32_t v=0;memcpy(&v,p,4);return v;}
inline bool QuadResource(const uint8_t* p){
    // VM setters alter flags, vertices, RGB, alpha, UV and +16/18. They are intentionally not compared.
    // Guard that this exact known route descriptor still renders the untextured/non-palette path.
    return p&&!(p[0]&2)&&Word(p+4)==0xffffffffu&&Word(p+8)==0xffffffffu&&(Word(p+12)==0||Word(p+12)==0xffffffffu);
}
inline bool Gray(const uint8_t* p){return p[0]==p[1]&&p[1]==p[2];}
inline bool GrayGradient(const uint8_t* p){return Gray(p+20)&&Gray(p+24)&&Gray(p+28)&&Gray(p+32)&&p[20]==p[24]&&p[28]==p[32];}
inline unsigned AlphaSum(const uint8_t* p){return unsigned(p[23])+p[27]+p[31]+p[35];}
// Family-level state: actual center alpha and native edge highlights select one coherent palette;
// no per-corner mismatch. Preserve actual alpha and native RGB/alpha transform. Unknown colored
// palettes remain stock to avoid recoloring an unrelated selection style.
unsigned FamilyState(const uint8_t* family,unsigned n,bool identity){
    if(!GrayGradient(family))return 4;
    const unsigned alpha=AlphaSum(family);bool highlighted=false;
    for(unsigned r=1;r<n;++r){if(r==4)continue;const auto* e=family+r*76;for(unsigned v=0;v<4;++v){const auto* c=e+20+v*4;if(!Gray(c))return 4;const auto prior=ModernButtonVectors::Pattern[r][20+v*4];if(c[0]>prior&&c[0]>=240)highlighted=true;}}
    if(alpha<4*160)return 7;
    if(alpha>4*160||highlighted)return 6;
    // Nonidentity native color/alpha transform remains in force; never replace it or manufacture a focus flag.
    (void)identity;return 5;
}
struct DrawInfo {Owner owner{};unsigned state=0;bool identity=false;unsigned alpha=0,top=0,bottom=0;};
bool Select(const void* p,const uint32_t* transform,uintptr_t ip,uint8_t (&local)[ModernButtonVectors::Size],DrawInfo& info,const uintptr_t (&globals)[4]=VmGlobals){
    info={};if(!NativeCaller(ip))return false;__try{if(!QuadResource(static_cast<const uint8_t*>(p)))return false;}__except(EXCEPTION_EXECUTE_HANDLER){return false;}info.owner=Locate(p,globals);const auto& o=info.owner;
    if(o.role<0||!o.route)return false;
    if(!ReadSpan(transform,32)){info.state=3;return false;}
    __try{
        uint32_t x[8]{};memcpy(x,transform,sizeof x);info.identity=ModernButtonVectors::IsIdentity(x);
        const unsigned familyOffset=o.offset-unsigned(o.role)*76;const auto* family=reinterpret_cast<const uint8_t*>(o.base+familyOffset);
        const unsigned n=ButtonRoutes::Role(*o.route,familyOffset+4*76)==4?7:4;
        if(familyOffset+76*n>o.route->descriptorOffset||!ReadSpan(family,n*76)){info.state=3;return false;}
        for(unsigned j=0;j<n;++j)if(ButtonRoutes::Role(*o.route,familyOffset+j*76)!=int(j)||!QuadResource(family+j*76)){info.state=3;return false;}
        info.alpha=AlphaSum(family)/4;info.top=family[20];info.bottom=family[28];
        info.state=FamilyState(family,n,info.identity);if(info.state==4)return false;
        // Matte medium-light gray for black labels. Complete family uses one matching edge RGB.
        // Active native alpha/edge highlight selects visibly brighter body and edge, disabled
        // retains native dimmed alpha/transform. All original geometry/cache/UV/flags copied unchanged.
        constexpr uint8_t normalTop[]={218,220,224},normalBottom[]={195,198,202},normalEdge[]={132,135,140};
        constexpr uint8_t hoverTop[]={247,248,250},hoverBottom[]={228,231,235},hoverEdge[]={184,188,194};
        const bool active=info.state==6;const auto* top=active?hoverTop:normalTop;const auto* bottom=active?hoverBottom:normalBottom;const auto* edge=active?hoverEdge:normalEdge;
        memcpy(local,p,sizeof local);for(unsigned v=0;v<4;++v){const uint8_t* color=(o.role==0||o.role==4)?(v<2?top:bottom):edge;memcpy(local+20+v*4,color,3);}
        return true;
    }__except(EXCEPTION_EXECUTE_HANDLER){info.state=3;return false;}
}
void Report(const DrawInfo& info,bool applied){
    const auto& o=info.owner;if(!o.route)return;const unsigned reason=applied?info.state:(info.state?info.state:o.reason);
    if(!reason||reason>8)return;auto& marks=seen[o.route->group][o.route->member];const unsigned bit=1u<<reason;if(marks&bit)return;marks|=bit;
    Log("ModernButton: route %u/%u offset=%x role=%d %s state=%u center-alpha=%u rgb=%u/%u transform=%s.",o.route->group,o.route->member,o.offset,o.role,applied?"palette APPLIED":"stock fallback",reason,info.alpha,info.top,info.bottom,info.identity?"identity":"native-state");
}
const uint32_t* NativeTransform(){
    __try{return *reinterpret_cast<const uint32_t* const*>(TransformGlobal);}
    __except(EXCEPTION_EXECUTE_HANDLER){return nullptr;}
}
#include "TabBackingRuntime.h"
#include "FlyoutHoverNative.h"
void DrawWithContext(const void* p,const uint32_t* t,uintptr_t ip){
    TextureLab::FlyoutHoverDraw::NativeScope hover(p,ip,FlyoutHoverNative::Verify);
    uint8_t tab[76]{},local[ModernButtonVectors::Size]{};DrawInfo info{};bool tabSelected=false,applied=false;
    {NativeReadMemo::Scope memory;tabSelected=TabBacking::Select(p,ip,tab);if(!tabSelected){applied=Select(p,t,ip,local,info);Report(info,applied);}}
    stock(tabSelected?tab:(applied?local:p));
}
void __cdecl Hook(const void* p){
    const auto ip=reinterpret_cast<uintptr_t>(_ReturnAddress());
    if(!NativeCaller(ip)||!installed){stock(p);return;}
    DrawWithContext(p,NativeTransform(),ip);
}
bool ArchiveExact(const wchar_t* leaf,uint64_t size,const uint8_t (&want)[32]){
    wchar_t path[MAX_PATH]{};const auto n=GetModuleFileNameW(nullptr,path,MAX_PATH);if(!n||n>=MAX_PATH)return false;
    auto* slash=wcsrchr(path,L'\\');if(!slash||wcscpy_s(slash+1,MAX_PATH-size_t(slash+1-path),leaf))return false;
    HANDLE f=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_FLAG_SEQUENTIAL_SCAN,nullptr);if(f==INVALID_HANDLE_VALUE)return false;
    LARGE_INTEGER bytes{};bool ok=GetFileSizeEx(f,&bytes)&&uint64_t(bytes.QuadPart)==size;HCRYPTPROV provider=0;HCRYPTHASH hash=0;uint8_t buf[65536],digest[32]{};DWORD got=0,digestSize=32;uint64_t total=0;
    if(ok)ok=CryptAcquireContextW(&provider,nullptr,nullptr,PROV_RSA_AES,CRYPT_VERIFYCONTEXT)&&CryptCreateHash(provider,CALG_SHA_256,0,0,&hash);
    if(ok){while((ok=ReadFile(f,buf,sizeof buf,&got,nullptr)!=FALSE)&&got){total+=got;if(total>size||!CryptHashData(hash,buf,got,0)){ok=false;break;}}}
    if(ok)ok=total==size&&CryptGetHashParam(hash,HP_HASHVAL,digest,&digestSize,0)&&digestSize==32&&!memcmp(digest,want,32);
    if(hash)CryptDestroyHash(hash);if(provider)CryptReleaseContext(provider,0);CloseHandle(f);return ok;
}
bool ArchivesExact(){
    constexpr uint8_t all[]={0x5a,0x0b,0x01,0x3e,0x29,0x11,0x07,0x48,0xbe,0xcd,0xd2,0xe7,0xeb,0xad,0xda,0xc7,0xf9,0xa3,0xc6,0x8a,0x44,0x54,0x51,0x49,0xdb,0x48,0xc6,0x8c,0xfe,0x94,0xd4,0xc2},popup[]={0x68,0x71,0x48,0x5e,0x58,0x00,0xda,0xbb,0xf6,0x80,0x70,0xa5,0xb8,0x13,0xd9,0x5d,0xec,0xcb,0xca,0xb4,0x61,0x58,0x30,0xcb,0x14,0xf0,0xbd,0xc3,0xa3,0x06,0x7d,0xb9};
    return ArchiveExact(L"data0\\UIS_GRP_ALL.dat",28436480,all)&&ArchiveExact(L"data0\\UIS_GRP_POPUPS.dat",803240,popup);
}
// Guard absolute native image and the sole direct call site; use atomic Detours publication and
// enlist every extant process thread. On any failure keep the native renderer unchanged.
bool Install(){
    if(tried)return installed;tried=true;
    if(GetModuleHandleW(nullptr)!=reinterpret_cast<HMODULE>(0x400000))return false;
    if(!ArchivesExact()){Log("ModernButton: exact scene archive mismatch; route palette disabled.");return false;}
    if(!ReadSpan(reinterpret_cast<const void*>(Target),sizeof Prologue)||!ReadSpan(reinterpret_cast<const void*>(Caller-6),sizeof CallSite)||!ReadSpan(reinterpret_cast<const void*>(0x6da150),sizeof TransformCode))return false;
    __try{
        if(memcmp(reinterpret_cast<const void*>(Target),Prologue,sizeof Prologue)||memcmp(reinterpret_cast<const void*>(Caller-6),CallSite,sizeof CallSite)||memcmp(reinterpret_cast<const void*>(0x6da150),TransformCode,sizeof TransformCode)){Log("ModernButton: native signature mismatch; stock retained.");return false;}
    }__except(EXCEPTION_EXECUTE_HANDLER){return false;}
    HANDLE list[128]{};unsigned n=0;bool safe=true;HANDLE snap=CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD,0);
    if(snap==INVALID_HANDLE_VALUE)return false;THREADENTRY32 e{};e.dwSize=sizeof e;
    if(!Thread32First(snap,&e))safe=false;
    else do{
        if(e.th32OwnerProcessID!=GetCurrentProcessId()||e.th32ThreadID==GetCurrentThreadId())continue;
        if(n>=sizeof(list)/sizeof(list[0])){safe=false;break;}HANDLE h=OpenThread(THREAD_SUSPEND_RESUME|THREAD_GET_CONTEXT|THREAD_SET_CONTEXT|THREAD_QUERY_INFORMATION,FALSE,e.th32ThreadID);
        if(!h){safe=false;break;}list[n++]=h;
    }while(Thread32Next(snap,&e));
    if(safe&&GetLastError()!=ERROR_NO_MORE_FILES)safe=false;CloseHandle(snap);
    if(safe&&DetourTransactionBegin()==NO_ERROR){
        bool ok=DetourAttach(reinterpret_cast<PVOID*>(&stock),reinterpret_cast<PVOID>(&Hook))==NO_ERROR;
        if(ok)ok=DetourUpdateThread(GetCurrentThread())==NO_ERROR;
        for(unsigned i=0;i<n&&ok;++i)ok=DetourUpdateThread(list[i])==NO_ERROR;
        if(ok)installed=DetourTransactionCommit()==NO_ERROR;else DetourTransactionAbort();
    }
    for(unsigned i=0;i<n;++i)CloseHandle(list[i]);Log("ModernButton: route-bound untextured native renderer hook %s.",installed?"active":"failed closed");return installed;
}
}
