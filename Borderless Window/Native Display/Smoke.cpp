#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <windowsx.h>
#include <d3d9.h>
#include <cstdio>
#include <cstring>
#include "DisplayChoice.h"
static POINT lastClick={-1,-1};
static unsigned gameReturns=0;
static LRESULT CALLBACK FixtureProc(HWND w,UINT m,WPARAM wp,LPARAM lp){
 if(m==WM_LBUTTONUP){lastClick={GET_X_LPARAM(lp),GET_Y_LPARAM(lp)};return 0;}
 if((m==WM_SYSKEYDOWN || m==WM_KEYDOWN) && wp==VK_RETURN){++gameReturns;return 0;}
 return DefWindowProcW(w,m,wp,lp);
}
static bool Contained(const RECT& inside,const RECT& outside){
 return inside.left>=outside.left && inside.top>=outside.top &&
        inside.right<=outside.right && inside.bottom<=outside.bottom;
}
static void PumpFor(DWORD ms){
 const ULONGLONG until=GetTickCount64()+ms;
 while(GetTickCount64()<until){
   MSG msg;while(PeekMessageW(&msg,nullptr,0,0,PM_REMOVE)){TranslateMessage(&msg);DispatchMessageW(&msg);}
   Sleep(10);
 }
}
static BOOL CALLBACK FindOther(HMONITOR m,HDC,LPRECT,LPARAM l){
 MONITORINFO i={sizeof(i)};
 if(GetMonitorInfoW(m,&i) && !(i.dwFlags&MONITORINFOF_PRIMARY)){*reinterpret_cast<RECT*>(l)=i.rcMonitor;return FALSE;}
 return TRUE;
}
struct OtherDisplay { HMONITOR current; HMONITOR destination; };
static BOOL CALLBACK FindDifferent(HMONITOR m,HDC,LPRECT,LPARAM l){
 auto& info=*reinterpret_cast<OtherDisplay*>(l);
 if(m==info.current)return TRUE;
 info.destination=m;return FALSE;
}
static void PostToggle(HWND win,bool repeat){
 constexpr LPARAM alt=1L<<29,prior=1L<<30,released=1u<<31;
 PostMessageW(win,WM_SYSKEYDOWN,VK_RETURN,alt|1);
 if(repeat)PostMessageW(win,WM_SYSKEYDOWN,VK_RETURN,alt|prior|1);
 PostMessageW(win,WM_SYSKEYUP,VK_RETURN,alt|prior|released|1);
 PumpFor(150);
}
static int VerifyToggle(HWND win,HWND host,HMONITOR expected,IDirect3DDevice9* device,
                        MaddenDisplay::Size configured){
 HWND previous=GetForegroundWindow();
 SetForegroundWindow(win);
 if(GetForegroundWindow()!=win){
    // A noninteractive build runner may not own the foreground lock. Attach
    // only in this opt-in fixture, and detach immediately after activation.
    const DWORD foregroundThread=GetWindowThreadProcessId(previous,nullptr);
    const DWORD fixtureThread=GetCurrentThreadId();
    if(foregroundThread && foregroundThread!=fixtureThread && AttachThreadInput(fixtureThread,foregroundThread,TRUE)){
        SetForegroundWindow(win);SetFocus(win);
        AttachThreadInput(fixtureThread,foregroundThread,FALSE);
    }
 }
 if(GetForegroundWindow()!=win){
    puts("Fixture needs foreground to test Alt+Enter");return 21;
 }
 int failure=0;
 MaddenDisplay::PhysicalDpi dpi;
 MONITORINFOEXW start={},destination={};
 RECT frame={},client={},owner={};
 OtherDisplay other={expected,nullptr};
 EnumDisplayMonitors(nullptr,nullptr,FindDifferent,reinterpret_cast<LPARAM>(&other));
 if(!MaddenDisplay::Info(expected,start)||!MaddenDisplay::Info(other.destination,destination))failure=22;
 if(!failure){
    PostToggle(win,true);
    const LONG style=GetWindowLongW(host,GWL_STYLE);
    if(!(style&WS_CAPTION)||!(style&WS_THICKFRAME)||!GetWindowRect(host,&frame)||
        !Contained(frame,start.rcWork)||!GetWindowRect(win,&owner)||!Contained(owner,frame)||
        GetWindow(host,GW_OWNER)!=win||GetForegroundWindow()!=win||gameReturns)failure=23;
 }
 if(!failure){
    const auto& work=destination.rcWork;
    const LONG width=frame.right-frame.left,height=frame.bottom-frame.top;
    const LONG fitWidth=(work.right-work.left)*3/4,fitHeight=(work.bottom-work.top)*3/4;
    if(!SetWindowPos(host,nullptr,work.left+20,work.top+20,width<fitWidth?width:fitWidth,
                     height<fitHeight?height:fitHeight,SWP_NOZORDER|SWP_NOACTIVATE))failure=24;
    SendMessageW(host,WM_EXITSIZEMOVE,0,0);
    if(MonitorFromWindow(host,MONITOR_DEFAULTTONEAREST)!=other.destination||
       !GetWindowRect(host,&frame)||!GetWindowRect(win,&owner)||!Contained(owner,frame)||
       !GetClientRect(host,&client))failure=24;
    printf("Fixture move monitor=%p expected=%p frame=(%ld,%ld)-(%ld,%ld) owner=(%ld,%ld)-(%ld,%ld) client=%ldx%ld\n",
        MonitorFromWindow(host,MONITOR_DEFAULTTONEAREST),other.destination,frame.left,frame.top,frame.right,frame.bottom,
        owner.left,owner.top,owner.right,owner.bottom,client.right,client.bottom);
 }
 if(!failure){
    lastClick={-1,-1};
    const LONG x=client.right/3,y=client.bottom/4;
    PostMessageW(host,WM_LBUTTONUP,0,MAKELPARAM(x,y));PumpFor(40);
    const HRESULT presented=device->Present(nullptr,nullptr,nullptr,nullptr);
    printf("Fixture framed click=(%ld,%ld) expected=(%ld,%ld) Present=0x%08lx focus=%p owner=%p\n",
        lastClick.x,lastClick.y,MulDiv(x,configured.width,client.right),MulDiv(y,configured.height,client.bottom),
        presented,GetForegroundWindow(),win);
    if(lastClick.x!=MulDiv(x,configured.width,client.right)||
       lastClick.y!=MulDiv(y,configured.height,client.bottom)||
       FAILED(presented))failure=25;
 }
 if(!failure){
    PostToggle(win,false);
    if((GetWindowLongW(host,GWL_STYLE)&WS_CAPTION)||
       !GetWindowRect(host,&frame)||!EqualRect(&frame,&destination.rcMonitor)||
       !GetWindowRect(win,&owner)||!Contained(owner,frame)||GetForegroundWindow()!=win||
       gameReturns||GetWindow(host,GW_OWNER)!=win)failure=26;
 }
 if(!failure){
    IDirect3DSurface9* back=nullptr;D3DSURFACE_DESC bd={};
    if(FAILED(device->GetBackBuffer(0,0,D3DBACKBUFFER_TYPE_MONO,&back))||!back)failure=27;
    if(back){if(FAILED(back->GetDesc(&bd)))failure=27;back->Release();}
    if(bd.Width!=configured.width||bd.Height!=configured.height||
       FAILED(device->Present(nullptr,nullptr,nullptr,nullptr)))failure=27;
    printf("Fixture Alt+Enter: moved to %ls; borderless %ldx%ld, render unchanged %ux%u, game Return events %u\n",
        destination.szDevice,frame.right-frame.left,frame.bottom-frame.top,bd.Width,bd.Height,gameReturns);
 }
 if(previous && previous!=win)SetForegroundWindow(previous);
 return failure;
}
int main(int argc,char** argv){
 RECT secondary={};
 EnumDisplayMonitors(nullptr,nullptr,FindOther,reinterpret_cast<LPARAM>(&secondary));
 if(secondary.right<=secondary.left)return 8;
 HMODULE module=LoadLibraryW(L".\\d3d9.dll"); if(!module)return 1;
 auto create=reinterpret_cast<IDirect3D9*(WINAPI*)(UINT)>(GetProcAddress(module,"Direct3DCreate9"));
 IDirect3D9* direct=create?create(31):nullptr; if(!direct)return 2;
 WNDCLASSW wc={};wc.lpfnWndProc=FixtureProc;wc.hInstance=GetModuleHandleW(nullptr);wc.lpszClassName=L"M05DisplayRetryFixture";
 if(!RegisterClassW(&wc))return 3;
 HWND win=CreateWindowW(wc.lpszClassName,L"Madden 1440p regression fixture",WS_OVERLAPPEDWINDOW,secondary.left+10,secondary.top+10,800,600,nullptr,nullptr,wc.hInstance,nullptr);
 if(!win)return 4;
 ShowWindow(win,SW_SHOWNOACTIVATE);
 const wchar_t* ini=L".\\MaddenDisplay.ini";
 wchar_t monitor[CCHDEVICENAME]={},mode[24]={};
 GetPrivateProfileStringW(L"Display",L"Monitor",L"",monitor,_countof(monitor),ini);
 GetPrivateProfileStringW(L"Display",L"ResolutionMode",L"Fixed",mode,_countof(mode),ini);
 const bool primary=GetPrivateProfileIntW(L"Display",L"PrimaryMonitor",1,ini)!=0;
 const bool automatic=_wcsicmp(mode,L"Desktop")==0;
 HMONITOR expected=nullptr;
 MaddenDisplay::Size configured={GetPrivateProfileIntW(L"Display",L"Width",0,ini),GetPrivateProfileIntW(L"Display",L"Height",0,ini)};
 {
    MaddenDisplay::PhysicalDpi physical;
    expected=MaddenDisplay::PickMonitor(monitor,win,primary);
    if(automatic){
        const auto native=MaddenDisplay::Capped(MaddenDisplay::MonitorPixels(expected));
        configured=MaddenDisplay::Valid(native)?native:(MaddenDisplay::Valid(configured)?configured:MaddenDisplay::Size{1920,1080});
    }
 }
 if(!MaddenDisplay::Valid(configured))return 18;
 IDirect3DDevice9* finalDevice=nullptr;
 int failed=0;
 for(int attempt=0;attempt<2;++attempt){
     D3DPRESENT_PARAMETERS p={};
     p.BackBufferWidth=800;p.BackBufferHeight=600;p.BackBufferFormat=D3DFMT_X8R8G8B8;
     p.BackBufferCount=1;p.SwapEffect=attempt?D3DSWAPEFFECT_COPY:D3DSWAPEFFECT_DISCARD;
     p.MultiSampleType=attempt?D3DMULTISAMPLE_16_SAMPLES:D3DMULTISAMPLE_NONE;
     p.hDeviceWindow=win;p.Windowed=FALSE;
     IDirect3DDevice9* device=nullptr;
     HRESULT hr=direct->CreateDevice(0,D3DDEVTYPE_HAL,win,D3DCREATE_SOFTWARE_VERTEXPROCESSING,&p,&device);
     printf("Fixture %d HRESULT=0x%08lx\n",attempt+1,hr);
     if(FAILED(hr)||!device){failed=5;break;}
     IDirect3DSwapChain9* chain=nullptr;D3DPRESENT_PARAMETERS observed={};
     if(FAILED(device->GetSwapChain(0,&chain))||!chain){device->Release();failed=6;break;}
     hr=chain->GetPresentParameters(&observed);chain->Release(); if(attempt==1)finalDevice=device;else device->Release();
     printf("Fixture %d actual %ux%u windowed=%d\n",attempt+1,observed.BackBufferWidth,observed.BackBufferHeight,observed.Windowed);
     if(FAILED(hr)||!observed.Windowed||observed.BackBufferWidth!=configured.width||observed.BackBufferHeight!=configured.height){failed=7;break;}
 }
 if(!failed){
   PumpFor(1050);
   MONITORINFO i={sizeof(i)}; RECT r={},client={}; POINT pt={};
   HWND host=FindWindowW(L"Madden05NativePresentation",nullptr);
   {
   MaddenDisplay::PhysicalDpi physical;
   if(!host || GetWindow(host,GW_OWNER)!=win || !GetMonitorInfoW(expected,&i) || !GetWindowRect(host,&r) ||
        !GetClientRect(host,&client) || !ClientToScreen(host,&pt))failed=9;
   }
   RECT owner={};{MaddenDisplay::PhysicalDpi physical;GetWindowRect(win,&owner);}
   if(!failed&&!Contained(owner,r))failed=10;
   if(!failed)printf("Fixture primary host=(%ld,%ld)-(%ld,%ld), owner=(%ld,%ld)-(%ld,%ld)\n",
       r.left,r.top,r.right,r.bottom,owner.left,owner.top,owner.right,owner.bottom);
   if(!failed && finalDevice && FAILED(finalDevice->Present(nullptr,nullptr,nullptr,nullptr)))failed=11;
   if(!failed && finalDevice){
       // A warm launch may recreate its device without a Reset before input.
       lastClick={-1,-1};
       const LONG x=client.right/2,y=client.bottom/2;
       PostMessageW(host,WM_LBUTTONUP,0,MAKELPARAM(x,y));PumpFor(30);
       const LONG ex=MulDiv(x,configured.width,client.right),ey=MulDiv(y,configured.height,client.bottom);
       printf("Fixture pre-reset click=(%ld,%ld), expected=(%ld,%ld)\n",lastClick.x,lastClick.y,ex,ey);
       if(lastClick.x!=ex || lastClick.y!=ey)failed=29;
   }
   if(!failed && finalDevice){
       const UINT cw[]={800,934,640,1024},ch[]={600,584,480,768};
       const UINT fw=GetPrivateProfileIntW(L"Display",L"FrontendWidth",0,L".\\MaddenDisplay.ini");
       const UINT fh=GetPrivateProfileIntW(L"Display",L"FrontendHeight",0,L".\\MaddenDisplay.ini");
       const UINT ew[]={automatic?configured.width:(fw&&fh?fw:800),configured.width,automatic?configured.width:(fw&&fh?fw:640),configured.width},eh[]={automatic?configured.height:(fw&&fh?fh:600),configured.height,automatic?configured.height:(fw&&fh?fh:480),configured.height};
       for(int test=0;test<4 && !failed;++test){
           if(test==0 && !Contained(secondary,r)){
               MaddenDisplay::PhysicalDpi physical;
               SetWindowPos(win,nullptr,secondary.left+10,secondary.top+10,0,0,SWP_NOSIZE|SWP_NOACTIVATE|SWP_NOZORDER);
           }
           D3DPRESENT_PARAMETERS requested={};
           requested.BackBufferWidth=cw[test];requested.BackBufferHeight=ch[test];
           requested.BackBufferFormat=D3DFMT_X8R8G8B8;requested.BackBufferCount=1;
           requested.SwapEffect=D3DSWAPEFFECT_DISCARD;requested.hDeviceWindow=win;requested.Windowed=TRUE;
           const HRESULT reset=finalDevice->Reset(&requested);
           printf("Fixture reset %ux%u HRESULT=0x%08lx\n",cw[test],ch[test],reset);
           if(FAILED(reset)){failed=12;break;}
           PumpFor(250);{MaddenDisplay::PhysicalDpi physical;GetWindowRect(win,&owner);}
           if(!Contained(owner,r)){failed=19;break;}
           IDirect3DSurface9* back=nullptr;D3DSURFACE_DESC bd={};
           if(FAILED(finalDevice->GetBackBuffer(0,0,D3DBACKBUFFER_TYPE_MONO,&back))||!back)failed=13;
           if(back){if(FAILED(back->GetDesc(&bd)))failed=13;back->Release();}
           printf("Fixture post-reset actual %ux%u expected %ux%u\n",bd.Width,bd.Height,ew[test],eh[test]);
           if(bd.Width!=ew[test]||bd.Height!=eh[test])failed=14;
           D3DVIEWPORT9 view={0,0,cw[test],ch[test],0.0f,1.0f},actual={};
           if(FAILED(finalDevice->SetViewport(&view))||FAILED(finalDevice->GetViewport(&actual))||
               actual.Width!=ew[test]||actual.Height!=eh[test])failed=15;
           if(!failed && test<3 && ew[test]>800){
               RECT legacy={50,113,300,313},reported={};
               RECT expectedScissor={MulDiv(50,ew[test],800),MulDiv(113,eh[test],600),
                   MulDiv(300,ew[test],800),MulDiv(313,eh[test],600)};
               if(FAILED(finalDevice->SetScissorRect(&legacy))||FAILED(finalDevice->GetScissorRect(&reported))||
                    !EqualRect(&reported,&expectedScissor))failed=17;
               printf("Fixture scissor=(%ld,%ld)-(%ld,%ld) expected=(%ld,%ld)-(%ld,%ld)\n",
                    reported.left,reported.top,reported.right,reported.bottom,
                    expectedScissor.left,expectedScissor.top,expectedScissor.right,expectedScissor.bottom);
           }
           if(!failed && ew[test]>=828 && eh[test]>=623){
               const RECT relocation={0,0,827,623}, nearby={0,0,826,622};
               RECT found={};
               if(FAILED(finalDevice->SetScissorRect(&nearby)) ||
                  FAILED(finalDevice->GetScissorRect(&found)) || !EqualRect(&found,&nearby))failed=30;
               const RECT expected=test==0 ? RECT{0,0,static_cast<LONG>(ew[test]),static_cast<LONG>(eh[test])} : relocation;
               if(!failed && (FAILED(finalDevice->SetScissorRect(&relocation)) ||
                  FAILED(finalDevice->GetScissorRect(&found)) || !EqualRect(&found,&expected)))failed=31;
               printf("Fixture relocation clip %ldx%ld, expected %ldx%ld (stock mode %ux%u)\n",
                   found.right,found.bottom,expected.right,expected.bottom,cw[test],ch[test]);
           }
           if(!failed&&FAILED(finalDevice->Present(nullptr,nullptr,nullptr,nullptr)))failed=16;
           if(!failed){
               const LONG x=client.right/2,y=client.bottom/2;
               lastClick={-1,-1};PostMessageW(host,WM_LBUTTONUP,0,MAKELPARAM(x,y));PumpFor(30);
               if(lastClick.x!=MulDiv(x,ew[test],client.right)||lastClick.y!=MulDiv(y,eh[test],client.bottom))failed=20;
               printf("Fixture host click maps to owner (%ld,%ld)\n",lastClick.x,lastClick.y);
           }
       }
   }
 }
 if(!failed && finalDevice && argc==2 && !strcmp(argv[1],"--toggle")){
     HWND host=FindWindowW(L"Madden05NativePresentation",nullptr);
     failed=VerifyToggle(win,host,expected,finalDevice,configured);
     if(failed)printf("Fixture Alt+Enter failed step %d\n",failed);
 }
 if(finalDevice)finalDevice->Release();
 direct->Release();DestroyWindow(win);return failed;
}
