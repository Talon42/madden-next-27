#pragma once
#include "LogoSamplingData.generated.h"
#include "LogoMipMath.h"
#include "LogoFilterPolicy.h"
namespace ClubLogoFilter {
constexpr GUID Key={0x2ff43096,0xb47f,0x4c55,{0x98,0xd3,0x5c,0x7e,0xa8,0x2f,0x68,0x22}};
struct Cached { int id=-1,representation=-1; unsigned w=0,h=0,fmt=0,levels=0; unsigned long long sample=0; };
thread_local Cached current{};
thread_local IDirect3DBaseTexture9* bound=nullptr;
thread_local IDirect3DDevice9* boundDevice=nullptr;

bool CandidateSize(unsigned w,unsigned h) {return (w==512&&h==512)||(w==1024&&h==1024)||(w==256&&h==128);}
DWORD Normal(DWORD p){return (p>>24)?p:0;}
unsigned long long Sample(const D3DLOCKED_RECT& l,unsigned w,unsigned h,D3DFORMAT fmt) {
    unsigned v=0x13579bdf;unsigned long long hash=0xcbf29ce484222325ULL;
    for(unsigned i=0;i<512;++i){
        v=v*1664525u+1013904223u;const unsigned x=(v>>8)%w;
        v=v*1664525u+1013904223u;const unsigned y=(v>>8)%h;
        const DWORD p=Normal(ReadTexel(static_cast<const BYTE*>(l.pBits)+size_t(y)*l.Pitch,x,fmt));
        for(unsigned k=0;k<4;++k)hash=(hash^((p>>(8*k))&255u))*0x100000001b3ULL;
    }return hash;
}
bool FullHash(const D3DLOCKED_RECT& l,unsigned w,unsigned h,D3DFORMAT fmt,unsigned char(&out)[32]) {
    auto pixels=std::unique_ptr<DWORD[]>(new(std::nothrow) DWORD[size_t(w)*h]);if(!pixels)return false;
    for(unsigned y=0;y<h;++y)for(unsigned x=0;x<w;++x)pixels[y*w+x]=Normal(ReadTexel(static_cast<const BYTE*>(l.pBits)+size_t(y)*l.Pitch,x,fmt));
    HCRYPTPROV prov=0;HCRYPTHASH hash=0;
    bool ok=CryptAcquireContextW(&prov,nullptr,nullptr,PROV_RSA_AES,CRYPT_VERIFYCONTEXT)&&CryptCreateHash(prov,CALG_SHA_256,0,0,&hash);
    if(ok)ok=CryptHashData(hash,reinterpret_cast<const BYTE*>(pixels.get()),w*h*4,0)!=FALSE;
    DWORD n=32;if(ok)ok=CryptGetHashParam(hash,HP_HASHVAL,out,&n,0)&&n==32;
    if(hash)CryptDestroyHash(hash);if(prov)CryptReleaseContext(prov,0);return ok;
}
void Bind(IDirect3DDevice9* d,IDirect3DBaseTexture9* base) {
    bound=nullptr;boundDevice=nullptr;current={};if(!base||base->lpVtbl->GetType(base)!=D3DRTYPE_TEXTURE)return;
    auto* t=reinterpret_cast<IDirect3DTexture9*>(base);Cached c{};DWORD n=sizeof c;
    if(FAILED(t->lpVtbl->GetPrivateData(t,Key,&c,&n))||n!=sizeof c){
        D3DSURFACE_DESC desc{};
        if(SUCCEEDED(t->lpVtbl->GetLevelDesc(t,0,&desc))&&CandidateSize(desc.Width,desc.Height)){
            c.w=desc.Width;c.h=desc.Height;c.fmt=unsigned(desc.Format);c.levels=t->lpVtbl->GetLevelCount(t);
            const UINT ps=PixelSize(desc.Format);
            if(ps){D3DLOCKED_RECT lock{};
                if(SUCCEEDED(t->lpVtbl->LockRect(t,0,&lock,nullptr,D3DLOCK_READONLY|D3DLOCK_NO_DIRTY_UPDATE))){
                    if(lock.pBits&&lock.Pitch>=INT(c.w*ps)){
                        c.sample=Sample(lock,c.w,c.h,desc.Format);
                        if(LogoSamplingData::SampleKnown(c.w,c.h,c.sample)){unsigned char sha[32]{};if(FullHash(lock,c.w,c.h,desc.Format,sha)){c.representation=LogoSamplingData::FindRepresentation(c.w,c.h,c.sample,sha);if(c.representation>=0)c.id=LogoSamplingData::Entries[c.representation].id;}}
                    }t->lpVtbl->UnlockRect(t,0);
                }
            }
        }
        t->lpVtbl->SetPrivateData(t,Key,&c,sizeof c,0);
    }
    if(c.id<0||c.representation<0)return;
    bound=base;boundDevice=d;current=c;
}

struct CacheEntry {
    int representation=-1;bool premul=false;
    IDirect3DTexture9* texture=nullptr;
    std::size_t bytes=0;unsigned long long stamp=0;
};
constexpr unsigned CacheCount=64;
constexpr std::size_t CacheBudget=16u*1024u*1024u;
CacheEntry cache[CacheCount]{};
std::size_t cacheBytes=0;
unsigned long long clockUse=0;
IDirect3DDevice9* cacheDevice=nullptr;
bool disabled=false;
unsigned reportCount=0;
bool reported[_countof(LogoSamplingData::Labels)]{};
void Drop(CacheEntry& e){
    if(e.texture){Release(e.texture);cacheBytes-=e.bytes;}e={};
}
void Reset(IDirect3DDevice9*){
    for(auto& e:cache)Drop(e);cacheDevice=nullptr;clockUse=0;bound=nullptr;boundDevice=nullptr;current={};disabled=false;
}
CacheEntry* Oldest(){
    CacheEntry* oldest=nullptr;for(auto& e:cache)if(e.texture&&(!oldest||e.stamp<oldest->stamp))oldest=&e;
    return oldest;
}
bool UploadLevel(IDirect3DTexture9* t,unsigned level,const std::uint32_t* data,unsigned w,unsigned h,bool premul){
    D3DSURFACE_DESC info{};
    if(FAILED(t->lpVtbl->GetLevelDesc(t,level,&info))||info.Width!=w||info.Height!=h||info.Format!=D3DFMT_A8R8G8B8)return false;
    std::unique_ptr<std::uint32_t[]> bleed;
    if(!premul){bleed.reset(new(std::nothrow) std::uint32_t[size_t(w)*h]);if(!bleed)return false;LogoMipMath::BleedTransparent(data,bleed.get(),w,h);data=bleed.get();}
    D3DLOCKED_RECT lock{};if(FAILED(t->lpVtbl->LockRect(t,level,&lock,nullptr,0)))return false;
    const bool ok=lock.pBits&&lock.Pitch>=INT(w*4);
    if(ok)for(unsigned y=0;y<h;++y)memcpy(static_cast<BYTE*>(lock.pBits)+size_t(y)*lock.Pitch,data+size_t(y)*w,w*4);
    return SUCCEEDED(t->lpVtbl->UnlockRect(t,level))&&ok;
}
IDirect3DTexture9* MakeMips(IDirect3DDevice9* d,IDirect3DBaseTexture9* base,const Cached& id,bool premul){
    if(!base||id.id<0||id.representation<0||!CandidateSize(id.w,id.h))return nullptr;
    auto* nativeTexture=reinterpret_cast<IDirect3DTexture9*>(base);
    D3DSURFACE_DESC info{};if(FAILED(nativeTexture->lpVtbl->GetLevelDesc(nativeTexture,0,&info))||info.Width!=id.w||info.Height!=id.h||unsigned(info.Format)!=id.fmt)return nullptr;
    const unsigned ps=PixelSize(info.Format);if(!ps)return nullptr;
    unsigned w=id.w,h=id.h;
    auto pixels=std::unique_ptr<std::uint32_t[]>(new(std::nothrow) std::uint32_t[size_t(w)*h]);if(!pixels)return nullptr;
    D3DLOCKED_RECT lock{};if(FAILED(nativeTexture->lpVtbl->LockRect(nativeTexture,0,&lock,nullptr,D3DLOCK_READONLY|D3DLOCK_NO_DIRTY_UPDATE)))return nullptr;
    bool ok=lock.pBits&&lock.Pitch>=INT(w*ps);
    if(ok)for(unsigned y=0;y<h;++y)for(unsigned x=0;x<w;++x)pixels[size_t(y)*w+x]=ReadTexel(static_cast<const BYTE*>(lock.pBits)+size_t(y)*lock.Pitch,x,info.Format);
    if(FAILED(nativeTexture->lpVtbl->UnlockRect(nativeTexture,0))||!ok)return nullptr;
    IDirect3DTexture9* generated=nullptr;const unsigned levels=LogoMipMath::LevelCount(w,h);
    if(FAILED(d->lpVtbl->CreateTexture(d,w,h,levels,0,D3DFMT_A8R8G8B8,D3DPOOL_MANAGED,&generated,nullptr))||!generated)return nullptr;
    ok=generated->lpVtbl->GetLevelCount(generated)==levels;
    for(unsigned l=0;l<levels&&ok;++l){
        ok=UploadLevel(generated,l,pixels.get(),w,h,premul);
        if(l+1==levels||!ok)break;
        const unsigned nextW=w>1?w/2:1,nextH=h>1?h/2:1;
        auto next=std::unique_ptr<std::uint32_t[]>(new(std::nothrow) std::uint32_t[size_t(nextW)*nextH]);
        if(!next){ok=false;break;}LogoMipMath::Downsample(pixels.get(),w,h,next.get(),premul);pixels=std::move(next);w=nextW;h=nextH;
    }
    if(!ok){Release(generated);return nullptr;}return generated;
}
IDirect3DTexture9* Mips(IDirect3DDevice9* d,IDirect3DBaseTexture9* base,const Cached& id,bool premul){
    // AttachDevice/TraceReset release old textures; defensive device check too.
    if(cacheDevice!=d){for(auto& e:cache)Drop(e);cacheDevice=d;}
    for(auto& e:cache)if(e.texture&&e.representation==id.representation&&e.premul==premul){e.stamp=++clockUse;return e.texture;}
    const std::size_t bytes=LogoMipMath::Bytes(id.w,id.h);if(bytes>CacheBudget)return nullptr;
    while(cacheBytes+bytes>CacheBudget){auto* e=Oldest();if(!e)return nullptr;Drop(*e);}
    CacheEntry* slot=nullptr;for(auto& e:cache)if(!e.texture){slot=&e;break;}
    if(!slot){slot=Oldest();if(!slot)return nullptr;Drop(*slot);}
    auto* replacement=MakeMips(d,base,id,premul);
    if(!replacement)return nullptr;
    slot->representation=id.representation;slot->premul=premul;slot->texture=replacement;slot->bytes=bytes;slot->stamp=++clockUse;cacheBytes+=bytes;return replacement;
}
struct D3DStateOps {
    IDirect3DDevice9* d;
    static D3DSAMPLERSTATETYPE Sampler(unsigned k){
        static constexpr D3DSAMPLERSTATETYPE states[]={D3DSAMP_MINFILTER,D3DSAMP_MAGFILTER,D3DSAMP_MIPFILTER,D3DSAMP_MAXMIPLEVEL,D3DSAMP_MIPMAPLODBIAS};
        return states[k];
    }
    bool Get(unsigned k,std::uint32_t& out){
        DWORD v=0;const HRESULT hr=k==LogoFilterPolicy::AlphaTest?d->lpVtbl->GetRenderState(d,D3DRS_ALPHATESTENABLE,&v):d->lpVtbl->GetSamplerState(d,0,Sampler(k),&v);out=v;return SUCCEEDED(hr);
    }
    bool Set(unsigned k,std::uint32_t v){
        const HRESULT hr=k==LogoFilterPolicy::AlphaTest?d->lpVtbl->SetRenderState(d,D3DRS_ALPHATESTENABLE,v):d->lpVtbl->SetSamplerState(d,0,Sampler(k),v);return SUCCEEDED(hr);
    }
};
struct DrawScope {
    IDirect3DDevice9* d;D3DStateOps ops;LogoFilterPolicy::StateScope<D3DStateOps> state;
    IDirect3DBaseTexture9* prior=nullptr;bool changedTexture=false;
    explicit DrawScope(IDirect3DDevice9* dev):d(dev),ops{dev},state(ops) {
        if(disabled||d!=boundDevice||!bound||current.id<0)return;
        if(FAILED(d->lpVtbl->GetTexture(d,0,&prior))||!prior)return;
        if(prior!=bound)return;
        DWORD blend=0,src=0,dst=0,alphaTest=0,alphaRef=0,alphaFunc=0;
        if(FAILED(d->lpVtbl->GetRenderState(d,D3DRS_ALPHABLENDENABLE,&blend))||
           FAILED(d->lpVtbl->GetRenderState(d,D3DRS_SRCBLEND,&src))||
           FAILED(d->lpVtbl->GetRenderState(d,D3DRS_DESTBLEND,&dst))||
           FAILED(d->lpVtbl->GetRenderState(d,D3DRS_ALPHATESTENABLE,&alphaTest))||
           FAILED(d->lpVtbl->GetRenderState(d,D3DRS_ALPHAREF,&alphaRef))||
           FAILED(d->lpVtbl->GetRenderState(d,D3DRS_ALPHAFUNC,&alphaFunc)))return;
        // Never change a nonstandard draw or its blend equation. Preserve game tint/vertex opacity.
        if(!blend||dst!=D3DBLEND_INVSRCALPHA||(src!=D3DBLEND_SRCALPHA&&src!=D3DBLEND_ONE))return;
        if(alphaTest&&alphaFunc!=D3DCMP_GREATER&&alphaFunc!=D3DCMP_GREATEREQUAL&&alphaFunc!=D3DCMP_ALWAYS)return;
        const bool premul=src==D3DBLEND_ONE;
        IDirect3DTexture9* replacement=nullptr;
        if(current.levels<2){replacement=Mips(d,prior,current,premul);if(!replacement)return;}
        LogoFilterPolicy::Desired desired{};
        desired.set[LogoFilterPolicy::Min]=true;desired.value[LogoFilterPolicy::Min]=D3DTEXF_LINEAR;
        desired.set[LogoFilterPolicy::Mag]=true;desired.value[LogoFilterPolicy::Mag]=D3DTEXF_LINEAR;
        desired.set[LogoFilterPolicy::Mip]=true;desired.value[LogoFilterPolicy::Mip]=D3DTEXF_LINEAR;
        desired.set[LogoFilterPolicy::MaxMip]=true;desired.value[LogoFilterPolicy::MaxMip]=0;
        desired.set[LogoFilterPolicy::LodBias]=true;desired.value[LogoFilterPolicy::LodBias]=0;
        // Only remove thresholding which discards partially-transparent coverage.
        if(alphaTest&&alphaRef>0&&(alphaFunc==D3DCMP_GREATER||alphaFunc==D3DCMP_GREATEREQUAL)){
            desired.set[LogoFilterPolicy::AlphaTest]=true;desired.value[LogoFilterPolicy::AlphaTest]=FALSE;
        }
        state.Apply(desired);if(!state.Active())return;
        if(replacement){
            if(FAILED(originalSet(d,0,reinterpret_cast<IDirect3DBaseTexture9*>(replacement)))){state.Restore();return;}
            changedTexture=true;
        }
        if(reportCount<16&&!reported[current.id]){
            reported[current.id]=true;++reportCount;const auto& id=LogoSamplingData::Labels[current.id];
            Log("LogoFilter: scoped %s %s member=%u %ux%u native levels=%u filtered levels=%u premul=%u cache=%u KiB.",id.club,id.kind,id.member,current.w,current.h,current.levels,replacement?replacement->lpVtbl->GetLevelCount(replacement):current.levels,unsigned(premul),unsigned(cacheBytes/1024));
        }
    }
    ~DrawScope(){
        if(changedTexture&&FAILED(originalSet(d,0,prior)))disabled=true;
        if(!state.Restore())disabled=true;
        if(prior)prior->lpVtbl->Release(prior);
    }
    DrawScope(const DrawScope&)=delete;DrawScope& operator=(const DrawScope&)=delete;
};
}
