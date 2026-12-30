#include <memory>
#include <vector>
#include <cmath>
#include <algorithm>
#include "../../Franchise/Owner Mode/Source/NextBundleFormat.h"
#define WIN32_LEAN_AND_MEAN
#define CINTERFACE
#include <windows.h>
#include <d3d9.h>
#include <windowsx.h>
#include <tlhelp32.h>
#include <detours.h>
#include <cstdio>
#include <cstdarg>
#include <new>
#include <cstring>
#include <wincrypt.h>
#include "DisplayChoice.h"
#ifdef MADDEN_COMBINED_RUNTIME
#include <intrin.h>
#include "../../Gameplay/Runtime/Diagnostics.h"
extern "C" BOOL WINAPI MaddenGameplayTickV1();
static void TickGameplayDisplay() { MaddenGameplayTickV1(); }
#else
#include "GameplayLoader.h"
static void TickGameplayDisplay() { GameplayLoader::Tick(); }
#endif

namespace {
static_assert(sizeof(void*) == 4, "Madden 05 is a 32-bit game.");
#ifndef MADDEN_COMBINED_RUNTIME
HMODULE realD3D;
#endif
INIT_ONCE initialized = INIT_ONCE_STATIC_INIT;
#ifndef MADDEN_COMBINED_RUNTIME
wchar_t logPath[MAX_PATH];
#endif
int mode;   // 0: pass through, 1: trace, 2: windowed, 3: borderless
UINT width, height,frontendWidth,frontendHeight; LONG attemptCounter; bool primaryMonitor,autoResolution,resolvedDisplay;
wchar_t configuredMonitor[CCHDEVICENAME];
HMONITOR selectedMonitor;

BOOL CALLBACK Init(PINIT_ONCE, PVOID, PVOID*) {
    wchar_t game[MAX_PATH], ini[MAX_PATH];
#ifndef MADDEN_COMBINED_RUNTIME
    wchar_t system[MAX_PATH];
    const UINT n = GetSystemDirectoryW(system, MAX_PATH);
    if (n && n + 10 < MAX_PATH) {
        wcscat_s(system, L"\\d3d9.dll");
        realD3D = LoadLibraryW(system);
    }
#endif
    const DWORD len = GetModuleFileNameW(nullptr, game, MAX_PATH);
    auto slash = len && len < MAX_PATH ? wcsrchr(game,L'\\') : nullptr;
    if (!slash || _wcsicmp(slash+1,L"mainapp.exe")) return TRUE;
    slash[1]=0;
    if (wcslen(game) + 24 >= MAX_PATH) return TRUE;
    swprintf_s(ini,L"%sMaddenDisplay.ini",game);
#ifndef MADDEN_COMBINED_RUNTIME
    swprintf_s(logPath,L"%sMaddenDisplay.log",game);
#endif
    const UINT raw = GetPrivateProfileIntW(L"Display",L"Mode",0,ini);
    mode = raw<=3 ? static_cast<int>(raw) : 0;
    primaryMonitor = GetPrivateProfileIntW(L"Display",L"PrimaryMonitor",1,ini) != 0;
    wchar_t resolutionMode[24]={};
    GetPrivateProfileStringW(L"Display",L"ResolutionMode",L"Fixed",resolutionMode,_countof(resolutionMode),ini);
    autoResolution=(_wcsicmp(resolutionMode,L"Desktop")==0);
    GetPrivateProfileStringW(L"Display",L"Monitor",L"",configuredMonitor,_countof(configuredMonitor),ini);
    frontendWidth=GetPrivateProfileIntW(L"Display",L"FrontendWidth",0,ini);
    frontendHeight=GetPrivateProfileIntW(L"Display",L"FrontendHeight",0,ini);
    if(frontendWidth<800 || frontendHeight<600 || frontendWidth>4096 || frontendHeight>2160)frontendWidth=frontendHeight=0;
    width = GetPrivateProfileIntW(L"Display",L"Width",0,ini);
    height = GetPrivateProfileIntW(L"Display",L"Height",0,ini);
    if (width<640 || height<480 || width>4096 || height>2160) width=height=0;
    return TRUE;
}
void Log(const char* fmt, ...) {
#ifdef MADDEN_COMBINED_RUNTIME
    if(!mode) return;
    va_list a; va_start(a,fmt); Gameplay::LogFormatV(L"Display",fmt,a); va_end(a);
#else
    if(!mode || !logPath[0]) return;
    FILE* file=nullptr;
    if(_wfopen_s(&file,logPath,L"a") || !file) return;
    fprintf(file,"[%llu] ",GetTickCount64());
    va_list a; va_start(a,fmt); vfprintf(file,fmt,a); va_end(a);
    fputc('\n',file);
    fclose(file);
#endif
}
#ifndef MADDEN_COMBINED_RUNTIME
template<class Fn> Fn SystemFn(const char* n) {
    InitOnceExecuteOnce(&initialized,Init,nullptr,nullptr);
    return realD3D ? reinterpret_cast<Fn>(GetProcAddress(realD3D,n)) : nullptr;
}
#endif
bool SameProcessWindow(HWND h) {
    DWORD pid=0;
    return h && GetWindowThreadProcessId(h,&pid) && pid==GetCurrentProcessId();
}
HWND MainWindow(HWND a, HWND b) {
    HWND h=SameProcessWindow(a) ? a : b;
    if(h) h=GetAncestor(h,GA_ROOT);
    return SameProcessWindow(h) ? h : nullptr;
}
void ResolveDisplay(HWND game){
    if(resolvedDisplay || mode<2 || (!game && !primaryMonitor && !configuredMonitor[0]))return;
    resolvedDisplay=true;
    MaddenDisplay::PhysicalDpi dpi;
    selectedMonitor=MaddenDisplay::PickMonitor(configuredMonitor,game,primaryMonitor);
    MONITORINFOEXW info={};
    MaddenDisplay::Info(selectedMonitor,info);
    if(autoResolution){
        const auto detected=MaddenDisplay::MonitorPixels(selectedMonitor);
        auto result=MaddenDisplay::Capped(detected);
        if(!MaddenDisplay::Valid(result))
            result=MaddenDisplay::Valid({width,height}) ? MaddenDisplay::Size{width,height}:MaddenDisplay::Size{1920,1080};
        width=frontendWidth=result.width;height=frontendHeight=result.height;
        Log("Desktop resolution: physical=%ux%u configured render=%ux%u",detected.width,detected.height,width,height);
    }
    Log("Selected display=%ls render=%ux%u frontend=%ux%u",info.szDevice,width,height,frontendWidth,frontendHeight);
}
void Params(const char* phase, const D3DPRESENT_PARAMETERS& p) {
    Log("%s: backbuffer=%ux%u windowed=%d format=%d refresh=%u hwnd=%p",phase,
        p.BackBufferWidth,p.BackBufferHeight,p.Windowed,p.BackBufferFormat,p.FullScreen_RefreshRateInHz,p.hDeviceWindow);
    Log("  count=%u samples=%u quality=%lu swap=%u depth=%d depthFormat=%u flags=0x%08lx interval=0x%08x",p.BackBufferCount,p.MultiSampleType,p.MultiSampleQuality,p.SwapEffect,p.EnableAutoDepthStencil,p.AutoDepthStencilFormat,p.Flags,p.PresentationInterval);
}
void Modify(D3DPRESENT_PARAMETERS& p) {
    p.Windowed=TRUE;
    p.FullScreen_RefreshRateInHz=0;
    p.Flags&=~D3DPRESENTFLAG_DEVICECLIP;
    if(width && height) {p.BackBufferWidth=width;p.BackBufferHeight=height;}
}
void Actual(IDirect3DDevice9* d) {
    IDirect3DSwapChain9* s=nullptr;
    if(!d || FAILED(d->lpVtbl->GetSwapChain(d,0,&s)) || !s) return;
    D3DPRESENT_PARAMETERS p={};
    if(SUCCEEDED(s->lpVtbl->GetPresentParameters(s,&p))) Params("actual swap chain",p);
    s->lpVtbl->Release(s);
}
using PresentFn=HRESULT (STDMETHODCALLTYPE*)(IDirect3DDevice9*,const RECT*,const RECT*,HWND,const RGNDATA*);
using ChainFn=HRESULT (STDMETHODCALLTYPE*)(IDirect3DSwapChain9*,const RECT*,const RECT*,HWND,const RGNDATA*,DWORD);
PresentFn realPresent=nullptr,presentEntry=nullptr;
ChainFn realChain=nullptr,chainEntry=nullptr;
IDirect3DDevice9* presentDevice=nullptr;
IDirect3DSwapChain9* presentChain=nullptr;
HWND ownerWindow=nullptr,hostWindow=nullptr;
constexpr UINT_PTR placementTimer=0x4D3035;
constexpr UINT_PTR cursorFocusTimer=0x4D3036;
constexpr wchar_t hostClass[]=L"Madden05NativePresentation";
constexpr UINT togglePresentation=WM_APP+0x305;
constexpr DWORD framedStyle=WS_OVERLAPPED|WS_CAPTION|WS_SYSMENU|WS_THICKFRAME;
HHOOK ownerMessages=nullptr;
DWORD ownerHookThread=0;
bool movableWindow=false,altReturnHeld=false;
void AlignNativeOwner(HWND source,HWND host);
void ToggleHost(HWND h);
LRESULT CALLBACK WatchOwnerMessages(int code,WPARAM w,LPARAM l){
    if(code==HC_ACTION && w==PM_REMOVE && hostWindow && ownerWindow){
        auto& msg=*reinterpret_cast<MSG*>(l);
        const bool down=msg.message==WM_SYSKEYDOWN||msg.message==WM_KEYDOWN;
        const bool up=msg.message==WM_SYSKEYUP||msg.message==WM_KEYUP;
        if((down||up) && msg.wParam==VK_RETURN && GetAncestor(msg.hwnd,GA_ROOT)==ownerWindow &&
           GetForegroundWindow()==ownerWindow && IsWindowEnabled(ownerWindow)){
            const bool alt=(msg.lParam&(1L<<29))!=0;
            if(down&&!alt)altReturnHeld=false;
            if((down&&alt) || (up&&altReturnHeld)){
                if(down){
                    if((msg.lParam&(1L<<30))==0)PostMessageW(hostWindow,togglePresentation,0,0);
                    altReturnHeld=true;
                }else altReturnHeld=false;
                // Never send Alt+Enter's Return to the game as a menu action or
                // let TranslateMessage generate a system character/beep.
                msg.message=WM_NULL;msg.wParam=0;msg.lParam=0;
            }
        }
    }
    return CallNextHookEx(nullptr,code,w,l);
}
void WatchOwner(HWND source){
    const DWORD thread=GetWindowThreadProcessId(source,nullptr);
    if(ownerMessages && ownerHookThread==thread)return;
    if(ownerMessages){UnhookWindowsHookEx(ownerMessages);ownerMessages=nullptr;}
    if(thread==GetCurrentThreadId()){
        ownerMessages=SetWindowsHookExW(WH_GETMESSAGE,WatchOwnerMessages,nullptr,thread);
        if(ownerMessages)ownerHookThread=thread;
        else Log("could not enable Alt+Enter on the game window thread, error=%lu",GetLastError());
    }
}
void CALLBACK PlaceLater(HWND source,UINT,UINT_PTR id,DWORD);
LONG presents=0,warps=0;
UINT menuInputWidth=0,menuInputHeight=0;
decltype(&SetCursorPos) realSetCursor=SetCursorPos;
decltype(&SetPhysicalCursorPos) realPhysicalCursor=SetPhysicalCursorPos;
decltype(&ClipCursor) realClipCursor=ClipCursor;
SRWLOCK cursorClipLock=SRWLOCK_INIT;
RECT maddenClip={};
bool maddenClipValid=false;

void ReleaseMaddenClipLocked(){
    // Another foreground program may have set its own clip after the
    // focus switch. Clear only the matching rectangle this process set.
    RECT now={};
    if(maddenClipValid && GetClipCursor(&now) && EqualRect(&now,&maddenClip)){
        if(realClipCursor(nullptr))Log("released Madden cursor confinement");
        else return;
    }
    maddenClipValid=false;
}

void ReleaseMaddenClip(){
    AcquireSRWLockExclusive(&cursorClipLock);
    ReleaseMaddenClipLocked();
    ReleaseSRWLockExclusive(&cursorClipLock);
}

BOOL WINAPI FocusClipCursor(const RECT* rect){
    AcquireSRWLockExclusive(&cursorClipLock);
    BOOL result=TRUE;
    if(hostWindow && !SameProcessWindow(GetForegroundWindow())){
        ReleaseMaddenClipLocked();
    }else{
        result=realClipCursor(rect);
        if(result)maddenClipValid=rect && GetClipCursor(&maddenClip);
    }
    ReleaseSRWLockExclusive(&cursorClipLock);
    return result;
}
bool KeepHostCursor(int x,int y){
    if(!hostWindow || !ownerWindow)return false;
    const HWND focused=GetForegroundWindow();
    // An unfocused game must never reposition the desktop pointer.
    // When Madden owns focus, preserve the existing owner-thread behavior
    // and let native dialogs handle their own mouse coordinates.
    if(SameProcessWindow(focused) &&
       (focused!=ownerWindow || GetWindowThreadProcessId(ownerWindow,nullptr)!=GetCurrentThreadId()))
        return false;
#ifdef MADDEN_DISPLAY_DIAGNOSTICS
    const LONG n=InterlockedIncrement(&warps);
    if(n<=8 || n%300==0)Log("kept host pointer instead of game warp to (%d,%d), count=%ld",x,y,n);
#else
    (void)x;(void)y;
#endif
    return true;
}
BOOL WINAPI NoHostWarp(int x,int y){return KeepHostCursor(x,y)?TRUE:realSetCursor(x,y);}
BOOL WINAPI NoPhysicalHostWarp(int x,int y){return KeepHostCursor(x,y)?TRUE:realPhysicalCursor(x,y);}

using ResetFn=HRESULT (STDMETHODCALLTYPE*)(IDirect3DDevice9*,D3DPRESENT_PARAMETERS*);
using TargetFn=HRESULT (STDMETHODCALLTYPE*)(IDirect3DDevice9*,DWORD,IDirect3DSurface9*);
using ViewportFn=HRESULT (STDMETHODCALLTYPE*)(IDirect3DDevice9*,const D3DVIEWPORT9*);
using StretchFn=HRESULT (STDMETHODCALLTYPE*)(IDirect3DDevice9*,IDirect3DSurface9*,const RECT*,IDirect3DSurface9*,const RECT*,D3DTEXTUREFILTERTYPE);
ResetFn realReset=nullptr;
TargetFn realTarget=nullptr;
ViewportFn realViewport=nullptr;
StretchFn realStretch=nullptr;
using ScissorFn=HRESULT (STDMETHODCALLTYPE*)(IDirect3DDevice9*,const RECT*);
using StateFn=HRESULT (STDMETHODCALLTYPE*)(IDirect3DDevice9*,D3DRENDERSTATETYPE,DWORD);
ScissorFn realScissor=nullptr;
StateFn realState=nullptr;
struct Size { UINT w,h; };
Size ReadSize(IDirect3DSurface9* surface){
    D3DSURFACE_DESC d={};
    return surface&&SUCCEEDED(surface->lpVtbl->GetDesc(surface,&d)) ? Size{d.Width,d.Height}:Size{};
}
struct ShapeKey { DWORD a,b,c,d,e; };
bool FirstShape(const ShapeKey& key){
    static ShapeKey keys[160]={};static size_t count=0;
    for(size_t i=0;i<count;++i)if(!memcmp(&keys[i],&key,sizeof(key)))return false;
    if(count==_countof(keys))return false;
    keys[count++]=key;return true;
}
void RenderSnapshot(IDirect3DDevice9* d,const RECT* src,const RECT* dst){
#ifdef MADDEN_DISPLAY_DIAGNOSTICS
    if(presents>=24 && presents%300!=0)return;
    IDirect3DSurface9* back=nullptr,*target=nullptr;
    Size b={},r={};D3DVIEWPORT9 v={};
    if(SUCCEEDED(d->lpVtbl->GetBackBuffer(d,0,0,D3DBACKBUFFER_TYPE_MONO,&back))&&back){
        b=ReadSize(back);back->lpVtbl->Release(back);
    }
    if(SUCCEEDED(d->lpVtbl->GetRenderTarget(d,0,&target))&&target){
        r=ReadSize(target);target->lpVtbl->Release(target);
    }
    d->lpVtbl->GetViewport(d,&v);
    if(FirstShape({6,b.w,b.h,v.Width,v.Height})||presents%300==0)
        Log("render snapshot frame=%ld buffer=%ux%u target=%ux%u viewport=%u,%u:%ux%u present-src=%ldx%ld present-dst=%ldx%ld",
            presents,b.w,b.h,r.w,r.h,v.X,v.Y,v.Width,v.Height,
            src?src->right-src->left:0,src?src->bottom-src->top:0,
            dst?dst->right-dst->left:0,dst?dst->bottom-dst->top:0);
#else
    (void)d;(void)src;(void)dst;
#endif
}
Size requestedScene={},actualScene={};
namespace OwnerStateLogos { void Release(); void SetClip(const RECT*); }
#ifdef MADDEN_MODERN_UI_RELEASE
namespace TextureLab { namespace HeaderCircleArt { void Reset(IDirect3DDevice9*); } namespace ClubLogoFilter { void Reset(IDirect3DDevice9*); } }
#endif
HRESULT STDMETHODCALLTYPE TraceReset(IDirect3DDevice9* d,D3DPRESENT_PARAMETERS* p){
#ifdef MADDEN_MODERN_UI_RELEASE
    TextureLab::HeaderCircleArt::Reset(d);TextureLab::ClubLogoFilter::Reset(d);
#endif
    if(d!=presentDevice||!p||!width||!height){
        const HRESULT hr=realReset(d,p);
        if(FAILED(hr))Log("Reset pass-through result=0x%08lx device=%p presentation=%p",hr,d,presentDevice);
        return hr;
    }
    Params("Reset requested",*p);
    Size nativeSize={p->BackBufferWidth,p->BackBufferHeight};
    if(!nativeSize.w || !nativeSize.h){
        RECT r={};HWND window=p->hDeviceWindow ? p->hDeviceWindow : ownerWindow;
        if(window && GetClientRect(window,&r))nativeSize={static_cast<UINT>(r.right),static_cast<UINT>(r.bottom)};
    }
    D3DPRESENT_PARAMETERS local=*p;
    Modify(local);
    if(nativeSize.w<=800 && nativeSize.h<=600){
        local.BackBufferWidth=nativeSize.w;
        local.BackBufferHeight=nativeSize.h;
        if(((nativeSize.w==800 && nativeSize.h==600)||(nativeSize.w==640 && nativeSize.h==480)) && frontendWidth && frontendHeight){
            local.BackBufferWidth=frontendWidth;
            local.BackBufferHeight=frontendHeight;
        }
    }
    const Size configured={local.BackBufferWidth,local.BackBufferHeight};
    OwnerStateLogos::Release();
    Params("Reset selected scene resolution",local);
    const HRESULT hr=realReset(d,&local);
    Log("Reset result=0x%08lx",hr);
    if(SUCCEEDED(hr)){
        requestedScene=nativeSize;
        actualScene=configured;menuInputWidth=actualScene.w;menuInputHeight=actualScene.h;
        *p=local;
        IDirect3DSwapChain9* swap=nullptr;
        if(SUCCEEDED(d->lpVtbl->GetSwapChain(d,0,&swap))&&swap){
            presentChain=swap;swap->lpVtbl->Release(swap);
        }
        Actual(d);
        // Restore the pairing after EA repositions its HWND during a device reset.
        if(hostWindow && SameProcessWindow(ownerWindow))
            SetTimer(ownerWindow,placementTimer,100,PlaceLater);
    }
    return hr;
}
HRESULT STDMETHODCALLTYPE ScaleFrontendScissor(IDirect3DDevice9* d,const RECT* rect){
    if(d!=presentDevice || !rect)return realScissor(d,rect);
    OwnerStateLogos::SetClip(rect);
    const bool first=FirstShape({7,static_cast<DWORD>(rect->left),static_cast<DWORD>(rect->top),static_cast<DWORD>(rect->right),static_cast<DWORD>(rect->bottom)});
    if(first)Log("SetScissorRect=%ld,%ld-%ld,%ld frame=%ld",rect->left,rect->top,rect->right,rect->bottom,presents);
    // On clean desktop-device startup EA can reset at 934x584 and still
    // issue its fixed 800x600 Select Teams clipping rectangles.
    const bool legacyScene=requestedScene.w==800 && requestedScene.h==600;
    const bool teamPanels=rect->left==50 && rect->right==300 &&
        ((rect->top==113 && rect->bottom==313) ||
         (rect->top==313 && rect->bottom==513) ||
         // Practice Setup uses the same 250x200 shape, with a two-pixel gutter.
         (rect->top==315 && rect->bottom==515));
    // Select Sides has narrower panels than Select Teams and Practice Setup.
    const bool sidePanels=rect->left==42 && rect->right==282 &&
        ((rect->top==103 && rect->bottom==313) || (rect->top==313 && rect->bottom==523));
    const bool legacyFull=rect->left==0 && rect->top==0 && rect->right==800 && rect->bottom==600;
    const bool firstRunScene=(requestedScene.w==934 && requestedScene.h==584) ||
        (requestedScene.w==640 && requestedScene.h==480);
    // Owner Mode's relocation map uses a small legacy clip and then resets
    // to an overscan-sized clip. On an enlarged frontend that reset instead
    // clips subsequent widgets at pixel 827,623 unless mapped to the backbuffer.
    const bool relocationFull=legacyScene && rect->left==0 && rect->top==0 &&
        rect->right==827 && rect->bottom==623;
    if((!legacyScene && !(firstRunScene && (teamPanels||sidePanels||legacyFull))) ||
        actualScene.w<800||actualScene.h<600||(actualScene.w==800&&actualScene.h==600)||
        (!relocationFull && (rect->left<0||rect->top<0||rect->right>800||rect->bottom>600)))
        return realScissor(d,rect);
    IDirect3DSurface9* rt=nullptr,*bb=nullptr;
    const bool target=SUCCEEDED(d->lpVtbl->GetRenderTarget(d,0,&rt))&&rt;
    const bool back=SUCCEEDED(d->lpVtbl->GetBackBuffer(d,0,0,D3DBACKBUFFER_TYPE_MONO,&bb))&&bb;
    const bool full=target&&back&&rt==bb;
    if(rt)rt->lpVtbl->Release(rt);
    if(bb)bb->lpVtbl->Release(bb);
    if(!full)return realScissor(d,rect);
    const RECT scaled=relocationFull ? RECT{0,0,static_cast<LONG>(actualScene.w),static_cast<LONG>(actualScene.h)} :
        RECT{MulDiv(rect->left,actualScene.w,800),MulDiv(rect->top,actualScene.h,600),
        MulDiv(rect->right,actualScene.w,800),MulDiv(rect->bottom,actualScene.h,600)};
    if(first)Log("scaled legacy frontend scissor to %ld,%ld-%ld,%ld",scaled.left,scaled.top,scaled.right,scaled.bottom);
    return realScissor(d,&scaled);
}
HRESULT STDMETHODCALLTYPE TraceRenderState(IDirect3DDevice9* d,D3DRENDERSTATETYPE state,DWORD value){
    if(d==presentDevice && (state==D3DRS_SCISSORTESTENABLE || state==D3DRS_STENCILENABLE) &&
         FirstShape({8,static_cast<DWORD>(state),value,0,0}))
        Log("clip render state %u=%lu frame=%ld",state,value,presents);
    return realState(d,state,value);
}
HRESULT STDMETHODCALLTYPE TraceTarget(IDirect3DDevice9* d,DWORD index,IDirect3DSurface9* target){
    if(d==presentDevice && index==0){
        const Size s=ReadSize(target);
        if(FirstShape({1,s.w,s.h,0,0}))Log("SetRenderTarget[0]=%ux%u frame=%ld",s.w,s.h,presents);
    }
    return realTarget(d,index,target);
}
HRESULT STDMETHODCALLTYPE TraceViewport(IDirect3DDevice9* d,const D3DVIEWPORT9* v){
    if(d!=presentDevice||!v)return realViewport(d,v);
    if(FirstShape({2,v->X,v->Y,v->Width,v->Height}))Log("SetViewport=%u,%u:%ux%u frame=%ld",v->X,v->Y,v->Width,v->Height,presents);
    if(!actualScene.w || !actualScene.h || !requestedScene.w || !requestedScene.h || v->X || v->Y ||
            v->Width!=requestedScene.w || v->Height!=requestedScene.h ||
            (v->Width==actualScene.w&&v->Height==actualScene.h))return realViewport(d,v);
    IDirect3DSurface9* target=nullptr,*back=nullptr;
    const bool targetOK=SUCCEEDED(d->lpVtbl->GetRenderTarget(d,0,&target))&&target;
    const bool backOK=SUCCEEDED(d->lpVtbl->GetBackBuffer(d,0,0,D3DBACKBUFFER_TYPE_MONO,&back))&&back;
    const bool isBack=targetOK&&backOK&&target==back;
    if(target)target->lpVtbl->Release(target);
    if(back)back->lpVtbl->Release(back);
    if(!isBack)return realViewport(d,v);
    D3DVIEWPORT9 full=*v;
    full.Width=actualScene.w;full.Height=actualScene.h;
    const HRESULT hr=realViewport(d,&full);
    if(FirstShape({4,v->Width,v->Height,full.Width,full.Height}))
        Log("full backbuffer viewport %ux%u -> %ux%u result=0x%08lx",v->Width,v->Height,full.Width,full.Height,hr);
    return SUCCEEDED(hr)?hr:realViewport(d,v);
}
HRESULT STDMETHODCALLTYPE TraceStretch(IDirect3DDevice9* d,IDirect3DSurface9* source,const RECT* sr,IDirect3DSurface9* dest,const RECT* dr,D3DTEXTUREFILTERTYPE f){
    if(d==presentDevice){
        Size a=ReadSize(source),b=ReadSize(dest);
        if(sr)a=Size{static_cast<UINT>(sr->right-sr->left),static_cast<UINT>(sr->bottom-sr->top)};
        if(dr)b=Size{static_cast<UINT>(dr->right-dr->left),static_cast<UINT>(dr->bottom-dr->top)};
        if(FirstShape({3,a.w,a.h,b.w,b.h}))Log("StretchRect %ux%u -> %ux%u frame=%ld",a.w,a.h,b.w,b.h,presents);
    }
    return realStretch(d,source,sr,dest,dr,f);
}
void LogFrame(HRESULT hr){
    const LONG n=InterlockedIncrement(&presents);
#ifdef MADDEN_DISPLAY_DIAGNOSTICS
    if(n<=3 || n%900==0)Log("native host present #%ld HRESULT=0x%08lx",n,hr);
#else
    // Preserve the first startup presents and report bounded actual failures.
    static LONG failures=0;
    if(n<=3 || (FAILED(hr)&&InterlockedIncrement(&failures)<=3))Log("native host present #%ld HRESULT=0x%08lx",n,hr);
#endif
}
#ifdef MADDEN_MODERN_UI_RELEASE
#include "NativeReadMemo.h"
#include "../../Controller Config/Display Runtime/ModernTextureLab.h"
#include "../../Artwork/UI/Buttons/Source/ButtonTrialRuntime.h"
#include "../../Artwork/Roster/Portraits/Source/PortraitCenterRuntime.h"
#else
#include "../../Controller Config/Display Runtime/TextureLab.h"
#endif
#include "../../Franchise/Owner Mode/Source/NextBundleLoader.h"
#include "../../Franchise/Owner Mode/Source/StateLogosPoc.h"
#include "../../Franchise/Owner Mode/Source/CityFieldsPoc.h"
#include "../../Franchise/Owner Mode/Source/MetroAreaPoc.h"
#include "../../Franchise/Owner Mode/Source/StadiumSelectionTrace.h"
HRESULT STDMETHODCALLTYPE PresentToHost(IDirect3DDevice9* d,const RECT* src,const RECT* dst,HWND window,const RGNDATA* dirty){
    TickGameplayDisplay();
    if(d==presentDevice && hostWindow){
        #ifdef MADDEN_MODERN_UI_RELEASE
        ButtonTrial::Install();PortraitCenter::Install();
#endif
        OwnerStateLogos::TryInstall();OwnerCityFields::TryInstall();OwnerMetroArea::TryInstall();OwnerStadiumTrace::TryInstall();OwnerStateLogos::Draw(d);
        RenderSnapshot(d,src,dst);const HRESULT hr=realPresent(d,src,dst,hostWindow,dirty);TextureLab::Tick(presentDevice);LogFrame(hr);return hr;
    }
    return realPresent(d,src,dst,window,dirty);
}
HRESULT STDMETHODCALLTYPE ChainToHost(IDirect3DSwapChain9* s,const RECT* src,const RECT* dst,HWND window,const RGNDATA* dirty,DWORD flags){
    TickGameplayDisplay();
    if(s==presentChain && hostWindow){
        #ifdef MADDEN_MODERN_UI_RELEASE
        ButtonTrial::Install();PortraitCenter::Install();
#endif
        OwnerStateLogos::TryInstall();OwnerCityFields::TryInstall();OwnerMetroArea::TryInstall();OwnerStadiumTrace::TryInstall();if(presentDevice)OwnerStateLogos::Draw(presentDevice);
        if(presentDevice)RenderSnapshot(presentDevice,src,dst);const HRESULT hr=realChain(s,src,dst,hostWindow,dirty,flags);TextureLab::Tick(presentDevice);LogFrame(hr);return hr;
    }
    return realChain(s,src,dst,window,dirty,flags);
}
bool InstallPresentation(IDirect3DDevice9* d){
    IDirect3DSwapChain9* chain=nullptr;
    if(FAILED(d->lpVtbl->GetSwapChain(d,0,&chain)) || !chain)return false;
    const auto deviceEntry=d->lpVtbl->Present;
    const auto swapEntry=chain->lpVtbl->Present;
    if(presentEntry!=nullptr){
        if(presentEntry!=deviceEntry || chainEntry!=swapEntry){chain->lpVtbl->Release(chain);return false;}
        presentDevice=d;presentChain=chain;if(TextureLab::enabled){TextureLab::AttachDevice(d);
#ifdef MADDEN_MODERN_UI_RELEASE
TextureLab::UiFontTrial::Reset(d);TextureLab::UiFontTrial::Install();
#endif
}chain->lpVtbl->Release(chain);return true;
    }
    realPresent=deviceEntry;realChain=swapEntry;
    realReset=d->lpVtbl->Reset;realTarget=d->lpVtbl->SetRenderTarget;
    realViewport=d->lpVtbl->SetViewport;realStretch=d->lpVtbl->StretchRect;
    realScissor=d->lpVtbl->SetScissorRect;realState=d->lpVtbl->SetRenderState;TextureLab::enabled=TextureLab::EnabledAtStartup();TextureLab::originalSet=d->lpVtbl->SetTexture;TextureLab::realDP=d->lpVtbl->DrawPrimitive;TextureLab::realDIP=d->lpVtbl->DrawIndexedPrimitive;TextureLab::realDPUP=d->lpVtbl->DrawPrimitiveUP;TextureLab::realDIPUP=d->lpVtbl->DrawIndexedPrimitiveUP;
    HANDLE threads[128]={};size_t count=0;
    HANDLE scan=CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD,0);
    if(scan==INVALID_HANDLE_VALUE){chain->lpVtbl->Release(chain);return false;}
    THREADENTRY32 row={sizeof(row)};
    bool ok=Thread32First(scan,&row)!=FALSE;
    if(ok) do {
        if(row.th32OwnerProcessID!=GetCurrentProcessId() || row.th32ThreadID==GetCurrentThreadId())continue;
        if(count==_countof(threads)){ok=false;break;}
        HANDLE h=OpenThread(THREAD_SUSPEND_RESUME|THREAD_GET_CONTEXT|THREAD_SET_CONTEXT|THREAD_QUERY_INFORMATION,FALSE,row.th32ThreadID);
        if(!h){if(GetLastError()==ERROR_INVALID_PARAMETER)continue;ok=false;break;}
        threads[count++]=h;
    }while(Thread32Next(scan,&row));
    CloseHandle(scan);
    if(ok && DetourTransactionBegin()==NO_ERROR){
        ok=DetourUpdateThread(GetCurrentThread())==NO_ERROR;
        for(size_t i=0;i<count && ok;++i)ok=DetourUpdateThread(threads[i])==NO_ERROR;
        if(ok)ok=DetourAttach(&(PVOID&)realPresent,PresentToHost)==NO_ERROR &&
            DetourAttach(&(PVOID&)realChain,ChainToHost)==NO_ERROR &&
            DetourAttach(&(PVOID&)realSetCursor,NoHostWarp)==NO_ERROR &&
            DetourAttach(&(PVOID&)realPhysicalCursor,NoPhysicalHostWarp)==NO_ERROR &&
            DetourAttach(&(PVOID&)realClipCursor,FocusClipCursor)==NO_ERROR &&
            DetourAttach(&(PVOID&)realReset,TraceReset)==NO_ERROR &&
            DetourAttach(&(PVOID&)realViewport,TraceViewport)==NO_ERROR &&
            DetourAttach(&(PVOID&)realScissor,ScaleFrontendScissor)==NO_ERROR
#ifdef MADDEN_DISPLAY_DIAGNOSTICS
            && DetourAttach(&(PVOID&)realTarget,TraceTarget)==NO_ERROR
            && DetourAttach(&(PVOID&)realStretch,TraceStretch)==NO_ERROR
            && DetourAttach(&(PVOID&)realState,TraceRenderState)==NO_ERROR
#endif
            ;
        if(ok && TextureLab::enabled)ok=DetourAttach(&(PVOID&)TextureLab::originalSet,TextureLab::Hook)==NO_ERROR && DetourAttach(&(PVOID&)TextureLab::realDP,TextureLab::OnDP)==NO_ERROR && DetourAttach(&(PVOID&)TextureLab::realDIP,TextureLab::OnDIP)==NO_ERROR && DetourAttach(&(PVOID&)TextureLab::realDPUP,TextureLab::OnDPUP)==NO_ERROR && DetourAttach(&(PVOID&)TextureLab::realDIPUP,TextureLab::OnDIPUP)==NO_ERROR; if(ok)ok=DetourTransactionCommit()==NO_ERROR;else DetourTransactionAbort();
    }else ok=false;
    for(size_t i=0;i<count;++i)CloseHandle(threads[i]);
    if(ok){presentEntry=deviceEntry;chainEntry=swapEntry;presentDevice=d;presentChain=chain;if(TextureLab::enabled){TextureLab::AttachDevice(d);
#ifdef MADDEN_MODERN_UI_RELEASE
TextureLab::UiFontTrial::Reset(d);TextureLab::UiFontTrial::Install();
#endif
Log("Controller badges: runtime atlas support active.");}}
    chain->lpVtbl->Release(chain);
    return ok;
}
bool IsMouseMessage(UINT msg){
    return msg==WM_MOUSEMOVE || msg==WM_MOUSEWHEEL || msg==WM_MOUSEHWHEEL ||
        msg==WM_LBUTTONUP || msg==WM_LBUTTONDOWN || msg==WM_LBUTTONDBLCLK ||
        msg==WM_RBUTTONUP || msg==WM_RBUTTONDOWN || msg==WM_RBUTTONDBLCLK ||
        msg==WM_MBUTTONUP || msg==WM_MBUTTONDOWN || msg==WM_MBUTTONDBLCLK ||
        msg==WM_XBUTTONUP || msg==WM_XBUTTONDOWN || msg==WM_XBUTTONDBLCLK;
}
LRESULT CALLBACK HostProc(HWND h,UINT msg,WPARAM w,LPARAM l){
    if(msg==WM_ERASEBKGND)return 1;
    if(msg==WM_TIMER && w==cursorFocusTimer && h==hostWindow){
        if(!SameProcessWindow(GetForegroundWindow()))ReleaseMaddenClip();
        return 0;
    }
    if(msg==WM_MOUSEACTIVATE){
        if(ownerWindow && GetForegroundWindow()!=ownerWindow)SetForegroundWindow(ownerWindow);
        return MA_NOACTIVATE;
    }
    if(msg==togglePresentation && h==hostWindow){ToggleHost(h);return 0;}
    if(msg==WM_EXITSIZEMOVE && movableWindow)AlignNativeOwner(ownerWindow,h);
    if(msg==WM_CLOSE && movableWindow && SameProcessWindow(ownerWindow)){
        PostMessageW(ownerWindow,WM_CLOSE,0,0);return 0;
    }
    if(msg==WM_NCDESTROY && h==hostWindow){
        KillTimer(h,cursorFocusTimer);
        ReleaseMaddenClip();
        hostWindow=nullptr;movableWindow=altReturnHeld=false;
        if(ownerMessages){UnhookWindowsHookEx(ownerMessages);ownerMessages=nullptr;ownerHookThread=0;}
    }
    if(IsMouseMessage(msg) && SameProcessWindow(ownerWindow)){
        if(GetForegroundWindow()!=ownerWindow)return 0;
        RECT target={},source={};
        if(GetClientRect(h,&target)&&GetClientRect(ownerWindow,&source)&&target.right>0&&target.bottom>0){
            POINT p={GET_X_LPARAM(l),GET_Y_LPARAM(l)};
            const bool wheel=msg==WM_MOUSEWHEEL || msg==WM_MOUSEHWHEEL;
            if(wheel)ScreenToClient(h,&p);
            // Madden computes frontend hit targets from the actual dimensions it
            // re-reads after Reset, not from its original 800x600 HWND.
            p.x=MulDiv(p.x,menuInputWidth ? menuInputWidth : source.right,target.right);
            p.y=MulDiv(p.y,menuInputHeight ? menuInputHeight : source.bottom,target.bottom);
            // p now expresses game/render coordinates, not the host's DPI.
            // Match the recipient's awareness when posting so Windows does
            // not virtualize the coordinates again on a mixed-DPI display.
            const auto originalDpi=SetThreadDpiAwarenessContext(GetWindowDpiAwarenessContext(ownerWindow));
            if(wheel)ClientToScreen(ownerWindow,&p);
            PostMessageW(ownerWindow,msg,w,MAKELPARAM(p.x,p.y));
            if(originalDpi)SetThreadDpiAwarenessContext(originalDpi);
            return 0;
        }
    }
    return DefWindowProcW(h,msg,w,l);
}
void AlignNativeOwner(HWND source,HWND host){
    // Keep the game's real D3D/DirectInput HWND alive and focusable, but do
    // not let it remain as a second visible black window on another display.
    // Move only the owner, never a modal device dialog or the desktop focus.
    if(!SameProcessWindow(source)||GetWindow(host,GW_OWNER)!=source||
       !IsWindowVisible(source)||!IsWindowEnabled(source)||IsIconic(source))return;
    MaddenDisplay::PhysicalDpi dpi;
    RECT bounds={},current={};
    if(!GetWindowRect(host,&bounds)||!GetWindowRect(source,&current))return;
    if(current.left>=bounds.left&&current.top>=bounds.top&&
       current.right<=bounds.right&&current.bottom<=bounds.bottom)return;
    const LONG oldWidth=current.right-current.left,oldHeight=current.bottom-current.top;
    const LONG maxWidth=bounds.right-bounds.left,maxHeight=bounds.bottom-bounds.top;
    if(oldWidth<=0||oldHeight<=0||maxWidth<=0||maxHeight<=0)return;
    const LONG fittedWidth=oldWidth<maxWidth?oldWidth:maxWidth;
    const LONG fittedHeight=oldHeight<maxHeight?oldHeight:maxHeight;
    const UINT flags=SWP_NOACTIVATE|SWP_NOZORDER|SWP_NOOWNERZORDER|
        ((fittedWidth==oldWidth&&fittedHeight==oldHeight)?SWP_NOSIZE:0);
    if(!SetWindowPos(source,nullptr,bounds.left,bounds.top,fittedWidth,fittedHeight,flags)){
        Log("could not align native owner error=%lu",GetLastError());return;
    }
    // Windows can enlarge Madden's legacy DPI-unaware window during a
    // monitor transition. Refit once from its measured destination size,
    // after Windows has picked the new monitor/DPI for that HWND.
    RECT aligned={};
    if(GetWindowRect(source,&aligned) && (aligned.right>bounds.right||aligned.bottom>bounds.bottom)){
        const LONG measuredWidth=aligned.right-aligned.left,measuredHeight=aligned.bottom-aligned.top;
        if(!SetWindowPos(source,nullptr,bounds.left,bounds.top,measuredWidth<maxWidth?measuredWidth:maxWidth,
                         measuredHeight<maxHeight?measuredHeight:maxHeight,flags&~SWP_NOSIZE))
            Log("could not refit native owner after DPI change error=%lu",GetLastError());
    }
    Log("aligned native owner (%ld,%ld) -> (%ld,%ld) behind presentation host",
        current.left,current.top,bounds.left,bounds.top);
}
RECT FitFramedWindow(const RECT& work){
    const LONG roomW=work.right-work.left,roomH=work.bottom-work.top;
    const LONG maxW=roomW*3/4,maxH=roomH*3/4;
    const int renderW=actualScene.w?actualScene.w:width?width:800;
    const int renderH=actualScene.h?actualScene.h:height?height:600;
    LONG w=maxW,h=MulDiv(maxW,renderH,renderW);
    if(h>maxH){h=maxH;w=MulDiv(maxH,renderW,renderH);}
    const LONG x=work.left+(roomW-w)/2,y=work.top+(roomH-h)/2;
    return RECT{x,y,x+w,y+h};
}
void ToggleHost(HWND h){
    if(h!=hostWindow || !SameProcessWindow(ownerWindow) || !IsWindowEnabled(ownerWindow) ||
       GetForegroundWindow()!=ownerWindow || IsIconic(ownerWindow))return;
    MaddenDisplay::PhysicalDpi dpi;
    HMONITOR monitor=MonitorFromWindow(h,MONITOR_DEFAULTTONEAREST);
    MONITORINFOEXW info={};
    if(!MaddenDisplay::Info(monitor,info))return;
    const bool framed=!movableWindow;
    const RECT bounds=framed?FitFramedWindow(info.rcWork):info.rcMonitor;
    const LONG next=framed?framedStyle:WS_POPUP;
    SetLastError(0);
    const LONG previous=SetWindowLongW(h,GWL_STYLE,next|WS_VISIBLE);
    if(!previous&&GetLastError()){Log("could not toggle presentation frame, error=%lu",GetLastError());return;}
    if(!SetWindowPos(h,nullptr,bounds.left,bounds.top,bounds.right-bounds.left,bounds.bottom-bounds.top,
                     SWP_NOACTIVATE|SWP_NOZORDER|SWP_NOOWNERZORDER|SWP_FRAMECHANGED)){
        const DWORD error=GetLastError();
        SetWindowLongW(h,GWL_STYLE,previous);
        SetWindowPos(h,nullptr,0,0,0,0,SWP_NOACTIVATE|SWP_NOZORDER|SWP_NOMOVE|SWP_NOSIZE|SWP_FRAMECHANGED);
        Log("could not move toggled presentation frame, error=%lu",error);
        return;
    }
    movableWindow=framed;
    selectedMonitor=monitor;
    AlignNativeOwner(ownerWindow,h);
    Log("Alt+Enter presentation=%s monitor=%ls render stays %ux%u",framed?"windowed":"borderless",
        info.szDevice,actualScene.w?actualScene.w:width,actualScene.h?actualScene.h:height);
}
void CALLBACK PlaceLater(HWND source,UINT,UINT_PTR id,DWORD){
    KillTimer(source,id);
    if(!SameProcessWindow(source) || !presentDevice)return;
    ownerWindow=source;
    if(hostWindow && movableWindow){AlignNativeOwner(source,hostWindow);return;}
    MONITORINFO mi={sizeof(mi)};
    MaddenDisplay::PhysicalDpi dpi;
    MONITORINFOEXW selected={};
    const HMONITOR mon=MaddenDisplay::Info(selectedMonitor,selected) ? selectedMonitor :
        MaddenDisplay::PickMonitor(configuredMonitor,source,primaryMonitor);
    if(!GetMonitorInfoW(mon,&mi))return;
    if(!hostWindow){
        WNDCLASSW wc={};wc.lpszClassName=hostClass;wc.hInstance=GetModuleHandleW(nullptr);
        wc.lpfnWndProc=HostProc;wc.style=CS_DBLCLKS;wc.hCursor=LoadCursorW(nullptr,MAKEINTRESOURCEW(32512));
        if(!RegisterClassW(&wc) && GetLastError()!=ERROR_CLASS_ALREADY_EXISTS)return;
        hostWindow=CreateWindowExW(WS_EX_TOOLWINDOW|WS_EX_NOACTIVATE,hostClass,L"Madden NFL 2005",WS_POPUP,
            mi.rcMonitor.left,mi.rcMonitor.top,mi.rcMonitor.right-mi.rcMonitor.left,
            mi.rcMonitor.bottom-mi.rcMonitor.top,ownerWindow,nullptr,wc.hInstance,nullptr);
        if(hostWindow && !SetTimer(hostWindow,cursorFocusTimer,100,nullptr))
            Log("unable to monitor inactive cursor confinement, error=%lu",GetLastError());
    }
    if(hostWindow && SetWindowPos(hostWindow,HWND_TOP,mi.rcMonitor.left,mi.rcMonitor.top,
        mi.rcMonitor.right-mi.rcMonitor.left,mi.rcMonitor.bottom-mi.rcMonitor.top,SWP_NOACTIVATE|SWP_SHOWWINDOW)){
        RECT r={};GetClientRect(hostWindow,&r);
        MONITORINFOEXA info={};info.cbSize=sizeof(info);GetMonitorInfoA(mon,&info);
        Log("native host HWND=%p monitor=%s client=%ldx%ld owner=%p",hostWindow,info.szDevice,r.right,r.bottom,ownerWindow);
        AlignNativeOwner(ownerWindow,hostWindow);
        WatchOwner(ownerWindow);
    }else Log("native host window could not be presented");
}
struct Api {
    IDirect3D9 iface;
    IDirect3D9* real;
};
Api& A(IDirect3D9* obj){return *reinterpret_cast<Api*>(obj);}
const GUID iD3D9={0x81bdcbca,0x64d4,0x426d,{0xae,0x8d,0xad,0x01,0x47,0xf4,0x27,0x5c}};
const GUID iUnknown={0,0,0,{0xc0,0,0,0,0,0,0,0x46}};
HRESULT STDMETHODCALLTYPE Query(IDirect3D9* obj,REFIID id,void** out){
    if(!out) return E_POINTER;
    auto d=A(obj).real;
    if(IsEqualGUID(id,iD3D9)||IsEqualGUID(id,iUnknown)){
        *out=obj; d->lpVtbl->AddRef(d); return S_OK;
    }
    return d->lpVtbl->QueryInterface(d,id,out);
}
ULONG STDMETHODCALLTYPE Add(IDirect3D9* obj){
    auto d=A(obj).real;return d->lpVtbl->AddRef(d);
}
ULONG STDMETHODCALLTYPE ReleaseApi(IDirect3D9* obj){
    auto& a=A(obj); const ULONG refs=a.real->lpVtbl->Release(a.real);
    if(!refs) delete &a;
    return refs;
}
HRESULT STDMETHODCALLTYPE Register(IDirect3D9* obj,void* a){auto d=A(obj).real;return d->lpVtbl->RegisterSoftwareDevice(d,a);}
UINT STDMETHODCALLTYPE Count(IDirect3D9* obj){auto d=A(obj).real;return d->lpVtbl->GetAdapterCount(d);}
HRESULT STDMETHODCALLTYPE Id(IDirect3D9* obj,UINT a,DWORD f,D3DADAPTER_IDENTIFIER9* id){auto d=A(obj).real;return d->lpVtbl->GetAdapterIdentifier(d,a,f,id);}
UINT STDMETHODCALLTYPE ModeCount(IDirect3D9* obj,UINT a,D3DFORMAT f){auto d=A(obj).real;return d->lpVtbl->GetAdapterModeCount(d,a,f);}
HRESULT STDMETHODCALLTYPE EnumMode(IDirect3D9* obj,UINT a,D3DFORMAT f,UINT n,D3DDISPLAYMODE* m){auto d=A(obj).real;return d->lpVtbl->EnumAdapterModes(d,a,f,n,m);}
HRESULT STDMETHODCALLTYPE Display(IDirect3D9* obj,UINT a,D3DDISPLAYMODE* m){auto d=A(obj).real;return d->lpVtbl->GetAdapterDisplayMode(d,a,m);}
HRESULT STDMETHODCALLTYPE Type(IDirect3D9* obj,UINT a,D3DDEVTYPE t,D3DFORMAT f,D3DFORMAT b,BOOL w){auto d=A(obj).real;return d->lpVtbl->CheckDeviceType(d,a,t,f,b,w);}
HRESULT STDMETHODCALLTYPE Format(IDirect3D9* obj,UINT a,D3DDEVTYPE t,D3DFORMAT f,DWORD u,D3DRESOURCETYPE r,D3DFORMAT c){auto d=A(obj).real;return d->lpVtbl->CheckDeviceFormat(d,a,t,f,u,r,c);}
HRESULT STDMETHODCALLTYPE Msaa(IDirect3D9* obj,UINT a,D3DDEVTYPE t,D3DFORMAT f,BOOL w,D3DMULTISAMPLE_TYPE ms,DWORD* q){auto d=A(obj).real;return d->lpVtbl->CheckDeviceMultiSampleType(d,a,t,f,w,ms,q);}
HRESULT STDMETHODCALLTYPE Depth(IDirect3D9* obj,UINT a,D3DDEVTYPE t,D3DFORMAT f,D3DFORMAT r,D3DFORMAT b){auto d=A(obj).real;return d->lpVtbl->CheckDepthStencilMatch(d,a,t,f,r,b);}
HRESULT STDMETHODCALLTYPE Convert(IDirect3D9* obj,UINT a,D3DDEVTYPE t,D3DFORMAT s,D3DFORMAT b){auto d=A(obj).real;return d->lpVtbl->CheckDeviceFormatConversion(d,a,t,s,b);}
HRESULT STDMETHODCALLTYPE Caps(IDirect3D9* obj,UINT a,D3DDEVTYPE t,D3DCAPS9* c){auto d=A(obj).real;return d->lpVtbl->GetDeviceCaps(d,a,t,c);}
HMONITOR STDMETHODCALLTYPE AdapterMonitor(IDirect3D9* obj,UINT a){auto d=A(obj).real;return d->lpVtbl->GetAdapterMonitor(d,a);}
HRESULT STDMETHODCALLTYPE Create(IDirect3D9* obj,UINT adapter,D3DDEVTYPE type,HWND h,DWORD flags,D3DPRESENT_PARAMETERS* p,IDirect3DDevice9** out) {
    auto d=A(obj).real;
    if(!p) return d->lpVtbl->CreateDevice(d,adapter,type,h,flags,p,out);
    const LONG attempt=InterlockedIncrement(&attemptCounter);
    HWND wnd=MainWindow(p->hDeviceWindow,h);
    ResolveDisplay(wnd);
    RECT client={};
    if(wnd) GetClientRect(wnd,&client);
    Log("CreateDevice #%ld adapter=%u type=%u behavior=0x%08lx caller=%lu windowThread=%lu focus=%p foreground=%p client=%ldx%ld",
        attempt,adapter,type,flags,GetCurrentThreadId(),wnd?GetWindowThreadProcessId(wnd,nullptr):0,h,GetForegroundWindow(),client.right-client.left,client.bottom-client.top);
    Params("CreateDevice requested",*p);
    const Size originalRequest={p->BackBufferWidth,p->BackBufferHeight};
    D3DPRESENT_PARAMETERS local=*p;
    if(mode>=2) {
        Modify(local);
        if(!local.hDeviceWindow) local.hDeviceWindow=h;
        Params("CreateDevice overridden",local);
    }
    HRESULT hr=d->lpVtbl->CreateDevice(d,adapter,type,h,flags,mode>=2 ? &local : p,out);
    Log("CreateDevice result=0x%08lx",hr);
    if(mode>=2 && (hr==D3DERR_INVALIDCALL || hr==D3DERR_NOTAVAILABLE) && !(flags&D3DCREATE_ADAPTERGROUP_DEVICE)) {
        // Retry the same resolution with conservative windowed presentation options.
        // Never silently downshift the requested backbuffer.
        auto compatible=local;
        compatible.BackBufferFormat=D3DFMT_UNKNOWN;
        compatible.BackBufferCount=1;
        compatible.MultiSampleType=D3DMULTISAMPLE_NONE;
        compatible.MultiSampleQuality=0;
        compatible.SwapEffect=D3DSWAPEFFECT_DISCARD;
        compatible.PresentationInterval=D3DPRESENT_INTERVAL_DEFAULT;
        compatible.Flags&=~D3DPRESENTFLAG_DISCARD_DEPTHSTENCIL;
        Params("CreateDevice same-size compatibility retry",compatible);
        hr=d->lpVtbl->CreateDevice(d,adapter,type,h,flags,&compatible,out);
        Log("same-size retry result=0x%08lx",hr);
        if(SUCCEEDED(hr)) local=compatible;
    }
    if(mode>=2 && SUCCEEDED(hr)) *p=local;
    if(SUCCEEDED(hr) && out && *out) {
        Actual(*out);
        wnd=MainWindow(p->hDeviceWindow,h);
        if(mode==3 && wnd){
            if(InstallPresentation(*out)){
                // Warm launches can create a second device and begin presenting
                // without Reset. Never map clicks to the small hidden owner.
                requestedScene=originalRequest;
                actualScene={local.BackBufferWidth,local.BackBufferHeight};
                menuInputWidth=actualScene.w;menuInputHeight=actualScene.h;
                Log("presentation device ready: input=%ux%u",menuInputWidth,menuInputHeight);
                if(!SetTimer(wnd,placementTimer,350,PlaceLater))Log("could not schedule borderless placement");
            }else Log("could not hook presentation device");
        }
    }
    return hr;
}
IDirect3D9Vtbl apiTable={Query,Add,ReleaseApi,Register,Count,Id,ModeCount,EnumMode,Display,Type,Format,Msaa,Depth,Convert,Caps,AdapterMonitor,Create};
}
using DisplayFactory = IDirect3D9*(WINAPI*)(UINT);
static IDirect3D9* WrapDisplayFactory(DisplayFactory fn,UINT sdk) {
    if(!fn) return nullptr;
    IDirect3D9* obj=fn(sdk);
    Log("Direct3DCreate9 sdk=%u mode=%d optional override=%ux%u real=%p",sdk,mode,width,height,obj);
    if(!obj || !mode) return obj;
    auto a=new(std::nothrow) Api{{&apiTable},obj};
    return a ? &a->iface : obj;
}
#ifdef MADDEN_COMBINED_RUNTIME
#include "CombinedDisplayBootstrap.inl"
#else
extern "C" IDirect3D9* WINAPI M05Create9(UINT sdk) {
    TickGameplayDisplay();
    return WrapDisplayFactory(SystemFn<DisplayFactory>("Direct3DCreate9"),sdk);
}
extern "C" HRESULT WINAPI M05Create9Ex(UINT sdk,IDirect3D9Ex** out){
    TickGameplayDisplay();
    auto fn=SystemFn<HRESULT(WINAPI*)(UINT,IDirect3D9Ex**)>("Direct3DCreate9Ex");
    Log("Direct3DCreate9Ex passed through without modification");
    return fn ? fn(sdk,out) : E_NOTIMPL;
}
extern "C" int WINAPI M05Begin(D3DCOLOR c,LPCWSTR t){auto f=SystemFn<int(WINAPI*)(D3DCOLOR,LPCWSTR)>("D3DPERF_BeginEvent");return f?f(c,t):-1;}
extern "C" int WINAPI M05End(){auto f=SystemFn<int(WINAPI*)()>("D3DPERF_EndEvent");return f?f():-1;}
extern "C" void WINAPI M05Marker(D3DCOLOR c,LPCWSTR t){auto f=SystemFn<void(WINAPI*)(D3DCOLOR,LPCWSTR)>("D3DPERF_SetMarker");if(f)f(c,t);}
extern "C" void WINAPI M05Region(D3DCOLOR c,LPCWSTR t){auto f=SystemFn<void(WINAPI*)(D3DCOLOR,LPCWSTR)>("D3DPERF_SetRegion");if(f)f(c,t);}
extern "C" BOOL WINAPI M05Repeat(){auto f=SystemFn<BOOL(WINAPI*)()>("D3DPERF_QueryRepeatFrame");return f?f():FALSE;}
extern "C" DWORD WINAPI M05Status(){auto f=SystemFn<DWORD(WINAPI*)()>("D3DPERF_GetStatus");return f?f():0;}
extern "C" void WINAPI M05Options(DWORD o){auto f=SystemFn<void(WINAPI*)(DWORD)>("D3DPERF_SetOptions");if(f)f(o);}
#endif // MADDEN_COMBINED_RUNTIME
