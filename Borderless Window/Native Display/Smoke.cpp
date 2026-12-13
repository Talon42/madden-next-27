#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <d3d9.h>
#include <cstdio>
int main(int argc, char** argv){
 HMODULE m=LoadLibraryW(L".\\d3d9.dll");
 if(!m){printf("Load failed: %lu\n",GetLastError());return 1;}
 auto c=reinterpret_cast<IDirect3D9*(WINAPI*)(UINT)>(GetProcAddress(m,"Direct3DCreate9"));
 if(!c)return 2;
 const UINT sdk=argc>1 ? static_cast<UINT>(atoi(argv[1])) : D3D_SDK_VERSION; IDirect3D9* api=c(sdk);
 if(!api)return 3;
 printf("Adapters: %u\n",api->GetAdapterCount());fflush(stdout);
 WNDCLASSW wc={};wc.lpfnWndProc=DefWindowProcW;wc.hInstance=GetModuleHandleW(nullptr);wc.lpszClassName=L"M05DisplayFixture";
 RegisterClassW(&wc);
 HWND h=CreateWindowW(wc.lpszClassName,L"Madden display test fixture",WS_OVERLAPPEDWINDOW,10,10,800,600,nullptr,nullptr,wc.hInstance,nullptr);
 D3DPRESENT_PARAMETERS p={};p.BackBufferWidth=800;p.BackBufferHeight=600;p.BackBufferFormat=D3DFMT_X8R8G8B8;p.BackBufferCount=1;p.SwapEffect=D3DSWAPEFFECT_DISCARD;p.hDeviceWindow=h;p.Windowed=FALSE;
 IDirect3DDevice9* device=nullptr;
 HRESULT hr=api->CreateDevice(0,D3DDEVTYPE_HAL,h,D3DCREATE_SOFTWARE_VERTEXPROCESSING,&p,&device);
 printf("Create result: 0x%08lx; returned windowed=%d\n",hr,p.Windowed);fflush(stdout);
 if(SUCCEEDED(hr)){
  IDirect3DSwapChain9* chain=nullptr;
  if(SUCCEEDED(device->GetSwapChain(0,&chain))){D3DPRESENT_PARAMETERS a={}; chain->GetPresentParameters(&a); printf("Observed: %ux%u windowed=%d\n",a.BackBufferWidth,a.BackBufferHeight,a.Windowed); if(!a.Windowed) hr=E_FAIL; chain->Release();}else hr=E_FAIL;
  device->Release();
 }
 api->Release(); if(h)DestroyWindow(h);
 return FAILED(hr);
}
