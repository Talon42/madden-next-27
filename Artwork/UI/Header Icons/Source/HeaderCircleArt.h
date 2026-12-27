#pragma once
#include "HeaderMatteData.generated.h"
#include "PlayerInfoData.generated.h"
namespace HeaderCircleArt {
// Only exact accepted native help/exit draw may open scope. No global texture replacement.
thread_local bool active=false,infoActive=false;
thread_local unsigned nativeDraws=0;
IDirect3DTexture9* hd[2][2]{};IDirect3DDevice9* owner=nullptr;
bool attempted[2][2]{},reported=false,missReported=false,fingerprintMissReported=false;
constexpr unsigned long long normal8=0x4871ad1de411ba50ULL,normalTrunc=0xd418920e306bbe88ULL,normalRound=0xfb38485053fb164aULL;
constexpr unsigned long long flipped8=0xa18573f670ecc848ULL,flippedTrunc=0x21d64ba4ebfbbc58ULL,flippedRound=0x948b7923d87dd5d2ULL;
int Orientation(BadgeId id){if(id.w!=32||id.h!=32)return -1;if(id.hash==normal8||id.hash==normalTrunc||id.hash==normalRound)return 0;if(id.hash==flipped8||id.hash==flippedTrunc||id.hash==flippedRound)return 1;return -1;}
bool Decode(unsigned orientation,DWORD* out,UINT pitch,bool info=false){
    if(info){using namespace PlayerInfoData; if(!out||orientation>1||pitch<Width)return false;unsigned pos=0;for(const auto& r:Runs){if(!r.count||r.count>Width*Height-pos)return false;for(unsigned j=0;j<r.count;++j,++pos){const unsigned x=pos%Width,y=pos/Width;out[(orientation?Height-1-y:y)*pitch+x]=r.value;}}return pos==Width*Height;}
    using namespace HeaderMatteData;if(!out||orientation>1||pitch<Width)return false;unsigned pos=0;
    for(const auto& r:Runs){if(!r.count||r.count>Width*Height-pos)return false;for(unsigned j=0;j<r.count;++j,++pos){const unsigned x=pos%Width,y=pos/Width;out[(orientation?Height-1-y:y)*pitch+x]=r.value;}}
    return pos==Width*Height;
}
void Reset(IDirect3DDevice9* d){if(owner&&(!d||owner==d)){for(unsigned v=0;v<2;++v)for(unsigned i=0;i<2;++i){Release(hd[v][i]);attempted[v][i]=false;}owner=nullptr;}}
IDirect3DTexture9* Get(IDirect3DDevice9* d,unsigned orientation,bool info=false){
    const unsigned variant=info?1u:0u;
    if(!d||orientation>1)return nullptr;if(owner&&owner!=d)Reset(nullptr);owner=d;
    if(hd[variant][orientation])return hd[variant][orientation];if(attempted[variant][orientation])return nullptr;
    // No attempt during loss, allow next working device state. One allocation per orientation per device/reset.
    if(FAILED(d->lpVtbl->TestCooperativeLevel(d)))return nullptr;attempted[variant][orientation]=true;
    IDirect3DTexture9* t=nullptr;using namespace HeaderMatteData;
    if(FAILED(d->lpVtbl->CreateTexture(d,Width,Height,1,0,D3DFMT_A8R8G8B8,D3DPOOL_MANAGED,&t,nullptr))||!t)return nullptr;
    D3DLOCKED_RECT lock{};if(FAILED(t->lpVtbl->LockRect(t,0,&lock,nullptr,0))){Release(t);return nullptr;}
    const bool ok=lock.pBits&&lock.Pitch>=INT(Width*4)&&!(lock.Pitch&3)&&Decode(orientation,static_cast<DWORD*>(lock.pBits),unsigned(lock.Pitch)/4,info);const HRESULT unlocked=t->lpVtbl->UnlockRect(t,0);
    if(!ok||FAILED(unlocked)){Release(t);return nullptr;}hd[variant][orientation]=t;return t;
}
struct NativeScope{bool prior=false,priorInfo=false;unsigned before=0;bool selected=false;
 explicit NativeScope(bool accepted,bool info=false):prior(active),priorInfo(infoActive),before(nativeDraws),selected(accepted||info){active=accepted||info;infoActive=info;}
 ~NativeScope(){if(selected&&!prior&&nativeDraws==before&&!missReported){missReported=true;Log("HeaderCircleArt: exact native label scope did not produce an accepted synchronous texture draw; stock retained.");}active=prior;infoActive=priorInfo;}
};
struct DrawScope{IDirect3DDevice9* d=nullptr;IDirect3DBaseTexture9* prior=nullptr;bool bound=false;
 DrawScope(IDirect3DDevice9* forDevice,D3DPRIMITIVETYPE p,unsigned count,unsigned stride,uintptr_t caller):d(forDevice){
   if(!active||!enabled||!d||d!=device||(renderThread&&renderThread!=GetCurrentThreadId()))return;
   if(caller!=0x6c60d7||p!=D3DPT_TRIANGLESTRIP||count!=2||stride!=32)return;
   if(FAILED(d->lpVtbl->GetTexture(d,0,&prior))||!prior)return;
   // Actual native resource/label was verified before scope; match exact source texture additionally.
   const auto id=DescribeBadge(prior,false);const int orientation=Orientation(id);if(orientation<0){if(id.w==32&&id.h==32&&id.hash&&!fingerprintMissReported){fingerprintMissReported=true;Log("HeaderCircleArt: exact label, unknown 32x32 source hash %016llx; stock retained.",id.hash);}return;}
   auto* t=Get(d,unsigned(orientation),infoActive);if(!t)return;
   bound=SUCCEEDED(originalSet(d,0,reinterpret_cast<IDirect3DBaseTexture9*>(t)));
 }
 void DrawResult(HRESULT result){if(bound&&SUCCEEDED(result)){++nativeDraws;if(infoActive){static bool infoReported=false;if(!infoReported){infoReported=true;Log("PlayerInfoCircle: exact FR132 source fingerprint, scoped 4x native i draw verified.");}}else if(!reported){reported=true;Log("HeaderCircleArt: exact FR132 source fingerprint, scoped native ?/X matte draw verified.");}}}
 ~DrawScope(){if(bound)originalSet(d,0,prior);if(prior)prior->lpVtbl->Release(prior);}
 DrawScope(const DrawScope&)=delete;DrawScope& operator=(const DrawScope&)=delete;
};
}