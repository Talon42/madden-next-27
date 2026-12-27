#pragma once
#include <wincodec.h>
#include "PlayCallAtlas.generated.h"
#include "PlayCallCache.h"

// This proof is opt-in via a game-local directory. It never writes game archives.
namespace TextureLab {
using namespace TextureLabAtlas;
decltype(IDirect3DDevice9Vtbl::SetTexture) originalSet=nullptr;
IDirect3DDevice9* device=nullptr;
DWORD renderThread=0;
bool enabled=false, developerPreview=false, bundledBadges=false;
unsigned reports=0;
wchar_t file[MAX_PATH]{};
constexpr GUID inspected={0x271ece49,0x445b,0x4a1c,{0x9a,0xfd,0x7c,0x14,0xbc,0xf0,0x9e,0x0f}};
using Pixels=DWORD[AtlasSize*AtlasSize];

void Release(IDirect3DTexture9*& texture) {
    if(texture){texture->lpVtbl->Release(texture);texture=nullptr;}
}
bool ReadConfiguration(const wchar_t* ini) {
    file[0]=0;
    if(GetPrivateProfileIntW(L"TextureLab",L"Enabled",0,ini)!=1)return false;
    wchar_t dir[MAX_PATH]{},canonical[MAX_PATH]{};
    DWORD n=GetPrivateProfileStringW(L"TextureLab",L"Directory",L"",dir,MAX_PATH,ini);
    if(n<3||n>=MAX_PATH-1||dir[1]!=L':'||dir[2]!=L'\\')return false;
    n=GetFullPathNameW(dir,MAX_PATH,canonical,nullptr);
    if(!n||n>=MAX_PATH-1)return false;
    wchar_t drive[]={canonical[0],L':',L'\\',0};
    UINT type=GetDriveTypeW(drive);
    if(type!=DRIVE_FIXED&&type!=DRIVE_REMOVABLE)return false;
    if(swprintf_s(file,L"%s\\PlayCall-Atlas-HD.png",canonical)<1)return false;
    const DWORD attributes=GetFileAttributesW(file);
    return attributes!=INVALID_FILE_ATTRIBUTES&&!(attributes&FILE_ATTRIBUTE_DIRECTORY);
}
bool EnabledAtStartup() {
    wchar_t p[MAX_PATH]{};
    const DWORD n=GetModuleFileNameW(nullptr,p,MAX_PATH);
    if(!n || n>=MAX_PATH)return false;
    wchar_t* slash=wcsrchr(p,L'\\');
    if(!slash || _wcsicmp(slash+1,L"mainapp.exe"))return false;
    *slash=0;
    wchar_t ini[MAX_PATH]{};
        developerPreview=swprintf_s(ini,L"%s\\MaddenTextureLab.ini",p)>0 && ReadConfiguration(ini);
    if(developerPreview)return true;
    if(swprintf_s(file,L"%s\\ControllerArtwork\\PlayCall-Badges.png",p)<1)return false;
    const DWORD a=GetFileAttributesW(file);
    bundledBadges=a!=INVALID_FILE_ATTRIBUTES&&!(a&FILE_ATTRIBUTE_DIRECTORY);
    return bundledBadges;
}
DWORD ReadTexel(const BYTE* row,UINT x,D3DFORMAT fmt) {
    switch(fmt) {
        case D3DFMT_A8: return (DWORD(row[x])<<24)|0xffffff;
        case D3DFMT_A8L8: return (DWORD(row[x*2+1])<<24)|(DWORD(row[x*2])*0x010101);
        case D3DFMT_A8R8G8B8: {DWORD p;memcpy(&p,row+4*x,4);return p;}
        case D3DFMT_A4R4G4B4: {
            WORD p;memcpy(&p,row+2*x,2);
            DWORD result=0;for(int i=0;i<4;++i)result|=DWORD((p>>(4*i))&15)*17<<(8*i);
            return result;
        }
        default:return 0;
    }
}
UINT PixelSize(D3DFORMAT fmt) {
    switch(fmt){
       case D3DFMT_A8:return 1;
       case D3DFMT_A8L8:case D3DFMT_A4R4G4B4:return 2;
       case D3DFMT_A8R8G8B8:return 4;
       default:return 0;
    }
}
bool ReadAtlas(IDirect3DTexture9* t,Pixels& out, D3DSURFACE_DESC& info) {
    if(FAILED(t->lpVtbl->GetLevelDesc(t,0,&info))||info.Width!=AtlasSize||info.Height!=AtlasSize||
       !PixelSize(info.Format)||t->lpVtbl->GetLevelCount(t)!=1)return false;
    D3DLOCKED_RECT lock{};
    if(FAILED(t->lpVtbl->LockRect(t,0,&lock,nullptr,D3DLOCK_READONLY|D3DLOCK_NO_DIRTY_UPDATE)))return false;
    bool valid=lock.pBits&&lock.Pitch>=static_cast<INT>(AtlasSize*PixelSize(info.Format));
    if(valid)for(UINT y=0;y<AtlasSize;++y)for(UINT x=0;x<AtlasSize;++x)
        out[y*AtlasSize+x]=ReadTexel(static_cast<const BYTE*>(lock.pBits)+y*lock.Pitch,x,info.Format);
    const HRESULT done=t->lpVtbl->UnlockRect(t,0);
    return valid&&SUCCEEDED(done);
}
unsigned long long AlphaFingerprint(const Pixels& pixels,bool flipped) {
    unsigned long long hash=0xcbf29ce484222325ULL;
    for(UINT y=0;y<AtlasSize;++y)for(UINT x=0;x<AtlasSize;++x){
        const unsigned actual=pixels[(flipped?(AtlasSize-1-y):y)*AtlasSize+x]>>24;
        hash=(hash^((actual+8)/17))*0x100000001b3ULL;
    }
    return hash;
}
HRESULT Png(DWORD* pixels,const wchar_t* path=file) {
    const HRESULT init=CoInitializeEx(nullptr,COINIT_APARTMENTTHREADED);
    if(FAILED(init)&&init!=RPC_E_CHANGED_MODE)return init;
    IWICImagingFactory* wic=nullptr;IWICBitmapDecoder* decoder=nullptr;
    IWICBitmapFrameDecode* frame=nullptr;
    IWICFormatConverter* converter=nullptr;
    HRESULT hr=CoCreateInstance(CLSID_WICImagingFactory,nullptr,CLSCTX_INPROC_SERVER,IID_IWICImagingFactory,(void**)&wic);
    if(SUCCEEDED(hr)) hr=wic->lpVtbl->CreateDecoderFromFilename(wic,path,&GUID_VendorMicrosoft,GENERIC_READ,WICDecodeMetadataCacheOnLoad,&decoder);
    if(SUCCEEDED(hr)) {
        GUID type{}; hr=decoder->lpVtbl->GetContainerFormat(decoder,&type);
        if(SUCCEEDED(hr)&&!IsEqualGUID(type,GUID_ContainerFormatPng))hr=E_INVALIDARG;
    }
    if(SUCCEEDED(hr)) hr=decoder->lpVtbl->GetFrame(decoder,0,&frame);
    if(SUCCEEDED(hr)) {
        UINT x=0,y=0;hr=frame->lpVtbl->GetSize(frame,&x,&y);
        if(SUCCEEDED(hr)&&(x!=AtlasSize*4||y!=AtlasSize*4))hr=E_INVALIDARG;
    }
    if(SUCCEEDED(hr)) hr=wic->lpVtbl->CreateFormatConverter(wic,&converter);
    if(SUCCEEDED(hr)) hr=converter->lpVtbl->Initialize(converter,reinterpret_cast<IWICBitmapSource*>(frame),
             GUID_WICPixelFormat32bppBGRA,WICBitmapDitherTypeNone,nullptr,0.0,WICBitmapPaletteTypeCustom);
    if(SUCCEEDED(hr)) hr=converter->lpVtbl->CopyPixels(converter,nullptr,AtlasSize*4*4,AtlasSize*4*AtlasSize*4*4,reinterpret_cast<BYTE*>(pixels));
    if(converter)converter->lpVtbl->Release(converter);
    if(frame)frame->lpVtbl->Release(frame);
    if(decoder)decoder->lpVtbl->Release(decoder);
    if(wic)wic->lpVtbl->Release(wic);
    if(SUCCEEDED(init))CoUninitialize();
    return hr;
}



// Badge resources are identified by exact texel content, never screen coordinates.
struct BadgeId { UINT w=0,h=0; unsigned long long hash=0; };
BadgeId badgeId{};
IDirect3DTexture9* transparentBadge=nullptr, *coinArt=nullptr;
wchar_t badgeRule[MAX_PATH]{}, badgeArt[MAX_PATH]{}, captureDir[MAX_PATH]{};
constexpr GUID badgeCache={0xa953a53a,0x2bd1,0x4010,{0x89,0x22,0x6a,0x84,0x44,0xc3,0x16,0x73}};
unsigned captureCount=0;
bool unified=false, badgeReported=false;
struct BadgeTexture { BadgeId id; DWORD epoch; };
DWORD badgeEpoch=0;
bool IdentityMatches(BadgeId a,BadgeId b){return a.hash && a.hash==b.hash && a.w==b.w && a.h==b.h;}
bool PathsFromAtlas(){
    wchar_t dir[MAX_PATH]{};
    if(wcscpy_s(dir,file))return false;
    auto* slash=wcsrchr(dir,L'\\');if(!slash)return false;*slash=0;
    return swprintf_s(badgeRule,L"%s\\PlayCall-Badge.txt",dir)>0 &&
           swprintf_s(badgeArt,L"%s\\PlayCall-Badges-HD.png",dir)>0 &&
           swprintf_s(captureDir,L"%s\\Badge Capture",dir)>0;
}
BadgeId ReadBadgeRule(){
    BadgeId id{};
    FILE* input=nullptr;
    if(_wfopen_s(&input,badgeRule,L"rb") || !input)return id;
    char line[96]{};char tail=0;
    const bool ok=fgets(line,sizeof(line),input) &&
        sscanf_s(line,"%u %u %llx %c",&id.w,&id.h,&id.hash,&tail,1u)==3 &&
        id.w>0&&id.h>0&&id.w<=256&&id.h<=256&&id.hash;
    fclose(input);
    return ok?id:BadgeId{};
}
BadgeId DescribeBadge(IDirect3DBaseTexture9* base,bool capture){
    BadgeId id{};
    if(!base||base->lpVtbl->GetType(base)!=D3DRTYPE_TEXTURE)return id;
    auto* t=reinterpret_cast<IDirect3DTexture9*>(base);
    BadgeTexture cached{};DWORD n=sizeof(cached);
    if(SUCCEEDED(t->lpVtbl->GetPrivateData(t,badgeCache,&cached,&n))&&
        (!capture||cached.epoch==badgeEpoch))return cached.id;
    D3DSURFACE_DESC desc{};
    if(SUCCEEDED(t->lpVtbl->GetLevelDesc(t,0,&desc))&&desc.Width>0&&desc.Height>0&&
        desc.Width<=256&&desc.Height<=256&&PixelSize(desc.Format)){
        D3DLOCKED_RECT lock{};
        if(SUCCEEDED(t->lpVtbl->LockRect(t,0,&lock,nullptr,D3DLOCK_READONLY|D3DLOCK_NO_DIRTY_UPDATE))){
            if(lock.pBits&&lock.Pitch>=INT(desc.Width*PixelSize(desc.Format))){
                auto data=std::unique_ptr<DWORD[]>(new(std::nothrow) DWORD[desc.Width*desc.Height]);
                if(data){
                    id={desc.Width,desc.Height,0xcbf29ce484222325ULL};
                    unsigned minimum=255,maximum=0;
                    for(UINT y=0;y<id.h;++y)for(UINT x=0;x<id.w;++x){
                        const DWORD p=ReadTexel(static_cast<const BYTE*>(lock.pBits)+y*lock.Pitch,x,desc.Format);
                        data[y*id.w+x]=p;
                        auto a=p>>24;if(a<minimum)minimum=a;if(a>maximum)maximum=a;
                        for(UINT i=0;i<4;++i)id.hash=(id.hash^((p>>(i*8))&255))*0x100000001b3ULL;
                    }
                    if(capture&&captureCount<384&&minimum<maximum){
                        wchar_t dest[MAX_PATH]{};
                        if(swprintf_s(dest,L"%s\\%ux%u-%016llx.bgra",captureDir,id.w,id.h,id.hash)>0){
                            HANDLE f=CreateFileW(dest,GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);
                            if(f!=INVALID_HANDLE_VALUE){
                                DWORD written=0;WriteFile(f,data.get(),id.w*id.h*4,&written,nullptr);CloseHandle(f);++captureCount;
                            }
                        }
                    }
                }
            }
            t->lpVtbl->UnlockRect(t,0);
        }
    }
    cached={id,capture?badgeEpoch:0};
    t->lpVtbl->SetPrivateData(t,badgeCache,&cached,sizeof(cached),0);
    return id;
}
#include "../../Artwork/UI/Header Icons/Source/HeaderCircleArt.h"
IDirect3DTexture9* TransparentBadge(){
    if(transparentBadge)return transparentBadge;
    IDirect3DTexture9* t=nullptr;
    if(FAILED(device->lpVtbl->CreateTexture(device,1,1,1,0,D3DFMT_A8R8G8B8,D3DPOOL_MANAGED,&t,nullptr)))return nullptr;
    D3DLOCKED_RECT l{};
    if(FAILED(t->lpVtbl->LockRect(t,0,&l,nullptr,0))){Release(t);return nullptr;}
    const DWORD clear=0;memcpy(l.pBits,&clear,sizeof(clear));
    if(FAILED(t->lpVtbl->UnlockRect(t,0))){Release(t);return nullptr;}
    transparentBadge=t;return t;
}
constexpr UINT Scale=4, HD=AtlasSize*Scale, CellCount=_countof(Cells);
struct MatchSlot {
    IDirect3DTexture9* stock=nullptr,*preview=nullptr;
    bool reversed=false;
    std::uint64_t lastUse=0;
};
MatchSlot matches[8];
std::uint64_t matchUse=0;
std::unique_ptr<DWORD[]> pixelsHD;
bool wanted=false,keyWasDown=false,firstDraw=false;
FILETIME loadedStamp{};
ULONGLONG nextPoll=0;
decltype(IDirect3DDevice9Vtbl::DrawPrimitive) realDP=nullptr;
decltype(IDirect3DDevice9Vtbl::DrawIndexedPrimitive) realDIP=nullptr;
decltype(IDirect3DDevice9Vtbl::DrawPrimitiveUP) realDPUP=nullptr;
decltype(IDirect3DDevice9Vtbl::DrawIndexedPrimitiveUP) realDIPUP=nullptr;

UINT Count(){UINT n=0;for(auto& s:matches)if(s.stock)++n;return n;}
namespace ClubLogoFilter { void Reset(IDirect3DDevice9*); }
void AttachDevice(IDirect3DDevice9* d){
    if(d==device)return;
    HeaderCircleArt::Reset(nullptr);ClubLogoFilter::Reset(nullptr);
    for(auto& s:matches){Release(s.preview);Release(s.stock);s.reversed=false;s.lastUse=0;}matchUse=0;
    Release(transparentBadge);Release(coinArt);badgeReported=false;device=d;renderThread=0;reports=0;firstDraw=false;if(d&&bundledBadges){wanted=true;loadedStamp={};nextPoll=0;}
}
bool IsGlyphPixel(UINT x,UINT y){
    for(const auto& c:Cells)if(x>=c.x*Scale&&x<(c.x+W)*Scale&&y>=c.y*Scale&&y<(c.y+H)*Scale)return true;
    return false;
}
IDirect3DTexture9* BuildHdTexture(const MatchSlot& slot,const DWORD* art){
    if(!slot.stock||!device||!art)return nullptr;
    Pixels source{};
    D3DSURFACE_DESC desc{};
    if(!ReadAtlas(slot.stock,source,desc)||AlphaFingerprint(source,slot.reversed)!=Fingerprint)return nullptr;
    IDirect3DTexture9* t=nullptr;
    HRESULT hr=device->lpVtbl->CreateTexture(device,HD,HD,1,0,D3DFMT_A8R8G8B8,D3DPOOL_MANAGED,&t,nullptr);
    if(FAILED(hr)||!t)return nullptr;
    D3DLOCKED_RECT lock{};
    hr=t->lpVtbl->LockRect(t,0,&lock,nullptr,0);
    if(FAILED(hr)){Release(t);return nullptr;}
    bool ok=lock.pBits&&lock.Pitch>=static_cast<INT>(HD*4);
    if(ok)for(UINT y=0;y<HD;++y){
        auto* mapped=reinterpret_cast<DWORD*>(static_cast<BYTE*>(lock.pBits)+y*lock.Pitch);
        const UINT canonical=slot.reversed?HD-1-y:y;
        for(UINT x=0;x<HD;++x)
            mapped[x]=IsGlyphPixel(x,canonical)?art[canonical*HD+x]:source[(y/Scale)*AtlasSize+x/Scale];
    }
    hr=t->lpVtbl->UnlockRect(t,0);
    if(!ok||FAILED(hr)){Release(t);return nullptr;}
    return t;
}
bool ReloadHd(const wchar_t* image=file, BadgeId selection={}){
    std::unique_ptr<DWORD[]> incoming(new(std::nothrow) DWORD[HD*HD]);
    if(!incoming)return false;
    HRESULT hr=Png(incoming.get(),image);
    if(FAILED(hr)){Log("TextureLab: expected 512x512 PlayCall-Atlas-HD.png; invalid PNG hr=%08lx.",hr);return false;}
    IDirect3DTexture9* staged[_countof(matches)]{};
    bool ok=true;
    for(UINT i=0;i<_countof(matches)&&ok;++i)
        if(matches[i].stock){staged[i]=BuildHdTexture(matches[i],incoming.get());ok=staged[i]!=nullptr;}
    if(!ok){for(auto*& t:staged)Release(t);Log("TextureLab: couldn't allocate the HD atlas; retaining prior preview.");return false;}
    for(UINT i=0;i<_countof(matches);++i){
        Release(matches[i].preview);matches[i].preview=staged[i];
    }
    Release(coinArt);pixelsHD=std::move(incoming);badgeId=selection;unified=selection.hash!=0;badgeReported=false;
    firstDraw=false;
    Log("TextureLab: loaded 512x512 Play Call atlas (4x each axis); matched copies=%u.",Count());
    return true;
}
void RestoreHd(){
    wanted=false;Release(coinArt);pixelsHD.reset();badgeId={};unified=false;
    for(auto& slot:matches)Release(slot.preview);
    Log("TextureLab: HD preview off, original texture active.");
}
MatchSlot* MatchTexture(IDirect3DBaseTexture9* base){
    if(!base || base->lpVtbl->GetType(base)!=D3DRTYPE_TEXTURE)return nullptr;
    auto* t=reinterpret_cast<IDirect3DTexture9*>(base);
    for(auto& s:matches)if(s.stock==t){s.lastUse=++matchUse;return &s;}
    DWORD prior=0,bytes=sizeof(prior);
    if(SUCCEEDED(t->lpVtbl->GetPrivateData(t,inspected,&prior,&bytes)))return nullptr;
    D3DSURFACE_DESC info{};
    if(FAILED(t->lpVtbl->GetLevelDesc(t,0,&info)))return nullptr;
    const auto reject=[&](){
        const DWORD tested=1;
        t->lpVtbl->SetPrivateData(t,inspected,&tested,sizeof(tested),0);
    };
    if(info.Width!=AtlasSize||info.Height!=AtlasSize||info.Format!=D3DFMT_A8R8G8B8){
        reject();return nullptr;
    }
    Pixels data{};
    if(!ReadAtlas(t,data,info))return nullptr;
    const bool straight=AlphaFingerprint(data,false)==Fingerprint;
    const bool flipped=AlphaFingerprint(data,true)==Fingerprint;
    if(!straight&&!flipped){reject();return nullptr;}

    // The engine recreates these atlases across matches. Store only negatives
    // on the texture object, so a positive can reenter after LRU eviction.
    auto& s=matches[PlayCallCache::Victim(matches)];
    const bool recycled=s.stock!=nullptr;
    Release(s.preview);Release(s.stock);
    s.stock=t;t->lpVtbl->AddRef(t);s.reversed=!straight;s.lastUse=++matchUse;
    if(wanted&&pixelsHD)s.preview=BuildHdTexture(s,pixelsHD.get());
    if(reports++<24)Log("TextureLab: recognized native Play Call atlas; cached=%u recycled=%u.",Count(),unsigned(recycled));
    return &s;
}
#include "../../Artwork/Logos/Source/ClubLogoFilter.h"
HRESULT STDMETHODCALLTYPE Hook(IDirect3DDevice9* d,DWORD stage,IDirect3DBaseTexture9* base) {
    if(enabled&&d==device&&stage==0){
        const DWORD tid=GetCurrentThreadId();
        if(!renderThread||renderThread==tid){renderThread=tid;}
    }
    const auto hr=originalSet(d,stage,base);
    if(SUCCEEDED(hr)&&enabled&&d==device&&stage==0&&renderThread==GetCurrentThreadId())ClubLogoFilter::Bind(d,base);
    return hr;
}
// The actual draw can use a cached binding. Substitute on that draw only,
// then restore the original handle so the engine's state cache stays valid.

// Keep the game's bitmap font sampling for ordinary text. Only use the
// replacement atlas on an unambiguous single controller glyph draw.
bool BadgeTexCoordOffset(IDirect3DDevice9* d,UINT& off){
    IDirect3DVertexDeclaration9* decl=nullptr;
    if(FAILED(d->lpVtbl->GetVertexDeclaration(d,&decl))||!decl)return false;
    D3DVERTEXELEMENT9 elements[MAXD3DDECLLENGTH+1]{};UINT size=_countof(elements);
    HRESULT hr=decl->lpVtbl->GetDeclaration(decl,elements,&size);decl->lpVtbl->Release(decl);
    if(FAILED(hr))return false;
    for(UINT i=0;i<size&&i<_countof(elements);++i){
        const auto& e=elements[i];
        if(e.Stream==0&&e.Usage==D3DDECLUSAGE_TEXCOORD&&e.UsageIndex==0&&e.Type==D3DDECLTYPE_FLOAT2){
            off=e.Offset;return true;
        }
    }
    return false;
}
bool BadgeUvBounds(const void* data,UINT stride,UINT count,UINT off,bool reversed){
    if(!data||count<4||count>6||stride<8||stride>128||off>stride-8)return false;
    float loX=1000,loY=1000,hiX=-1000,hiY=-1000;
    for(UINT i=0;i<count;++i){
        float uv[2];memcpy(uv,static_cast<const BYTE*>(data)+i*stride+off,8);
        if(!(uv[0]>=0&&uv[0]<=1&&uv[1]>=0&&uv[1]<=1))return false;
        const float x=uv[0]*AtlasSize,y=(reversed?1.0f-uv[1]:uv[1])*AtlasSize;
        if(x<loX)loX=x;if(x>hiX)hiX=x;if(y<loY)loY=y;if(y>hiY)hiY=y;
    }
    constexpr float epsilon=.75f;
    if(hiX-loX<float(W)-2.0f||hiY-loY<float(H)-2.0f)return false;
    for(const auto& c:Cells){
        if(loX>=c.x-epsilon&&hiX<=c.x+W+epsilon&&loY>=c.y-epsilon&&hiY<=c.y+H+epsilon)return true;
    }
    return false;
}
bool BadgeAtlasDraw(IDirect3DDevice9* d,const MatchSlot& slot,const void* data,UINT stride,UINT count){
    UINT off=0;
    return BadgeTexCoordOffset(d,off)&&BadgeUvBounds(data,stride,count,off,slot.reversed);
}
struct DrawScope {
    IDirect3DDevice9* d;
    IDirect3DBaseTexture9* before=nullptr;
    bool bound=false;
    explicit DrawScope(IDirect3DDevice9* deviceForDraw,const void* vertices=nullptr,UINT stride=0,UINT count=0):d(deviceForDraw){
        if(!enabled||!wanted||!pixelsHD||d!=device||
           (renderThread&&renderThread!=GetCurrentThreadId()))return;
        if(FAILED(d->lpVtbl->GetTexture(d,0,&before))||!before)return;
        MatchSlot* slot=MatchTexture(before);
        if(slot&&slot->preview&&vertices&&BadgeAtlasDraw(d,*slot,vertices,stride,count))
            bound=SUCCEEDED(originalSet(d,0,reinterpret_cast<IDirect3DBaseTexture9*>(slot->preview)));
        if(!slot&&unified&&IdentityMatches(DescribeBadge(before,false),badgeId)){
            if(auto* blank=TransparentBadge()){
                bound=SUCCEEDED(originalSet(d,0,reinterpret_cast<IDirect3DBaseTexture9*>(blank)));
                if(bound&&!badgeReported){badgeReported=true;Log("TextureLab: matched stock badge texture; alpha cleared for live preview.");}
            }
        }
        if(!slot&&!unified&&captureDir[0]&&captureCount<384 &&
           GetFileAttributesW(captureDir)!=INVALID_FILE_ATTRIBUTES)DescribeBadge(before,true);
        if(slot&&bound&&!firstDraw){firstDraw=true;Log("TextureLab: matched only the controller glyph UVs; other text draws keep their native texture.");}
    }
    ~DrawScope(){
        if(bound)originalSet(d,0,before);
        if(before)before->lpVtbl->Release(before);
    }
    DrawScope(const DrawScope&)=delete;
    DrawScope& operator=(const DrawScope&)=delete;
};

// Diagnostic only. The shared stock texture is never replaced by this build.
bool traceBadgeDraws=false;
constexpr BadgeId observedCircle={64,64,0x44fc6ce217d89f05ULL};
struct DrawFacts {
    UINT kind=0,prim=0,count=0,n=0,stride=0,shader=0,why=0;
    DWORD factor=0;
    DWORD color[8]{};
    UINT colorCount[8]{},more=0;
};
DrawFacts observedDraws[96]{};
UINT observedCount=0;
bool IsCircleDraw(IDirect3DDevice9* d){
    if(!enabled||!wanted||d!=device||
       (renderThread&&renderThread!=GetCurrentThreadId()))return false;
    IDirect3DBaseTexture9* t=nullptr;
    if(FAILED(d->lpVtbl->GetTexture(d,0,&t))||!t)return false;
    const bool exact=IdentityMatches(DescribeBadge(t,false),observedCircle);
    t->lpVtbl->Release(t);
    return exact;
}
UINT VertexCount(D3DPRIMITIVETYPE p,UINT count){
    if(count>1024)return 0;
    switch(p){
    case D3DPT_POINTLIST:return count;
    case D3DPT_LINELIST:return count*2;
    case D3DPT_LINESTRIP:return count+1;
    case D3DPT_TRIANGLELIST:return count*3;
    case D3DPT_TRIANGLESTRIP:case D3DPT_TRIANGLEFAN:return count+2;
    default:return 0;
    }
}
bool DiffuseOffset(IDirect3DDevice9* d,UINT& off){
    IDirect3DVertexDeclaration9* decl=nullptr;
    if(FAILED(d->lpVtbl->GetVertexDeclaration(d,&decl))||!decl)return false;
    D3DVERTEXELEMENT9 elements[MAXD3DDECLLENGTH+1]{};UINT size=_countof(elements);
    HRESULT hr=decl->lpVtbl->GetDeclaration(decl,elements,&size);decl->lpVtbl->Release(decl);
    if(FAILED(hr))return false;
    for(UINT i=0;i<size&&i<_countof(elements);++i){
        const auto& e=elements[i];
        if(e.Stream==0&&e.Usage==D3DDECLUSAGE_COLOR&&e.UsageIndex==0&&e.Type==D3DDECLTYPE_D3DCOLOR){
            off=e.Offset;return true;
        }
    }
    return false;
}
void CountDiffuse(DrawFacts& f,const void* raw,UINT n,UINT stride,UINT off){
    if(!raw||!n||n>3072||stride<4||stride>512||off>stride-4){f.why=4;return;}
    const auto* p=static_cast<const BYTE*>(raw);
    for(UINT i=0;i<n;++i){
        DWORD c=0;memcpy(&c,p+i*stride+off,4);UINT j=0;
        while(j<_countof(f.color)&&f.colorCount[j]&&f.color[j]!=c)++j;
        if(j==_countof(f.color))++f.more;else{f.color[j]=c;++f.colorCount[j];}
    }
}
void ReportCircle(IDirect3DDevice9* d,DrawFacts& f){
    d->lpVtbl->GetRenderState(d,D3DRS_TEXTUREFACTOR,&f.factor);
    IDirect3DPixelShader9* ps=nullptr;
    if(SUCCEEDED(d->lpVtbl->GetPixelShader(d,&ps))&&ps){f.shader=1;ps->lpVtbl->Release(ps);}
    for(UINT i=0;i<observedCount;++i)if(!memcmp(&f,&observedDraws[i],sizeof(f)))return;
    if(observedCount>=_countof(observedDraws))return;
    observedDraws[observedCount++]=f;
    Log("BadgeTrace: draw=%u primitive=%u count=%u vertices=%u stride=%u textureFactor=%08lx shader=%u result=%u extraColors=%u",
        f.kind,f.prim,f.count,f.n,f.stride,f.factor,f.shader,f.why,f.more);
    for(UINT i=0;i<_countof(f.color)&&f.colorCount[i];++i)
        Log("BadgeTrace: diffuse=%08lx occurrences=%u",f.color[i],f.colorCount[i]);
}
void TraceUp(IDirect3DDevice9* d,UINT kind,D3DPRIMITIVETYPE p,UINT count,const void* vertices,UINT n,UINT stride){
    if(!traceBadgeDraws||!IsCircleDraw(d))return;
    DrawFacts f{};f.kind=kind;f.prim=p;f.count=count;f.n=n;f.stride=stride;
    UINT off=0;if(DiffuseOffset(d,off))CountDiffuse(f,vertices,n,stride,off);else f.why=1;
    ReportCircle(d,f);
}
void TraceBuffered(IDirect3DDevice9* d,UINT kind,D3DPRIMITIVETYPE p,UINT count,INT start,UINT n){
    if(!traceBadgeDraws||!IsCircleDraw(d))return;
    DrawFacts f{};f.kind=kind;f.prim=p;f.count=count;f.n=n;
    UINT off=0,streamOff=0,stride=0;IDirect3DVertexBuffer9* vb=nullptr;
    if(!DiffuseOffset(d,off))f.why=1;
    else if(FAILED(d->lpVtbl->GetStreamSource(d,0,&vb,&streamOff,&stride))||!vb)f.why=2;
    else {
        f.stride=stride; D3DVERTEXBUFFER_DESC desc{};
        const unsigned long long offset=start<0?~0ULL:static_cast<unsigned long long>(start)*stride+streamOff;
        const unsigned long long length=static_cast<unsigned long long>(n)*stride;
        if(FAILED(vb->lpVtbl->GetDesc(vb,&desc))||!n||n>3072||stride<4||stride>512||
            offset>desc.Size||length>desc.Size-offset)f.why=4;
        else if(desc.Usage&D3DUSAGE_WRITEONLY)f.why=3;
        else {
            void* mem=nullptr;
            if(FAILED(vb->lpVtbl->Lock(vb,UINT(offset),UINT(length),&mem,D3DLOCK_READONLY)))f.why=5;
            else {CountDiffuse(f,mem,n,stride,off);vb->lpVtbl->Unlock(vb);}
        }
        vb->lpVtbl->Release(vb);
    }
    ReportCircle(d,f);
}
// Verified Play Call sprite draws are straight-alpha XYZRHW triangle strips.
// Suppress no shader draws, no blended batches, and no unmapped tint.
bool hideButtonCircles=false;
bool IsButtonTint(const DrawFacts& f){
    return f.why==0 && !f.more && f.colorCount[0]==4 && !f.colorCount[1] &&
           (f.color[0]==0xff757575u || f.color[0]==0xffffffffu);
}
bool IsMatchCommandRing(const DrawFacts& f,const void* v,UINT stride){
    if(f.why||f.more||f.colorCount[0]!=4||f.colorCount[1])return false;
    const bool rim=f.color[0]==0xe5ffffffu, fill=f.color[0]==0xe5757575u;
    if(!rim&&!fill)return false;
    const float x=rim?91.79f:93.79f,w=rim?40.4f:36.4f;
    float x0=1000,x1=-1000,y0=1000,y1=-1000;
    for(UINT j=0;j<4;++j){
        float xy[2];memcpy(xy,static_cast<const BYTE*>(v)+j*stride,8);
        if(!(xy[0]>=x-.4f&&xy[0]<=275&&xy[1]>=405&&xy[1]<=600))return false;
        if(xy[0]<x0)x0=xy[0];if(xy[0]>x1)x1=xy[0];
        if(xy[1]<y0)y0=xy[1];if(xy[1]>y1)y1=xy[1];
    }
    // Play Now draws the left command column at alpha 0xe5. Match only its
    // ring and fill quads; the texture is also used by green formation marks.
    if(x1-x0<w-.5f||x1-x0>w+.5f||y1-y0<w-.5f||y1-y0>w+.5f)return false;
    if(x0<=x+.4f&&x1>=x+w-.4f)return true;
    // On defense, Man Lock adds LB and RB side by side on the top row.
    const float cx=(x0+x1)*.5f,cy=(y0+y1)*.5f;
    return cy>=456&&cy<=465&&((cx>=194&&cx<=201)||(cx>=244&&cx<=251));
}
bool IsButtonQuad(IDirect3DDevice9* d,D3DPRIMITIVETYPE p,UINT count,const void* v,UINT stride){
    if(p!=D3DPT_TRIANGLESTRIP||count!=2||stride!=32||!v)return false;
    UINT off=0;
    if(!DiffuseOffset(d,off))return false;
    DrawFacts f{};CountDiffuse(f,v,4,stride,off);
    if(!IsButtonTint(f)&&!IsMatchCommandRing(f,v,stride))return false;
    IDirect3DPixelShader9* shader=nullptr;
    if(FAILED(d->lpVtbl->GetPixelShader(d,&shader)))return false;
    if(shader){shader->lpVtbl->Release(shader);return false;}
    DWORD blend=0,src=0,dst=0;
    return SUCCEEDED(d->lpVtbl->GetRenderState(d,D3DRS_ALPHABLENDENABLE,&blend))&&blend&&
           SUCCEEDED(d->lpVtbl->GetRenderState(d,D3DRS_SRCBLEND,&src))&&src==D3DBLEND_SRCALPHA&&
           SUCCEEDED(d->lpVtbl->GetRenderState(d,D3DRS_DESTBLEND,&dst))&&dst==D3DBLEND_INVSRCALPHA;
}
struct ButtonOnlyScope {
    IDirect3DDevice9* d;
    IDirect3DBaseTexture9* prior=nullptr;
    bool changed=false;
    ButtonOnlyScope(IDirect3DDevice9* deviceForDraw,D3DPRIMITIVETYPE p,UINT count,const void* v,UINT stride):d(deviceForDraw){
        if(!hideButtonCircles||!firstDraw||!IsCircleDraw(d)||!IsButtonQuad(d,p,count,v,stride))return;
        if(FAILED(d->lpVtbl->GetTexture(d,0,&prior))||!prior)return;
        if(auto* blank=TransparentBadge()){
            changed=SUCCEEDED(originalSet(d,0,reinterpret_cast<IDirect3DBaseTexture9*>(blank)));
            if(changed&&!badgeReported){
                badgeReported=true;
                Log("TextureLab: suppressed only matching gray/white Play Call button quads; other shared-sprite tints unchanged.");
            }
        }
    }
    ~ButtonOnlyScope(){
        if(changed)originalSet(d,0,prior);
        if(prior)prior->lpVtbl->Release(prior);
    }
};
HRESULT STDMETHODCALLTYPE OnDP(IDirect3DDevice9* d,D3DPRIMITIVETYPE p,UINT v,UINT count){
    TraceBuffered(d,1,p,count,INT(v),VertexCount(p,count));DrawScope scope(d);ClubLogoFilter::DrawScope logoFilter(d);return realDP(d,p,v,count);
}
HRESULT STDMETHODCALLTYPE OnDIP(IDirect3DDevice9* d,D3DPRIMITIVETYPE p,INT b,UINT m,UINT n,UINT i,UINT count){
    const long long start=static_cast<long long>(b)+m;TraceBuffered(d,2,p,count,start>=0&&start<=0x7fffffff?INT(start):-1,n);DrawScope scope(d);ClubLogoFilter::DrawScope logoFilter(d);return realDIP(d,p,b,m,n,i,count);
}
// Match the captured Coin Toss banner, circle and confirm-letter draws independently.
struct CoinQuad {
    float x0=1e8f,y0=1e8f,x1=-1e8f,y1=-1e8f,u0=1e8f,v0=1e8f,u1=-1e8f,v1=-1e8f;
    UINT uv=0,colorOffset=0;
    DWORD color=0;
};
bool CoinNear(float a,float b,float e=.26f){return a>=b-e&&a<=b+e;}
bool CoinQuadFacts(IDirect3DDevice9* d,const void* v,UINT n,CoinQuad& q){
    if(!BadgeTexCoordOffset(d,q.uv)||q.uv>24||!DiffuseOffset(d,q.colorOffset)||q.colorOffset>28)return false;
    for(UINT j=0;j<n;++j){
        const BYTE* p=static_cast<const BYTE*>(v)+j*32;
        float xy[2],uv[2];DWORD c=0;memcpy(xy,p,8);memcpy(uv,p+q.uv,8);memcpy(&c,p+q.colorOffset,4);
        if(!(xy[0]>-4096&&xy[0]<8192&&xy[1]>-4096&&xy[1]<8192&&uv[0]>=0&&uv[0]<=1&&uv[1]>=0&&uv[1]<=1))return false;
        if(!j)q.color=c;else if(c!=q.color)return false;
        if(xy[0]<q.x0)q.x0=xy[0];if(xy[0]>q.x1)q.x1=xy[0];
        if(xy[1]<q.y0)q.y0=xy[1];if(xy[1]>q.y1)q.y1=xy[1];
        if(uv[0]<q.u0)q.u0=uv[0];if(uv[0]>q.u1)q.u1=uv[0];
        if(uv[1]<q.v0)q.v0=uv[1];if(uv[1]>q.v1)q.v1=uv[1];
    }
    return true;
}
unsigned coinPanelEdges=0,coinCircleWitness=0,coinGlyphWitness=0; bool coinCircle=false,coinCircleReported=false;
bool coinReported=false;

IDirect3DTexture9* CoinArt(IDirect3DDevice9* d){
    if(coinArt)return coinArt;
    if(!pixelsHD)return nullptr;
    IDirect3DTexture9* t=nullptr;
    if(FAILED(d->lpVtbl->CreateTexture(d,64,64,1,0,D3DFMT_A8R8G8B8,D3DPOOL_MANAGED,&t,nullptr)))return nullptr;
    D3DLOCKED_RECT lock{};
    if(FAILED(t->lpVtbl->LockRect(t,0,&lock,nullptr,0))){Release(t);return nullptr;}
    const bool ok=lock.pBits&&lock.Pitch>=256;
    if(ok)for(UINT y=0;y<64;++y){
        BYTE* row=static_cast<BYTE*>(lock.pBits)+y*lock.Pitch;memset(row,0,256);
        if(y>=8&&y<56)memcpy(row+32,pixelsHD.get()+(Cells[0].y*Scale+y-8)*HD+Cells[0].x*Scale,48*4);
    }
    HRESULT hr=t->lpVtbl->UnlockRect(t,0);
    if(!ok||FAILED(hr)){Release(t);return nullptr;}
    coinArt=t;return t;
}
bool CoinTossDraw(IDirect3DDevice9* d,D3DPRIMITIVETYPE p,UINT n,const void* v,UINT stride,HRESULT& out){
    if(!bundledBadges||!wanted||!pixelsHD||d!=device||!v||stride!=32||n!=2||
       (renderThread&&renderThread!=GetCurrentThreadId())||
       (p!=D3DPT_TRIANGLESTRIP&&p!=D3DPT_TRIANGLELIST))return false;
    // Geometry prefilter avoids probing textures for normal gameplay draws.
    float x,y;memcpy(&x,v,4);memcpy(&y,static_cast<const BYTE*>(v)+4,4);
    const bool strip=p==D3DPT_TRIANGLESTRIP&&y>398&&y<589;
    const bool letter=p==D3DPT_TRIANGLELIST&&coinPanelEdges==3&&coinCircle&&x>=-20.0f&&x<=25.0f&&y>=-20.0f&&y<=30.0f;
    if(!strip&&!letter)return false;
    CoinQuad q{};
    if(!CoinQuadFacts(d,v,letter?6:4,q))return false;
    // The two fixed panel corners precede the choice rows. The EA banner
    // logo animates and can disappear between frames.
    const bool corner=strip&&CoinNear(q.x1-q.x0,16)&&CoinNear(q.y1-q.y0,16)&&
        CoinNear(q.u0,.0625f,.002f)&&CoinNear(q.v0,.0625f,.002f)&&
        CoinNear(q.u1,.9375f,.002f)&&CoinNear(q.v1,.9375f,.002f)&&
        ((q.y0>=415&&q.y0<=429)||CoinNear(q.y0,403));
    const bool left=corner&&(CoinNear(q.x0,205)||CoinNear(q.x0,204));
    const bool right=corner&&(CoinNear(q.x0,579)||CoinNear(q.x0,548));
    const DWORD c=q.color&0x00ffffffu, gray=c&255u;
    const bool circle=strip&&coinPanelEdges==3&&CoinNear(q.x0,250.5f)&&CoinNear(q.x1,298.5f)&&
        q.y0>=444&&q.y0<=543&&CoinNear(q.y1-q.y0,48)&&gray>=0x30&&c==gray*0x010101u;
    const bool glyph=letter&&CoinNear(q.x1-q.x0,11)&&CoinNear(q.y1-q.y0,14)&&
        CoinNear(q.u0,120.0f/256,.0002f)&&CoinNear(q.v0,13.0f/64,.0002f)&&
        CoinNear(q.u1,131.0f/256,.0002f)&&CoinNear(q.v1,27.0f/64,.0002f);
    if(!left&&!right&&!circle&&!glyph)return false;
    IDirect3DBaseTexture9* prior=nullptr;
    if(FAILED(d->lpVtbl->GetTexture(d,0,&prior))||!prior)return false;
    const BadgeId id=DescribeBadge(prior,false);
    if((left||right)&&IdentityMatches(id,{16,16,0x59fdb2167dfe773cULL}))coinPanelEdges|=left?1u:2u;
    bool done=false;
    if(circle&&IdentityMatches(id,observedCircle)&&CoinArt(d)){
        coinCircle=true;out=D3D_OK;done=true; if(coinCircleWitness++<5)Log("Coin Toss witness circle y=%.2f rgba=%08lx edges=%u",q.y0,q.color,coinPanelEdges);if(!coinCircleReported){coinCircleReported=true;Log("Coin Toss: suppressed the gray choice marker using fixed panel geometry.");}
    }else if(glyph&&IdentityMatches(id,{256,64,0xdfcffc7b02a4ab59ULL})){
        if(coinGlyphWitness++<8)Log("Coin Toss witness glyph xy=%.2f %.2f rgba=%08lx",q.x0,q.y0,q.color); if((q.color&0xffffffu)==0){out=D3D_OK;done=true;}
        else if(gray>=0x80&&c==gray*0x010101u){
            BYTE replacement[6*32];memcpy(replacement,v,sizeof(replacement));
            for(UINT j=0;j<6;++j){
                BYTE* dst=replacement+j*32;
                float xy[2],uv[2];memcpy(xy,dst,8);memcpy(uv,dst+q.uv,8);
                const float cx=(q.x0+q.x1)*.5f,cy=(q.y0+q.y1)*.5f; xy[0]=cx+(xy[0]>cx?15.0f:-15.0f);
                xy[1]=cy+(xy[1]>cy?15.0f:-15.0f);
                uv[0]=uv[0]>(q.u0+q.u1)*.5f?1.0f:0.f;
                uv[1]=uv[1]>(q.v0+q.v1)*.5f?1.0f:0.f;
                const DWORD tint=q.color|0x00ffffffu;memcpy(dst,xy,8);memcpy(dst+q.uv,uv,8);memcpy(dst+q.colorOffset,&tint,4);
            }
            if(auto* t=CoinArt(d)){
                if(SUCCEEDED(originalSet(d,0,reinterpret_cast<IDirect3DBaseTexture9*>(t)))){
                    out=realDPUP(d,p,n,replacement,stride);originalSet(d,0,prior);done=true;
                    if(!coinReported){coinReported=true;Log("Coin Toss: drew the scoped controller A badge.");}
                }
            }
        }
    }
    prior->lpVtbl->Release(prior);
    return done;
}

#include "../../Artwork/Font/Source/UiFontTrial.h"
#include "../../Artwork/UI/Buttons/Source/FlyoutHoverDraw.h"
HRESULT STDMETHODCALLTYPE OnDPUP(IDirect3DDevice9* d,D3DPRIMITIVETYPE p,UINT count,const void* v,UINT stride){
    alignas(4) uint8_t moved[128]{};if(FlyoutHoverDraw::Apply(d,p,count,v,stride,reinterpret_cast<uintptr_t>(_ReturnAddress()),moved))v=moved;
    if(UiFontTrial::cloneDraw){
        UiFontTrial::DrawScope font(d,p,count,stride,v,_ReturnAddress(),false);
        if(!font.bound){++UiFontTrial::cloneFailure;return D3D_OK;}
        const HRESULT result=realDPUP(d,p,count,v,stride);if(SUCCEEDED(result))++UiFontTrial::cloneSuccess;else ++UiFontTrial::cloneFailure;return result;
    }
    HeaderCircleArt::DrawScope matte(d,p,count,stride,reinterpret_cast<uintptr_t>(_ReturnAddress()));if(matte.bound){const auto hr=realDPUP(d,p,count,v,stride);matte.DrawResult(hr);return hr;}
    HRESULT coinResult=D3D_OK;if(CoinTossDraw(d,p,count,v,stride,coinResult))return coinResult;TraceUp(d,3,p,count,v,VertexCount(p,count),stride);DrawScope scope(d,count==2&&(p==D3DPT_TRIANGLESTRIP||p==D3DPT_TRIANGLEFAN||p==D3DPT_TRIANGLELIST)?v:nullptr,stride,VertexCount(p,count));ButtonOnlyScope button(d,p,count,v,stride);ClubLogoFilter::DrawScope logoFilter(d);return realDPUP(d,p,count,v,stride);
}
HRESULT STDMETHODCALLTYPE OnDIPUP(IDirect3DDevice9* d,D3DPRIMITIVETYPE p,UINT m,UINT n,UINT count,const void* i,D3DFORMAT f,const void* v,UINT stride){
    TraceUp(d,4,p,count,v,n,stride);DrawScope scope(d,count==2&&m==0&&(p==D3DPT_TRIANGLESTRIP||p==D3DPT_TRIANGLEFAN||p==D3DPT_TRIANGLELIST)?v:nullptr,stride,n);ClubLogoFilter::DrawScope logoFilter(d);return realDIPUP(d,p,m,n,count,i,f,v,stride);
}
void Tick(IDirect3DDevice9* d){
    if(!enabled||d!=device||(renderThread&&renderThread!=GetCurrentThreadId()))return;
    coinPanelEdges=0;coinCircle=false;const bool pressed=developerPreview&&SameProcessWindow(GetForegroundWindow())&&(GetAsyncKeyState(VK_CONTROL)&0x8000)&&(GetAsyncKeyState(VK_F10)&0x8000);
    if(pressed&&!keyWasDown){
        if(wanted)RestoreHd();
        else{wanted=true;loadedStamp={};nextPoll=0;++badgeEpoch;captureCount=0;observedCount=0;PathsFromAtlas();}
    }
    keyWasDown=pressed;
    if(!wanted||GetTickCount64()<nextPoll)return;
    nextPoll=GetTickCount64()+350;
    BadgeId selected{};
    wchar_t marker[MAX_PATH]{};
    hideButtonCircles=bundledBadges;traceBadgeDraws=false;if(developerPreview&&wcscpy_s(marker,file)==0){
        wchar_t* slash=wcsrchr(marker,L'\\');
        if(slash&&wcscpy_s(slash+1,MAX_PATH-size_t(slash+1-marker),L"Badge-Draw-Trace.enabled")==0)
            traceBadgeDraws=GetFileAttributesW(marker)!=INVALID_FILE_ATTRIBUTES;
        if(slash&&wcscpy_s(slash+1,MAX_PATH-size_t(slash+1-marker),L"PlayCall-Selective-Badges.enabled")==0)
            hideButtonCircles=GetFileAttributesW(marker)!=INVALID_FILE_ATTRIBUTES;
    }
    if(selected.hash&&!TransparentBadge())selected={};
    const bool changed=(selected.hash!=badgeId.hash || selected.w!=badgeId.w || selected.h!=badgeId.h);
    const wchar_t* active=selected.hash?badgeArt:file;
    WIN32_FILE_ATTRIBUTE_DATA attr{};
    if(!GetFileAttributesExW(active,GetFileExInfoStandard,&attr)||
       (!changed&&CompareFileTime(&loadedStamp,&attr.ftLastWriteTime)==0))return;
    loadedStamp=attr.ftLastWriteTime;
    ReloadHd(active,selected);
}
}
