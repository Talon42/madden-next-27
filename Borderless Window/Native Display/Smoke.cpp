#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <d3d9.h>
#include <cstdio>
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
     if(FAILED(hr)||!observed.Windowed||observed.BackBufferWidth!=2560||observed.BackBufferHeight!=1440){failed=7;break;}
 }
 if(!failed){
   const bool primary=GetPrivateProfileIntW(L"Display",L"PrimaryMonitor",1,L".\\MaddenDisplay.ini")!=0;
   const HMONITOR expected=primary?MonitorFromPoint(POINT{0,0},MONITOR_DEFAULTTOPRIMARY):MonitorFromRect(&secondary,MONITOR_DEFAULTTONEAREST);
   const ULONGLONG until=GetTickCount64()+1050;
   while(GetTickCount64()<until){
     MSG msg;while(PeekMessageW(&msg,nullptr,0,0,PM_REMOVE)){TranslateMessage(&msg);DispatchMessageW(&msg);}
     Sleep(10);
   }
   MONITORINFO i={sizeof(i)}; RECT r={},client={}; POINT pt={};
   HWND host=FindWindowW(L"Madden05NativePresentation",nullptr);
   if(!host || GetWindow(host,GW_OWNER)!=win || !GetMonitorInfoW(expected,&i) || !GetWindowRect(host,&r) ||
        !GetClientRect(host,&client) || !ClientToScreen(host,&pt))failed=9;
   RECT unchanged={};GetWindowRect(win,&unchanged);
   if(!EqualRect(&original,&unchanged))failed=10;
   if(!failed && finalDevice && FAILED(finalDevice->Present(nullptr,nullptr,nullptr,nullptr)))failed=11;
   printf("Fixture primary=%d location=(%ld,%ld) client=%ldx%ld origin=(%ld,%ld) expected=(%ld,%ld)\n",primary,r.left,r.top,client.right,client.bottom,pt.x,pt.y,i.rcMonitor.left,i.rcMonitor.top);
   if(!EqualRect(&r,&i.rcMonitor) || client.right!=r.right-r.left || client.bottom!=r.bottom-r.top)failed=9;
 }
 if(finalDevice)finalDevice->Release();
 direct->Release();DestroyWindow(win);return failed;
}
