#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <d3d9.h>
#include <cstdio>
int main(){
 HMODULE module=LoadLibraryW(L".\\d3d9.dll"); if(!module)return 1;
 auto create=reinterpret_cast<IDirect3D9*(WINAPI*)(UINT)>(GetProcAddress(module,"Direct3DCreate9"));
 IDirect3D9* direct=create?create(31):nullptr; if(!direct)return 2;
 WNDCLASSW wc={};wc.lpfnWndProc=DefWindowProcW;wc.hInstance=GetModuleHandleW(nullptr);wc.lpszClassName=L"M05DisplayRetryFixture";
 if(!RegisterClassW(&wc))return 3;
 HWND win=CreateWindowW(wc.lpszClassName,L"Madden 1440p regression fixture",WS_OVERLAPPEDWINDOW,10,10,800,600,nullptr,nullptr,wc.hInstance,nullptr);
 if(!win)return 4;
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
     hr=chain->GetPresentParameters(&observed);chain->Release();device->Release();
     printf("Fixture %d actual %ux%u windowed=%d\n",attempt+1,observed.BackBufferWidth,observed.BackBufferHeight,observed.Windowed);
     if(FAILED(hr)||!observed.Windowed||observed.BackBufferWidth!=2560||observed.BackBufferHeight!=1440){failed=7;break;}
 }
 direct->Release();DestroyWindow(win);return failed;
}
