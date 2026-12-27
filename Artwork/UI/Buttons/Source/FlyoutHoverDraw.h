#pragma once
#include "FlyoutHoverGeometry.h"
namespace FlyoutHoverDraw {
using VerifyFn=bool(*)(const void*,uintptr_t);
struct Frame{const void* quad=nullptr;uintptr_t caller=0;VerifyFn verify=nullptr;};
thread_local Frame active{};
struct NativeScope{Frame prior;NativeScope(const void* quad,uintptr_t caller,VerifyFn verify):prior(active){active={quad,caller,verify};}~NativeScope(){active=prior;}};
bool Apply(IDirect3DDevice9* d,D3DPRIMITIVETYPE p,UINT count,const void* raw,UINT stride,uintptr_t caller,uint8_t (&copy)[128]){
    if(!active.quad||!active.verify||!d||d!=device||(renderThread&&renderThread!=GetCurrentThreadId())||caller!=0x6c60d7||p!=D3DPT_TRIANGLESTRIP||count!=2||stride!=32)return false;
    __try{
      if(!FlyoutHoverGeometry::MaybeRed(raw,stride))return false;
      unsigned off=0;if(!DiffuseOffset(d,off)||!FlyoutHoverGeometry::Apply(raw,stride,off,copy)||!active.verify(active.quad,active.caller))return false;
      static bool reported=false;if(!reported){reported=true;Log("FlyoutHover: exact selected red native row fill centered.");}return true;
    }__except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
}
