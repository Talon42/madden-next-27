#define WIN32_LEAN_AND_MEAN
#define CINTERFACE
#include <windows.h>
#include <d3d9.h>
#include <cstdio>
#include <cstdarg>
#include <new>

namespace {
static_assert(sizeof(void*) == 4, "Madden 05 is a 32-bit game.");
HMODULE realD3D;
INIT_ONCE initialized = INIT_ONCE_STATIC_INIT;
wchar_t logPath[MAX_PATH];
int mode;   // 0: pass through, 1: trace, 2: windowed, 3: borderless
UINT width, height; LONG attemptCounter; bool primaryMonitor;

BOOL CALLBACK Init(PINIT_ONCE, PVOID, PVOID*) {
    wchar_t system[MAX_PATH], game[MAX_PATH], ini[MAX_PATH];
    const UINT n = GetSystemDirectoryW(system, MAX_PATH);
    if (n && n + 10 < MAX_PATH) {
        wcscat_s(system, L"\\d3d9.dll");
        realD3D = LoadLibraryW(system);
    }
    const DWORD len = GetModuleFileNameW(nullptr, game, MAX_PATH);
    auto slash = len && len < MAX_PATH ? wcsrchr(game,L'\\') : nullptr;
    if (!slash || _wcsicmp(slash+1,L"mainapp.exe")) return TRUE;
    slash[1]=0;
    if (wcslen(game) + 24 >= MAX_PATH) return TRUE;
    swprintf_s(ini,L"%sMaddenDisplay.ini",game);
    swprintf_s(logPath,L"%sMaddenDisplay.log",game);
    const UINT raw = GetPrivateProfileIntW(L"Display",L"Mode",0,ini);
    mode = raw<=3 ? static_cast<int>(raw) : 0;
    primaryMonitor = GetPrivateProfileIntW(L"Display",L"PrimaryMonitor",1,ini) != 0;
    width = GetPrivateProfileIntW(L"Display",L"Width",0,ini);
    height = GetPrivateProfileIntW(L"Display",L"Height",0,ini);
    if (width<640 || height<480 || width>4096 || height>2160) width=height=0;
    return TRUE;
}
void Log(const char* fmt, ...) {
    if(!mode || !logPath[0]) return;
    FILE* file=nullptr;
    if(_wfopen_s(&file,logPath,L"a") || !file) return;
    fprintf(file,"[%llu] ",GetTickCount64());
    va_list a; va_start(a,fmt); vfprintf(file,fmt,a); va_end(a);
    fputc('\n',file);
    fclose(file);
}
template<class Fn> Fn SystemFn(const char* n) {
    InitOnceExecuteOnce(&initialized,Init,nullptr,nullptr);
    return realD3D ? reinterpret_cast<Fn>(GetProcAddress(realD3D,n)) : nullptr;
}
bool SameProcessWindow(HWND h) {
    DWORD pid=0;
    return h && GetWindowThreadProcessId(h,&pid) && pid==GetCurrentProcessId();
}
HWND MainWindow(HWND a, HWND b) {
    HWND h=SameProcessWindow(a) ? a : b;
    if(h) h=GetAncestor(h,GA_ROOT);
    return SameProcessWindow(h) ? h : nullptr;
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
bool Border(HWND h) {
    if(!SameProcessWindow(h) || IsIconic(h)) return false;
    MONITORINFO info={sizeof(info)};
    const HMONITOR targetMonitor=primaryMonitor
        ? MonitorFromPoint(POINT{0,0},MONITOR_DEFAULTTOPRIMARY)
        : MonitorFromWindow(h,MONITOR_DEFAULTTONEAREST);
    if(!GetMonitorInfoW(targetMonitor,&info)) return false;
    RECT r=info.rcMonitor, before={};
    const LONG_PTR style=GetWindowLongPtrW(h,GWL_STYLE), ex=GetWindowLongPtrW(h,GWL_EXSTYLE);
    if(!GetWindowRect(h,&before)) return false;
    if(EqualRect(&before,&r) && (style&WS_OVERLAPPEDWINDOW)==0){
        Log("borderless placement already matches %ldx%ld; no redundant resize",r.right-r.left,r.bottom-r.top);
        return true;
    }
    SetWindowLongPtrW(h,GWL_STYLE,(style&~static_cast<LONG_PTR>(WS_OVERLAPPEDWINDOW))|WS_POPUP);
    SetWindowLongPtrW(h,GWL_EXSTYLE,ex&~static_cast<LONG_PTR>(WS_EX_CLIENTEDGE|WS_EX_WINDOWEDGE|WS_EX_DLGMODALFRAME));
    if(!SetWindowPos(h,nullptr,r.left,r.top,r.right-r.left,r.bottom-r.top,SWP_FRAMECHANGED|SWP_NOZORDER|SWP_NOACTIVATE)) {
        SetWindowLongPtrW(h,GWL_STYLE,style);
        SetWindowLongPtrW(h,GWL_EXSTYLE,ex);
        SetWindowPos(h,nullptr,before.left,before.top,before.right-before.left,before.bottom-before.top,SWP_FRAMECHANGED|SWP_NOZORDER|SWP_NOACTIVATE);
        return false;
    }
    RECT actual={}; GetWindowRect(h,&actual);
    char monitor[64]={};
    MONITORINFOEXA target={};target.cbSize=sizeof(target);
    if(GetMonitorInfoA(MonitorFromWindow(h,MONITOR_DEFAULTTONEAREST),&target)) strcpy_s(monitor,target.szDevice);
    Log("borderless HWND=%p monitor=%s actual=%ldx%ld expected=%ldx%ld",h,monitor,
        actual.right-actual.left,actual.bottom-actual.top,r.right-r.left,r.bottom-r.top);
    RECT client={};
    POINT origin={};
    if(GetClientRect(h,&client) && ClientToScreen(h,&origin))
        Log("borderless client=%ldx%ld origin=(%ld,%ld)",client.right,client.bottom,origin.x,origin.y);
    return EqualRect(&actual,&r)!=FALSE;
}
constexpr UINT_PTR placementTimer=0x4D3035;
void CALLBACK PlaceLater(HWND window,UINT,UINT_PTR id,DWORD) {
    KillTimer(window,id);
    if(!Border(window)) Log("borderless placement was not verified");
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
    RECT client={};
    if(wnd) GetClientRect(wnd,&client);
    Log("CreateDevice #%ld adapter=%u type=%u behavior=0x%08lx caller=%lu windowThread=%lu focus=%p foreground=%p client=%ldx%ld",
        attempt,adapter,type,flags,GetCurrentThreadId(),wnd?GetWindowThreadProcessId(wnd,nullptr):0,h,GetForegroundWindow(),client.right-client.left,client.bottom-client.top);
    Params("CreateDevice requested",*p);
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
        if(mode==3 && wnd && !SetTimer(wnd,placementTimer,350,PlaceLater)){
            Log("could not schedule borderless placement");
        }
    }
    return hr;
}
IDirect3D9Vtbl apiTable={Query,Add,ReleaseApi,Register,Count,Id,ModeCount,EnumMode,Display,Type,Format,Msaa,Depth,Convert,Caps,AdapterMonitor,Create};
}
extern "C" IDirect3D9* WINAPI M05Create9(UINT sdk) {
    auto fn=SystemFn<IDirect3D9*(WINAPI*)(UINT)>("Direct3DCreate9");
    if(!fn) return nullptr;
    IDirect3D9* obj=fn(sdk);
    Log("Direct3DCreate9 sdk=%u mode=%d optional override=%ux%u real=%p",sdk,mode,width,height,obj);
    if(!obj || !mode) return obj;
    auto a=new(std::nothrow) Api{{&apiTable},obj};
    return a ? &a->iface : obj;
}
extern "C" HRESULT WINAPI M05Create9Ex(UINT sdk,IDirect3D9Ex** out){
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
