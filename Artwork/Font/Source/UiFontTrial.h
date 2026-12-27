#pragma once
// Included inside TextureLab after the stock badge policy. Licensed Sofia Sans release UI.
#include "UiFontPolicy.h"
#include "UiFontData.generated.h"
#include "SuppliedFontData.generated.h"
#include "EditableFontData.generated.h"
#include "EditableFontRoutes.generated.h"
#include "FlyoutCenter.generated.h"
#include "ContractYearCenter.generated.h"
namespace UiFontTrial {
using WidgetFn=void(__cdecl*)(void*);
WidgetFn widgetStock=reinterpret_cast<WidgetFn>(0x6dcc10);
WidgetFn wrapStock=reinterpret_cast<WidgetFn>(0x6dc760);
using RenderFn=int(__cdecl*)(void*,const char*,unsigned,float,const void*);
using WidthFn=int(__cdecl*)(void*,const char*,unsigned);
using CharFn=int(__cdecl*)(void*,unsigned);
RenderFn renderStock=reinterpret_cast<RenderFn>(0x696e00);
WidthFn widthStock=reinterpret_cast<WidthFn>(0x6979d0);
CharFn charStock=reinterpret_cast<CharFn>(0x697b30);
void __cdecl Widget(void*);void __cdecl Wrap(void*);
int __cdecl Render(void*,const char*,unsigned,float,const void*);
int __cdecl Width(void*,const char*,unsigned);
int __cdecl CharWidth(void*,unsigned);
void CharWidthEntry();
thread_local bool metricScope=false,cloneDraw=false,fixedEditScope=false,flyoutCenterScope=false;
thread_local unsigned cloneSuccess=0,cloneFailure=0;
bool tried=false,installed=false;
volatile LONG stopped=0;
thread_local int widgetStrike=-1;
thread_local bool shieldSharedAlias=true;
thread_local unsigned ownerRoute=0xffff;
unsigned witnessed[26][84]{}; unsigned drawRejected[26][84]{}; unsigned ownerRejected[26][84]{}; unsigned metricRejected[26][84]{};
constexpr uintptr_t VmGlobals[]={0x925af4,0x925af8,0x925afc,0x925b00};
constexpr unsigned char Code[]={0x83,0xec,0x24,0x53,0x55,0x56,0x57,0x6a,0x01,0xe8,0xe2,0xc5,0xff,0xff};

struct Signature { uintptr_t address; unsigned char bytes[11]; };
constexpr Signature signatures[]={
    {0x6dd16c,{0x8b,0x54,0x24,0x0c,0x33,0xc9,0x8a,0x0c,0x30,0x8b,0x02}},
    {0x6dc760,{0x83,0xec,0x28,0x53,0x56,0x57,0x33,0xff,0x6a,0x01,0x89}},
    {0x696e00,{0xb8,0xc0,0x1b,0x00,0x00,0xe8,0x96,0x74,0x16,0x00,0x8b}},
    {0x6979d0,{0x83,0xec,0x1c,0xa0,0x94,0x52,0xdb,0x00,0x56,0x33,0xf6}},
    {0x697b30,{0x53,0x8a,0x5c,0x24,0x0c,0x56,0x8b,0x74,0x24,0x0c,0x0f}},
    {0x6dd60c,{0xe8,0xff,0xf5,0xff,0xff,0x83,0xc4,0x04,0x5e,0x5b,0xc3}},
    {0x6d0ae0,{0xe8,0x9b,0xfe,0xff,0xff,0x6a,0x04,0x6a,0x01,0x6a,0x00}},
    {0x6c60d1,{0xff,0x91,0x4c,0x01,0x00,0x00,0xa3,0xbc,0xaf,0xe1,0x00}},
    {0x57651b,{0x8b,0x15,0xf4,0x5a,0x92,0x00,0x83,0xc4,0x5c,0x52,0xe8}},
    {0x57672f,{0x8b,0x0d,0xf8,0x5a,0x92,0x00,0x51,0xe8,0x85,0xf6,0xff}},
    {0x57693b,{0xa1,0xfc,0x5a,0x92,0x00,0x50,0xe8,0x7a,0xf4,0xff,0xff}},
    {0x576b67,{0x8b,0x0d,0x00,0x5b,0x92,0x00,0x83,0xc4,0x54,0x51,0xe8}},
    {0x6dd5ef,{0x8b,0x44,0x24,0x0c,0x8b,0x50,0x20,0x03,0xd0,0x50,0x89}},
    {0x6e1452,{0xc7,0x00,0x5f,0x53,0x49,0x55,0x89,0x48,0x04,0x89,0x88}},
    {0x6d9200,{0x8b,0x44,0x24,0x04,0x8b,0x04,0x85,0x4c,0xf8,0xe3,0x00}},
    {0x6dcc22,{0x0f,0xbe,0x4e,0x02,0x0f,0xbe,0x56,0x03,0x51,0x52,0x50}},
    {0x6dcfac,{0x8b,0x45,0x00,0x50,0xe8,0x4b,0x9e,0xfb,0xff,0xdb,0x44}},
};
int ExactScope(const void* widget,bool& sharedAlias,const uintptr_t (&globals)[4]=VmGlobals,bool* edit=nullptr,bool* center=nullptr) {
    const auto w=reinterpret_cast<uintptr_t>(widget);
    if(!w)return -1;
    __try {
        const auto* ob=reinterpret_cast<const BYTE*>(widget);
        const unsigned strike=ob[2];
        if(!UiFontPolicy::Font(strike,ob[3]))return -1;
        const uintptr_t desc=*reinterpret_cast<const uintptr_t*>(w+0x20);
        if(!desc)return -1;
        uintptr_t contexts[_countof(VmGlobals)]{},owner=0;
        for(unsigned gi=0;gi<_countof(VmGlobals);++gi){
            const auto ctx=*reinterpret_cast<const uintptr_t*>(globals[gi]);
            if(!ctx)continue;
            bool duplicate=false;
            for(unsigned i=0;i<gi;++i)if(contexts[i]==ctx)duplicate=true;
            if(duplicate)continue;
            contexts[gi]=ctx;
            const auto count=*reinterpret_cast<const unsigned*>(ctx+0x44);
            if(!count)continue;
            
            const auto array=*reinterpret_cast<const uintptr_t*>(ctx+0x48);
            if(count>224||!array)continue;
            for(unsigned i=0;i<count;++i){
                const auto row=array+0x14*i;
                const auto base=*reinterpret_cast<const uintptr_t*>(row+0x10);
                if(!base||w<base||w-base>=UiFontPolicy::MaxSceneBytes)continue;
                const auto group=*reinterpret_cast<const unsigned short*>(row+4);
                const auto member=*reinterpret_cast<const unsigned short*>(row+6);
                auto r=UiFontRoutes::Get(group,member);
                // Existing Edit Player mod clones the exact 16/7 stock scene, appending
                // five objects/four descriptors and relocating both tables. Verified live.
                if(group==16&&member==7&&*reinterpret_cast<const unsigned*>(base)==1421&&
                   *reinterpret_cast<const uintptr_t*>(base+4)==base+0xafd00&&
                   *reinterpret_cast<const unsigned*>(base+8)==779&&
                   *reinterpret_cast<const uintptr_t*>(base+12)==base+0xb6e00&&
                   *reinterpret_cast<const unsigned*>(base+16)==190&&
                   *reinterpret_cast<const uintptr_t*>(base+20)==base+0xb92fc){
                    r={759923,1421,779,0xb6e00,true};
                }
                if(!r.size||w-base<48+r.objects*20||w-base>=r.descriptorOffset||r.descriptorOffset-(w-base)<36)continue;
                
                if(*reinterpret_cast<const unsigned*>(base)!=r.objects||
                   *reinterpret_cast<const unsigned*>(base+8)!=r.descriptors||
                   *reinterpret_cast<const uintptr_t*>(base+0xc)!=base+r.descriptorOffset)continue;
                if(!r.allow)return -1;
                if((desc&3)||*reinterpret_cast<const unsigned*>(desc)!=1){auto& miss=ownerRejected[group][member];if(!(miss&1)){miss|=1;Log("UiFontCoverage: route %u/%u descriptor not usable; stock.",group,member);}continue;}
                const unsigned len=*reinterpret_cast<const unsigned*>(desc+4);
                const auto txt=*reinterpret_cast<const uintptr_t*>(desc+8);
                if(!txt||!len||len>65536){auto& miss=ownerRejected[group][member];if(!(miss&2)){miss|=2;Log("UiFontCoverage: route %u/%u text not usable; stock.",group,member);}continue;}
                if(owner&&owner!=base)return -1;
                if(strike==11||strike==12||strike==15){
                    sharedAlias=false; for(unsigned q=0;q<len;++q){const unsigned a=*reinterpret_cast<const unsigned char*>(txt+q);if(!a)break;if((a>=0xa1&&a<=0xa9)||a==0xab){sharedAlias=true;break;}}
                }
                if(edit)*edit=strike==EditableFontData::Strike&&EditableFontRoutes::Contains(group,member,unsigned(w-base));
                if(center)*center=desc>=base&&desc-base<r.size&&txt>=base&&txt-base<r.size&&
                    (FlyoutCenter::Match(group,member,unsigned(w-base),unsigned(desc-base),unsigned(txt-base),len,strike,ob[3])||
                     (r.size-(txt-base)>=5&&ContractYearCenter::Match(group,member,unsigned(w-base),unsigned(desc-base),unsigned(txt-base),len,strike,ob[3],reinterpret_cast<const char*>(txt))));
                ownerRoute=(group<<8)|member;
                owner=base;
            }
        }
        return owner?int(strike):-1;
    } __except(EXCEPTION_EXECUTE_HANDLER) {return -1;}
}
bool Install(){
    if(tried)return installed;
    if(GetModuleHandleW(nullptr)!=reinterpret_cast<HMODULE>(0x400000))return false;
    __try {
        if(memcmp(reinterpret_cast<const void*>(0x6dcc10),Code,sizeof Code))return false;
        for(const auto& sig:signatures)if(memcmp(reinterpret_cast<const void*>(sig.address),sig.bytes,sizeof sig.bytes))return false;
    } __except(EXCEPTION_EXECUTE_HANDLER){return false;}
    tried=true;
    HANDLE threads[128]{};unsigned n=0;bool safe=true;
    HANDLE snap=CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD,0);
    if(snap==INVALID_HANDLE_VALUE)return false;
    THREADENTRY32 e{};e.dwSize=sizeof e;
    if(!Thread32First(snap,&e))safe=false;
    else do {
        if(e.th32OwnerProcessID!=GetCurrentProcessId()||e.th32ThreadID==GetCurrentThreadId())continue;
        if(n==_countof(threads)){safe=false;break;}
        HANDLE th=OpenThread(THREAD_SUSPEND_RESUME|THREAD_GET_CONTEXT|THREAD_SET_CONTEXT|THREAD_QUERY_INFORMATION,FALSE,e.th32ThreadID);
        if(!th){safe=false;break;}threads[n++]=th;
    }while(Thread32Next(snap,&e));
    CloseHandle(snap);
    if(safe&&DetourTransactionBegin()==NO_ERROR){
        bool ok=DetourUpdateThread(GetCurrentThread())==NO_ERROR;
        for(unsigned i=0;i<n&&ok;++i)ok=DetourUpdateThread(threads[i])==NO_ERROR;
        if(ok)ok=DetourAttach(reinterpret_cast<PVOID*>(&widgetStock),reinterpret_cast<PVOID>(&Widget))==NO_ERROR;
        if(ok)ok=DetourAttach(reinterpret_cast<PVOID*>(&wrapStock),reinterpret_cast<PVOID>(&Wrap))==NO_ERROR;
        if(ok)ok=DetourAttach(reinterpret_cast<PVOID*>(&renderStock),reinterpret_cast<PVOID>(&Render))==NO_ERROR;
        if(ok)ok=DetourAttach(reinterpret_cast<PVOID*>(&widthStock),reinterpret_cast<PVOID>(&Width))==NO_ERROR;
        if(ok)ok=DetourAttach(reinterpret_cast<PVOID*>(&charStock),reinterpret_cast<PVOID>(&CharWidthEntry))==NO_ERROR;
        if(ok)installed=DetourTransactionCommit()==NO_ERROR;else DetourTransactionAbort();
    }
    for(unsigned i=0;i<n;++i)CloseHandle(threads[i]);
    Log("SuppliedFont: native UI metrics + 4x outline hook %s.",installed?"active":"failed closed");
    return installed;
}
struct Match { DWORD member=0,rgb=0,flipped=0,variant=0; };
constexpr DWORD Rejected=0xffffffff;
constexpr GUID MatchKey={0xa085fa9a,0xdb6a,0x4625,{0xaa,0x93,0x13,0x80,0x24,0x47,0xe9,0xbe}};
bool Same(Match a,Match b){return a.member&&a.member==b.member&&a.rgb==b.rgb&&a.flipped==b.flipped&&a.variant==b.variant;}
Match Identify(IDirect3DBaseTexture9* base,unsigned expectedMember){
    Match m{};
    if(!base||expectedMember>=UiFontPolicy::FontCount||base->lpVtbl->GetType(base)!=D3DRTYPE_TEXTURE)return m;
    auto* t=reinterpret_cast<IDirect3DTexture9*>(base);
    DWORD n=sizeof m;
    if(SUCCEEDED(t->lpVtbl->GetPrivateData(t,MatchKey,&m,&n))&&n==sizeof m){
        if(m.member==expectedMember+1&&m.flipped<=1&&m.rgb<=0xffffff)return m;
        if(m.member==Rejected||m.member>0)return {};
    }
    m={};
    const auto& art=UiFontData::Faces[expectedMember];
    D3DSURFACE_DESC desc{};
    if(FAILED(t->lpVtbl->GetLevelDesc(t,0,&desc))||
       !UiFontPolicy::Format(desc.Width,desc.Height,art.w,art.h,t->lpVtbl->GetLevelCount(t),PixelSize(desc.Format)))return {};
    D3DLOCKED_RECT lock{};
    if(FAILED(t->lpVtbl->LockRect(t,0,&lock,nullptr,D3DLOCK_READONLY|D3DLOCK_NO_DIRTY_UPDATE)))return {};
    bool normal=true,flip=true,color=false;
    bool ok=lock.pBits&&UiFontPolicy::Pitch(art.w,PixelSize(desc.Format),lock.Pitch);
    if(ok){
        for(unsigned y=0;y<art.h&&ok&&(normal||flip);++y){
            const auto* row=static_cast<const BYTE*>(lock.pBits)+y*lock.Pitch;
            for(unsigned x=0;x<art.w;++x){
                const DWORD v=ReadTexel(row,x,desc.Format);
                const unsigned alpha=v>>24;
                if(alpha%17){ok=false;break;}
                if(normal&&alpha/17!=UiFontData::Native(art,y*art.w+x))normal=false;
                if(flip&&alpha/17!=UiFontData::Native(art,(art.h-1-y)*art.w+x))flip=false;
                if(alpha){
                    if(!color){m.rgb=v&0xffffff;color=true;}
                    else if((v&0xffffff)!=m.rgb){ok=false;break;}
                }
                if(!normal&&!flip)break;
            }
        }
    }
    if(FAILED(t->lpVtbl->UnlockRect(t,0)))return {};
    if(ok&&color&&normal!=flip){
        m.member=expectedMember+1;m.flipped=flip?1:0;
        t->lpVtbl->SetPrivateData(t,MatchKey,&m,sizeof m,0);
        return m;
    }
    // Only the explicit source-member classifier asks for Identify; use
    // retryable stock fallback on unreadable or mismatched source data.
    return {};
}
struct Replacement { Match m{};IDirect3DTexture9* texture=nullptr;unsigned bytes=0;unsigned long long use=0; };
constexpr unsigned SlotCount=32;
Replacement cache[SlotCount]{};
SRWLOCK lock=SRWLOCK_INIT;
IDirect3DDevice9* activeDevice=nullptr;
D3DCAPS9 caps{};
bool capsReady=false;
unsigned resident=0;
unsigned long long stamp=0;
unsigned createdMask=0;
volatile LONG drawLogged=0;
void Retire(Replacement& slot){
    if(!slot.texture)return;
    resident-=slot.bytes;
    Release(slot.texture);
    slot={};
}
void ResetLocked(IDirect3DDevice9* d){
    if(d==activeDevice)return;
    for(auto& slot:cache)Retire(slot);
    resident=0;stamp=0;createdMask=0;
    activeDevice=d;
    caps={};
    capsReady=d&&SUCCEEDED(d->lpVtbl->GetDeviceCaps(d,&caps));
}
void Reset(IDirect3DDevice9* d){
    AcquireSRWLockExclusive(&lock);
    ResetLocked(d);
    ReleaseSRWLockExclusive(&lock);
}
IDirect3DTexture9* GetLocked(Match m,IDirect3DDevice9* d){
    if(!m.member||m.member>UiFontPolicy::FontCount||!capsReady||d!=activeDevice)return nullptr;
    for(auto& s:cache)if(Same(s.m,m)&&s.texture){
        s.use=++stamp;
        s.texture->lpVtbl->AddRef(s.texture);
        return s.texture;
    }
    if(m.variant>1||(m.variant==1&&m.member!=EditableFontData::Strike+1))return nullptr;
    const auto& art=SuppliedFontData::Faces[m.member-1];
    const unsigned w=(m.variant?EditableFontData::Width:art.w)*4,h=(m.variant?EditableFontData::Height:art.h)*4,bytes=w*h*4;
    if(!UiFontPolicy::Create(w,h,caps.MaxTextureWidth,caps.MaxTextureHeight,caps.MaxTextureAspectRatio,
                             (caps.TextureCaps&D3DPTEXTURECAPS_SQUAREONLY)!=0))return nullptr;
    Replacement* slot=nullptr;
    for(;;){
        Replacement* lru=nullptr;slot=nullptr;
        for(auto& s:cache)
            if(!s.texture){if(!slot)slot=&s;}
            else if(!lru||s.use<lru->use)lru=&s;
        if(slot&&bytes<=UiFontPolicy::CacheBytes-resident)break;
        if(!lru)return nullptr;
        Retire(*lru);
    }
    IDirect3DTexture9* t=nullptr;
    if(FAILED(d->lpVtbl->CreateTexture(d,w,h,1,0,D3DFMT_A8R8G8B8,D3DPOOL_MANAGED,&t,nullptr))||!t)return nullptr;
    D3DLOCKED_RECT dst{};
    if(FAILED(t->lpVtbl->LockRect(t,0,&dst,nullptr,0))){Release(t);return nullptr;}
    auto emit=[&](unsigned x,unsigned y,unsigned a){
        auto* row=reinterpret_cast<DWORD*>(static_cast<BYTE*>(dst.pBits)+y*dst.Pitch);
        row[x]=(DWORD(a)<<24)|m.rgb;
    };
    const bool ok=dst.pBits&&UiFontPolicy::Pitch(w,4,dst.Pitch)&&
        (m.variant?UiFontPolicy::Decode(EditableFontData::Runs,EditableFontData::Count,w,h,m.flipped!=0,emit):
        UiFontPolicy::Decode(SuppliedFontData::Runs+art.first,art.count,w,h,m.flipped!=0,emit));
    const HRESULT unlocked=t->lpVtbl->UnlockRect(t,0);
    if(!ok||FAILED(unlocked)){Release(t);return nullptr;}
    slot->m=m;slot->texture=t;slot->bytes=bytes;slot->use=++stamp;resident+=bytes;
    const unsigned bit=1u<<(m.member-1);
    if(!(createdMask&bit)){
        createdMask|=bit;
        Log("UiFontTrial: exact font%02u bound to %ux%u 4x art, flip=%lu, rgb=%06lx.",
            unsigned(m.member-1),w,h,m.flipped,m.rgb);
    }
    t->lpVtbl->AddRef(t);
    return t;
}
IDirect3DTexture9* Get(Match m,IDirect3DDevice9* d){
    AcquireSRWLockExclusive(&lock);
    auto* out=GetLocked(m,d);
    ReleaseSRWLockExclusive(&lock);
    return out;
}
// Native FNTS raw member header/table verified before using a private font object clone.
// Logical widths/heights and atlas positions are rounded once from the supplied outline;
// raster is 4x but native geometry and line height use original logical units.
struct NativeFont { unsigned words[12]; };
static_assert(sizeof(NativeFont)==0x30,"native font structure");
thread_local const void* checkedSource=nullptr;
thread_local int checkedStrike=-1;
struct SavedMetricScope {
    int strike=widgetStrike;bool shield=shieldSharedAlias,metrics=metricScope,editable=fixedEditScope,centered=flyoutCenterScope;unsigned route=ownerRoute;
    const void* source=checkedSource;int checked=checkedStrike;
    ~SavedMetricScope(){widgetStrike=strike;shieldSharedAlias=shield;metricScope=metrics;fixedEditScope=editable;flyoutCenterScope=centered;ownerRoute=route;checkedSource=source;checkedStrike=checked;}
};
const void* NativeForWidget(unsigned id){
    __try{
        const auto registry=*reinterpret_cast<const uintptr_t*>(0xe3f850);
        if(!registry||id>=19)return nullptr;
        const auto table=*reinterpret_cast<const uintptr_t*>(registry+0xc);
        const auto entries=*reinterpret_cast<const uintptr_t*>(table+1*36+0x20);
        const auto entry=*reinterpret_cast<const uintptr_t*>(entries+id*8+4);
        return entry?*reinterpret_cast<void* const*>(entry):nullptr;
    }__except(EXCEPTION_EXECUTE_HANDLER){return nullptr;}
}
bool VerifyFont(const void* native,unsigned id){
    if(!native||id>=19)return false;
    const auto& a=SuppliedFontData::Faces[id];
    __try{
        const auto* f=static_cast<const NativeFont*>(native);const auto* raw=reinterpret_cast<const BYTE*>(f->words[1]);
        if(!raw||memcmp(raw,SuppliedFontData::NativeHeaders+id*32,32)||
           f->words[2]!=unsigned(reinterpret_cast<uintptr_t>(raw)+32)||
           f->words[4]!=unsigned(reinterpret_cast<uintptr_t>(raw)+a.nativeAtlas)||
           f->words[3]!=(a.nativeKern?unsigned(reinterpret_cast<uintptr_t>(raw)+a.nativeKern):0)||
           memcmp(reinterpret_cast<const void*>(f->words[2]),SuppliedFontData::NativeGlyphs+a.nativeGlyphOffset,a.glyphCount*12))return false;
        if(a.nativeKern&&memcmp(reinterpret_cast<const void*>(f->words[3]),SuppliedFontData::NativeKerns+a.nativeKernOffset,a.nativeKernBytes))return false;
        return true;
    }__except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
bool CloneFont(const void* native,unsigned id,NativeFont& clone,bool render){
    if(id>=19||!metricScope||!SuppliedFontData::Faces[id].enabled||native!=checkedSource||int(id)!=checkedStrike)return false;
    const auto& a=SuppliedFontData::Faces[id];
    __try{
        memcpy(&clone,native,sizeof clone);
        // Editable layout and cursor calculations use the exact stock font. Only
        // rendering uses coherent Sofia vector glyph bounds packed with identical
        // stock advances and flags; native kerning and header/line metrics remain.
        if(fixedEditScope){
            if(id!=EditableFontData::Strike)return false;
            if(render){
                static_assert(sizeof EditableFontData::Glyphs==SuppliedFontData::Faces[EditableFontData::Strike].glyphCount*12,"editable glyph count");
                clone.words[2]=reinterpret_cast<unsigned>(EditableFontData::Glyphs);
                const float u=1.f/float(EditableFontData::Width),v=1.f/float(EditableFontData::Height);
                memcpy(&clone.words[9],&u,4);memcpy(&clone.words[10],&v,4);
            }
            return true;
        }
        clone.words[2]=reinterpret_cast<unsigned>(render&&flyoutCenterScope&&id==FlyoutCenter::Strike?FlyoutCenter::Glyphs.glyphs:(render&&flyoutCenterScope&&id==ContractYearCenter::Strike?ContractYearCenter::Glyphs.glyphs:SuppliedFontData::Glyphs+a.glyphOffset));
        clone.words[3]=a.kernBytes?reinterpret_cast<unsigned>(SuppliedFontData::Kerns+a.kernOffset):0;
        if(render){const float u=1.f/float(a.w),v=1.f/float(a.h);memcpy(&clone.words[9],&u,4);memcpy(&clone.words[10],&v,4);}
        return true;
    }__except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
bool ReadyForMetrics(unsigned id){
    if(!device||!renderThread||id>=19||!SuppliedFontData::Faces[id].enabled||InterlockedCompareExchange(&stopped,0,0)||
      (renderThread&&renderThread!=GetCurrentThreadId()))return false;
    auto* tex=Get({id+1,0xffffff,0,fixedEditScope?1u:0u},device);bool ready=tex!=nullptr;Release(tex);return ready;
}
void EnterWidget(void* w){
    widgetStrike=-1;shieldSharedAlias=true;ownerRoute=0xffff;metricScope=false;fixedEditScope=false;flyoutCenterScope=false;checkedSource=nullptr;checkedStrike=-1;
    if(!installed)return;
    widgetStrike=ExactScope(w,shieldSharedAlias,VmGlobals,&fixedEditScope,&flyoutCenterScope);if(widgetStrike<0||InterlockedCompareExchange(&stopped,0,0)||(shieldSharedAlias&&(widgetStrike==11||widgetStrike==12||widgetStrike==15)))return;
    const auto id=unsigned(widgetStrike);auto native=NativeForWidget(id);
    const bool exact=native&&VerifyFont(native,id);const bool ready=exact&&ReadyForMetrics(id);
    if(ready){metricScope=true;checkedSource=native;checkedStrike=widgetStrike;}
    else if(renderThread&&ownerRoute!=0xffff){auto& seen=metricRejected[ownerRoute>>8][ownerRoute&255];const unsigned bit=1u<<id;if(!(seen&bit)){seen|=bit;Log("SuppliedFont: route %u/%u font%u native metrics fallback (%s).",ownerRoute>>8,ownerRoute&255,id,!native?"font not loaded":!exact?"source identity":"texture preflight");}}
}
struct LayoutRecord {void* widget=nullptr;uintptr_t descriptor=0;bool custom=false;};
LayoutRecord layouts[32768]{};
unsigned LayoutIndex(void* w){return unsigned((reinterpret_cast<uintptr_t>(w)>>2)*2654435761u)>>(32-15);}
void RecordLayout(void* w){
    __try{if(w&&ownerRoute!=0xffff)layouts[LayoutIndex(w)]={w,*reinterpret_cast<const uintptr_t*>(static_cast<BYTE*>(w)+0x20),metricScope&&!fixedEditScope};}__except(EXCEPTION_EXECUTE_HANDLER){}
}
void EnsureLayout(void* w){
    __try{
        if(!w||ownerRoute==0xffff)return;const auto& l=layouts[LayoutIndex(w)];auto* p=static_cast<BYTE*>(w);
        const auto d=*reinterpret_cast<const uintptr_t*>(p+0x20);
        const bool modern=metricScope&&!fixedEditScope;
        if((modern&&(l.widget!=w||l.descriptor!=d||!l.custom))||(!modern&&l.widget==w&&l.descriptor==d&&l.custom))p[1]|=0x80;
    }__except(EXCEPTION_EXECUTE_HANDLER){}
}
void __cdecl Wrap(void* w){SavedMetricScope saved;EnterWidget(w);wrapStock(w);RecordLayout(w);}
void __cdecl Widget(void* w){SavedMetricScope saved;EnterWidget(w);EnsureLayout(w);widgetStock(w);}
int __cdecl Width(void* f,const char* text,unsigned flags){NativeFont clone{};if(widgetStrike>=0&&f==checkedSource&&CloneFont(f,unsigned(widgetStrike),clone,false))return widthStock(&clone,text,flags);return widthStock(f,text,flags);}
int __cdecl CharWidth(void* f,unsigned code){NativeFont clone{};if(widgetStrike>=0&&f==checkedSource&&CloneFont(f,unsigned(widgetStrike),clone,false))return charStock(&clone,code);return charStock(f,code);}
// The native cursor-width helper (6DD0A0) supplies its exact widget in EDI.
// Only its actual 697B30 call at 6DD179 uses this extra owner proof.
int __cdecl CharScoped(uintptr_t ip,void* font,unsigned code,void* widget){
    if(ip!=0x6dd17e)return CharWidth(font,code);
    SavedMetricScope saved;EnterWidget(widget);return CharWidth(font,code);
}
__declspec(naked) void CharWidthEntry(){
    __asm {
        push edi
        push dword ptr [esp+12]
        push dword ptr [esp+12]
        push dword ptr [esp+12]
        call CharScoped
        add esp,16
        ret
    }
}
int __cdecl Render(void* f,const char* text,unsigned flags,float wrap,const void* position){
    NativeFont clone{};if(widgetStrike<0||f!=checkedSource||!CloneFont(f,unsigned(widgetStrike),clone,true))return renderStock(f,text,flags,wrap,position);
    const bool prior=cloneDraw;const unsigned success=cloneSuccess,failure=cloneFailure;cloneDraw=true;cloneSuccess=cloneFailure=0;
    const int result=renderStock(&clone,text,flags,wrap,position);
    const unsigned n=cloneSuccess,bad=cloneFailure;cloneDraw=prior;cloneSuccess=success;cloneFailure=failure;
    if(bad){Log("SuppliedFont: native draw rejected; %u accepted/%u rejected; disabled further replacement.",n,bad);InterlockedExchange(&stopped,1);if(!n)return renderStock(f,text,flags,wrap,position);}
    return result;
}
struct DrawScope {
    IDirect3DDevice9* d=nullptr;IDirect3DBaseTexture9* before=nullptr;IDirect3DTexture9* hd=nullptr;
    bool bound=false;
    DrawScope(IDirect3DDevice9* dev,D3DPRIMITIVETYPE p,UINT count,UINT stride,const void*,const void* ip,bool badge){
        const int expected=widgetStrike;
        if(!cloneDraw||!dev||dev!=device||!installed||InterlockedCompareExchange(&stopped,0,0)||
           (renderThread&&renderThread!=GetCurrentThreadId())||
           !UiFontPolicy::Draw(expected,badge,unsigned(p),count,stride,unsigned(reinterpret_cast<uintptr_t>(ip))))return;
        d=dev;if(FAILED(d->lpVtbl->GetTexture(d,0,&before))||!before)return;
        auto m=Identify(before,unsigned(expected));if(!m.member)return;
        m.variant=fixedEditScope?1u:0u;hd=Get(m,d);
        if(hd)bound=SUCCEEDED(originalSet(d,0,reinterpret_cast<IDirect3DBaseTexture9*>(hd)));
        if(bound&&ownerRoute!=0xffff){auto& seen=witnessed[ownerRoute>>8][ownerRoute&255];const unsigned bit=1u<<expected;if(!(seen&bit)){seen|=bit;Log("SuppliedFont: route %u/%u strike%u native metrics + HD draw verified.",ownerRoute>>8,ownerRoute&255,unsigned(expected));}}
    }
    ~DrawScope(){
        if(bound&&FAILED(originalSet(d,0,before))){
            InterlockedExchange(&stopped,1);
            Log("UiFontTrial: native texture restore FAILED; further substitutions disabled.");
        }
        if(before)before->lpVtbl->Release(before);
        Release(hd);
    }
    DrawScope(const DrawScope&)=delete;
    DrawScope& operator=(const DrawScope&)=delete;
};
}
