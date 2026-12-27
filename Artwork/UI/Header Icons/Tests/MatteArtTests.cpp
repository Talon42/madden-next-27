#define WIN32_LEAN_AND_MEAN
#define CINTERFACE
#include <windows.h>
#include <d3d9.h>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <vector>
#include <cstdint>
void Log(const char*,...){}
namespace TextureLab {
struct BadgeId{UINT w=0,h=0;unsigned long long hash=0;};
IDirect3DDevice9* device=nullptr;DWORD renderThread=0;bool enabled=true;
struct FakeTex {IDirect3DTexture9 api;unsigned refs=1;std::vector<DWORD> pixels;BadgeId id{};};
IDirect3DTexture9Vtbl tv{};IDirect3DDevice9Vtbl dv{};IDirect3DDevice9 dev{&dv},other{&dv};
IDirect3DBaseTexture9* bound=nullptr;unsigned creates=0,sets=0,releases=0;bool lost=false,createFail=false,setFail=false;
FakeTex stock{{&tv},1,{}, {32,32,0x4871ad1de411ba50ULL}}, foreign{{&tv},1,{}, {32,32,0xdeadbeefULL}};
FakeTex* F(void* p){return reinterpret_cast<FakeTex*>(p);}
ULONG STDMETHODCALLTYPE Rel(IDirect3DTexture9* p){releases++;auto* t=F(p);assert(t->refs);unsigned n=--t->refs;if(!n&&t!=&stock&&t!=&foreign)delete t;return n;}
ULONG STDMETHODCALLTYPE Add(IDirect3DTexture9* p){return ++F(p)->refs;}
HRESULT STDMETHODCALLTYPE Lock(IDirect3DTexture9* p,UINT,D3DLOCKED_RECT* l,const RECT*,DWORD){auto* t=F(p);l->Pitch=128*4;l->pBits=t->pixels.data();return D3D_OK;}
HRESULT STDMETHODCALLTYPE Unlock(IDirect3DTexture9*,UINT){return D3D_OK;}
HRESULT STDMETHODCALLTYPE Create(IDirect3DDevice9*,UINT w,UINT h,UINT levels,DWORD usage,D3DFORMAT fmt,D3DPOOL pool,IDirect3DTexture9** out,HANDLE*){creates++;assert(w==128&&h==128&&levels==1&&usage==0&&fmt==D3DFMT_A8R8G8B8&&pool==D3DPOOL_MANAGED);if(createFail){*out=nullptr;return E_FAIL;}auto* t=new FakeTex{{&tv},1,std::vector<DWORD>(128*128),{128,128,0}};*out=&t->api;return D3D_OK;}
HRESULT STDMETHODCALLTYPE Get(IDirect3DDevice9*,DWORD stage,IDirect3DBaseTexture9** p){assert(stage==0);*p=bound;if(bound)Add(reinterpret_cast<IDirect3DTexture9*>(bound));return D3D_OK;}
HRESULT STDMETHODCALLTYPE Set(IDirect3DDevice9*,DWORD stage,IDirect3DBaseTexture9* p){assert(stage==0);sets++;if(setFail)return E_FAIL;bound=p;return D3D_OK;}
HRESULT STDMETHODCALLTYPE Coop(IDirect3DDevice9*){return lost?D3DERR_DEVICELOST:D3D_OK;}
void Release(IDirect3DTexture9*& p){if(p){Rel(p);p=nullptr;}}
BadgeId DescribeBadge(IDirect3DBaseTexture9* p,bool){return F(p)->id;}
decltype(IDirect3DDevice9Vtbl::SetTexture) originalSet=Set;
#include "HeaderCircleArt.h"
void Initialize(){tv.AddRef=Add;tv.Release=Rel;tv.LockRect=Lock;tv.UnlockRect=Unlock;dv.CreateTexture=Create;dv.GetTexture=Get;dv.TestCooperativeLevel=Coop;device=&dev;renderThread=GetCurrentThreadId();bound=reinterpret_cast<IDirect3DBaseTexture9*>(&stock.api);}
}
int main(){using namespace TextureLab;using namespace HeaderCircleArt;Initialize();
 assert(Orientation({32,32,normal8})==0&&Orientation({32,32,normalTrunc})==0&&Orientation({32,32,normalRound})==0&&Orientation({32,32,flipped8})==1&&Orientation({32,32,flippedTrunc})==1&&Orientation({32,32,flippedRound})==1);assert(Orientation({64,64,normal8})<0&&Orientation({32,32,1})<0);
 std::vector<DWORD> normal(128*128),flip(128*128);assert(Decode(0,normal.data(),128)&&Decode(1,flip.data(),128)&&!Decode(2,flip.data(),128)&&!Decode(0,normal.data(),127));for(unsigned y=0;y<128;y++)for(unsigned x=0;x<128;x++)assert(normal[y*128+x]==flip[(127-y)*128+x]);unsigned nonzero=0;for(auto a:normal)nonzero+=(a>>24)!=0;assert(nonzero>3000&&nonzero<5000);
 auto* stockBound=reinterpret_cast<IDirect3DBaseTexture9*>(&stock.api);unsigned prev=creates;{NativeScope s(false);DrawScope d(&dev,D3DPT_TRIANGLESTRIP,2,32,0x6c60d7);assert(!d.bound&&bound==stockBound);}assert(creates==prev&&sets==0);
 for(unsigned i=0;i<8;i++){NativeScope s(true);{DrawScope d(&dev,D3DPT_TRIANGLESTRIP,2,32,0x6c60d7);assert(d.bound&&bound!=stockBound);assert(F(bound)->pixels==normal);d.DrawResult(D3D_OK);}assert(bound==stockBound);}assert(creates==1&&sets==16&&stock.refs==1);
 stock.id.hash=flippedRound;{NativeScope s(true);DrawScope d(&dev,D3DPT_TRIANGLESTRIP,2,32,0x6c60d7);assert(d.bound&&F(bound)->pixels==flip);d.DrawResult(D3D_OK);}assert(bound==stockBound&&creates==2);
 stock.id.hash=normal8;{NativeScope s(true);DrawScope d(&dev,D3DPT_TRIANGLESTRIP,3,32,0x6c60d7);assert(!d.bound);}assert(bound==stockBound&&creates==2);
 {NativeScope s(true);DrawScope d(&dev,D3DPT_TRIANGLESTRIP,2,32,0x6c60d6);assert(!d.bound);}{NativeScope s(true);DrawScope d(&dev,D3DPT_TRIANGLELIST,2,32,0x6c60d7);assert(!d.bound);}{NativeScope s(true);DrawScope d(&dev,D3DPT_TRIANGLESTRIP,2,24,0x6c60d7);assert(!d.bound);}
 bound=reinterpret_cast<IDirect3DBaseTexture9*>(&foreign.api);{NativeScope s(true);DrawScope d(&dev,D3DPT_TRIANGLESTRIP,2,32,0x6c60d7);assert(!d.bound);}assert(creates==2&&foreign.refs==1);bound=stockBound;
 {NativeScope s(true);NativeScope unrelated(false);DrawScope d(&dev,D3DPT_TRIANGLESTRIP,2,32,0x6c60d7);assert(!d.bound);}assert(!active&&bound==stockBound);
 Reset(&dev);assert(!hd[0][0]&&!hd[0][1]&&!hd[1][0]&&!hd[1][1]&&!attempted[0][0]);lost=true;{NativeScope s(true);DrawScope d(&dev,D3DPT_TRIANGLESTRIP,2,32,0x6c60d7);assert(!d.bound);}assert(creates==2);lost=false;createFail=true;for(int i=0;i<3;i++){NativeScope s(true);DrawScope d(&dev,D3DPT_TRIANGLESTRIP,2,32,0x6c60d7);assert(!d.bound);}assert(creates==3&&bound==stockBound);createFail=false;Reset(&dev);
 {NativeScope s(true);DrawScope d(&dev,D3DPT_TRIANGLESTRIP,2,32,0x6c60d7);assert(d.bound);d.DrawResult(D3D_OK);}assert(creates==4&&bound==stockBound);
 setFail=true;{NativeScope s(true);DrawScope d(&dev,D3DPT_TRIANGLESTRIP,2,32,0x6c60d7);assert(!d.bound);}setFail=false;assert(bound==stockBound);
 device=&other;{NativeScope s(true);DrawScope d(&other,D3DPT_TRIANGLESTRIP,2,32,0x6c60d7);assert(d.bound&&creates==5);}assert(bound==stockBound);Reset(nullptr);assert(!owner&&!hd[0][0]&&!hd[0][1]&&!hd[1][0]&&!hd[1][1]&&stock.refs==1);
 device=&dev;stock.id.hash=normal8;std::vector<DWORD> info(128*128);assert(Decode(0,info.data(),128,true)&&info!=normal);
 {NativeScope scope(true,true);DrawScope d(&dev,D3DPT_TRIANGLESTRIP,2,32,0x6c60d7);assert(d.bound&&F(bound)->pixels==info);d.DrawResult(D3D_OK);}assert(bound==stockBound);
 {NativeScope scope(true,false);DrawScope d(&dev,D3DPT_TRIANGLESTRIP,2,32,0x6c60d7);assert(d.bound&&F(bound)->pixels==normal);}assert(bound==stockBound&&hd[0][0]!=hd[1][0]);Reset(&dev);assert(!hd[0][0]&&!hd[1][0]);
 puts("PASS six exact native fingerprints and normal/flipped 16384 ARGB pixels; scope-only texture bind/restore, one upload per orientation/device, wrong texture/primitive/label scope fallback, device loss and failed create/set fallback, reset/device switch recover and release.");
}