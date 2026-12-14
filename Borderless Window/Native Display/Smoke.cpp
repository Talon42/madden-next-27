#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <d3d9.h>
#include <cstdio>
#include "DisplayChoice.h"
static BOOL CALLBACK FindOther(HMONITOR m,HDC,LPRECT,LPARAM l){
 MONITORINFO i={sizeof(i)};
 if(GetMonitorInfoW(m,&i) && !(i.dwFlags&MONITORINFOF_PRIMARY)){*reinterpret_cast<RECT*>(l)=i.rcMonitor;return FALSE;}
 return TRUE;
}
int main(){
 RECT secondary={};
 EnumDisplayMonitors(nullptr,nullptr,FindOther,reinterpret_cast<LPARAM>(&secondary));
 if(secondary.right<=secondary.left)return 8;
 HMODULE module=LoadLibraryW(L".\\d3d9.dll"); if(!module)return 1;
 auto create=reinterpret_cast<IDirect3D9*(WINAPI*)(UINT)>(GetProcAddress(module,"Direct3DCreate9"));
 IDirect3D9* direct=create?create(31):nullptr; if(!direct)return 2;
 WNDCLASSW wc={};wc.lpfnWndProc=DefWindowProcW;wc.hInstance=GetModuleHandleW(nullptr);wc.lpszClassName=L"M05DisplayRetryFixture";
 if(!RegisterClassW(&wc))return 3;
 HWND win=CreateWindowW(wc.lpszClassName,L"Madden 1440p regression fixture",WS_OVERLAPPEDWINDOW,secondary.left+10,secondary.top+10,800,600,nullptr,nullptr,wc.hInstance,nullptr);
 if(!win)return 4;
 RECT original={};GetWindowRect(win,&original);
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
const ULONGLONG until=GetTickCount64()+1050;
   while(GetTickCount64()<until){
     MSG msg;while(PeekMessageW(&msg,nullptr,0,0,PM_REMOVE)){TranslateMessage(&msg);DispatchMessageW(&msg);}
     Sleep(10);
   }
   MONITORINFO i={sizeof(i)}; RECT r={},client={}; POINT pt={};
   HWND host=FindWindowW(L"Madden05NativePresentation",nullptr);
   {
   MaddenDisplay::PhysicalDpi physical;
   if(!host || GetWindow(host,GW_OWNER)!=win || !GetMonitorInfoW(expected,&i) || !GetWindowRect(host,&r) ||
        !GetClientRect(host,&client) || !ClientToScreen(host,&pt))failed=9;
   }
   RECT unchanged={};GetWindowRect(win,&unchanged);
   if(!EqualRect(&original,&unchanged))failed=10;
   if(!failed && finalDevice && FAILED(finalDevice->Present(nullptr,nullptr,nullptr,nullptr)))failed=11;
   if(!failed && finalDevice){
       const UINT cw[]={800,1024},ch[]={600,768};
       const UINT fw=GetPrivateProfileIntW(L"Display",L"FrontendWidth",0,L".\\MaddenDisplay.ini");
       const UINT fh=GetPrivateProfileIntW(L"Display",L"FrontendHeight",0,L".\\MaddenDisplay.ini");
       const UINT ew[]={automatic?configured.width:(fw&&fh?fw:800),configured.width},eh[]={automatic?configured.height:(fw&&fh?fh:600),configured.height};
       for(int test=0;test<2 && !failed;++test){
           D3DPRESENT_PARAMETERS requested={};
           requested.BackBufferWidth=cw[test];requested.BackBufferHeight=ch[test];
           requested.BackBufferFormat=D3DFMT_X8R8G8B8;requested.BackBufferCount=1;
           requested.SwapEffect=D3DSWAPEFFECT_DISCARD;requested.hDeviceWindow=win;requested.Windowed=TRUE;
           const HRESULT reset=finalDevice->Reset(&requested);
           printf("Fixture reset %ux%u HRESULT=0x%08lx\n",cw[test],ch[test],reset);
           if(FAILED(reset)){failed=12;break;}
           IDirect3DSurface9* back=nullptr;D3DSURFACE_DESC bd={};
           if(FAILED(finalDevice->GetBackBuffer(0,0,D3DBACKBUFFER_TYPE_MONO,&back))||!back)failed=13;
           if(back){if(FAILED(back->GetDesc(&bd)))failed=13;back->Release();}
           printf("Fixture post-reset actual %ux%u expected %ux%u\n",bd.Width,bd.Height,ew[test],eh[test]);
           if(bd.Width!=ew[test]||bd.Height!=eh[test])failed=14;
           D3DVIEWPORT9 view={0,0,cw[test],ch[test],0.0f,1.0f},actual={};
           if(FAILED(finalDevice->SetViewport(&view))||FAILED(finalDevice->GetViewport(&actual))||
               actual.Width!=ew[test]||actual.Height!=eh[test])failed=15;
           if(!failed && test==0){
               RECT legacy={50,113,300,313},reported={};
               RECT expectedScissor={MulDiv(50,ew[test],800),MulDiv(113,eh[test],600),
                   MulDiv(300,ew[test],800),MulDiv(313,eh[test],600)};
               if(FAILED(finalDevice->SetScissorRect(&legacy))||FAILED(finalDevice->GetScissorRect(&reported))||
                    !EqualRect(&reported,&expectedScissor))failed=17;
               printf("Fixture scissor=(%ld,%ld)-(%ld,%ld) expected=(%ld,%ld)-(%ld,%ld)\n",
                    reported.left,reported.top,reported.right,reported.bottom,
                    expectedScissor.left,expectedScissor.top,expectedScissor.right,expectedScissor.bottom);
           }
           if(!failed&&FAILED(finalDevice->Present(nullptr,nullptr,nullptr,nullptr)))failed=16;
       }
   }
 }
 if(finalDevice)finalDevice->Release();
 direct->Release();DestroyWindow(win);return failed;
}
