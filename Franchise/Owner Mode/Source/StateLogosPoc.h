
#pragma once
// Opt-in owner screens experiment, never part of installer payload.
namespace OwnerStateLogos {
struct Row { char state[16]; DWORD count; DWORD bgra[128*32]; };
static_assert(sizeof(Row)==16404);
Row rows[32]{};
unsigned rowCount=0;
bool tried=false,ready=false;
LONG clipFrame=-1,lastDraw=-1,cityFrame=-1;
int selected[2]={-1,-1};
IDirect3DDevice9* device=nullptr;
IDirect3DTexture9* textures[32]{};
constexpr UINT titleW=128,titleH=24;
IDirect3DSurface9* titleTarget=nullptr;
BYTE cityTitle[titleW*titleH]{};
unsigned cityLight=255;
bool cityVisible=false,cityTitleKnown=false;
LONG nextTitleCheck=-1;
using CountQuery=int(__cdecl*)(int,const char*,int*,const char*,int,int);
using Format=int(__cdecl*)(char*,const char*,...);
CountQuery countQuery=nullptr;
Format format=nullptr;
void Release(){
    for(auto*& t:textures)if(t){t->lpVtbl->Release(t);t=nullptr;}
    if(titleTarget){titleTarget->lpVtbl->Release(titleTarget);titleTarget=nullptr;}
    cityVisible=cityTitleKnown=false;nextTitleCheck=-1;
    device=nullptr;clipFrame=lastDraw=cityFrame=-1;
}
IDirect3DTexture9* Texture(IDirect3DDevice9* d,int idx){
    if(!d||idx<0)return nullptr;
    if(device!=d){Release();device=d;}
    auto& t=textures[idx];
    if(t)return t;
    if(FAILED(d->lpVtbl->CreateTexture(d,128,32,1,0,D3DFMT_A8R8G8B8,D3DPOOL_MANAGED,&t,nullptr)))return nullptr;
    D3DLOCKED_RECT bits{};
    if(FAILED(t->lpVtbl->LockRect(t,0,&bits,nullptr,0))){t->lpVtbl->Release(t);t=nullptr;return nullptr;}
    for(unsigned y=0;y<32;++y)memcpy(static_cast<BYTE*>(bits.pBits)+y*bits.Pitch,rows[idx].bgra+y*128,512);
    t->lpVtbl->UnlockRect(t,0);
    return t;
}
int Query(int screen,int ctx,const char* sql,int* out,const char* state,int enabled,int typ){
    const int rc=countQuery(ctx,sql,out,state,enabled,typ);
    selected[screen]=-1;
    if(rc||!state||!out||*out<1||*out>4)return rc;
    const auto n=strnlen_s(state,16);
    if(!n||n>=16)return rc;
    for(unsigned i=0;i<rowCount;++i)
        if(rows[i].count==static_cast<DWORD>(*out)&&strcmp(rows[i].state,state)==0){
            selected[screen]=static_cast<int>(i);break;
        }
    return rc;
}
int __cdecl Relocate(int c,const char* q,int* n,const char* s,int e,int t){return Query(0,c,q,n,s,e,t);}
int __cdecl City(int c,const char* q,int* n,const char* s,int e,int t){return Query(1,c,q,n,s,e,t);}
int Text(int screen,char* out,const char* fmt,int count){
    const int k=selected[screen];
    if(k<0 || rows[k].count!=static_cast<DWORD>(count) || !Texture(presentDevice,k))
        return format(out,fmt,count);
    if(screen==1)cityFrame=presents;
    // Keep the native widget populated so its layout remains unchanged.
    return format(out,"%s"," ");
}
int __cdecl RelocateText(char* s,const char* f,int n){return Text(0,s,f,n);}
int __cdecl CityText(char* s,const char* f,int n){return Text(1,s,f,n);}
struct Patch { DWORD rva,target; ULONG_PTR hook; };
void TryInstall(){
    if(tried)return;
    OwnerBundle::Load();
    unsigned count=0;
    bool ok=false;
    if(OwnerBundle::state==OwnerBundle::State::Loaded){
        const auto section=OwnerBundle::logos;
        if(section.size>=8&&NextBundle::Word(section.data)==0x324c534f){
            count=NextBundle::Word(section.data+4);
            ok=count>0&&count<=_countof(rows)&&section.size==8+sizeof(Row)*count;
            if(ok)memcpy(rows,section.data+8,sizeof(Row)*count);
        }
    }else if(OwnerBundle::state==OwnerBundle::State::Absent){
        wchar_t path[MAX_PATH]{};
        if(OwnerBundle::RootFile(L"OwnerStateLogos.poc",path)){
            FILE* f=nullptr;
            if(!_wfopen_s(&f,path,L"rb")&&f){
                unsigned magic=0;
                ok=fread(&magic,4,1,f)==1&&magic==0x324c534f&&fread(&count,4,1,f)==1&&
                   count>0&&count<=_countof(rows)&&fread(rows,sizeof(Row),count,f)==count&&fgetc(f)==EOF;
                fclose(f);
            }
        }
    }
    if(!ok){tried=true;return;}
    for(unsigned i=0;i<count;++i)if(!memchr(rows[i].state,0,16)||rows[i].count<1||rows[i].count>4){tried=true;return;}
    auto base=reinterpret_cast<BYTE*>(GetModuleHandleW(nullptr));
    const auto dos=reinterpret_cast<const IMAGE_DOS_HEADER*>(base);
    if(!base||dos->e_magic!=IMAGE_DOS_SIGNATURE){tried=true;return;}
    const auto pe=reinterpret_cast<const IMAGE_NT_HEADERS32*>(base+dos->e_lfanew);
    if(pe->OptionalHeader.SizeOfImage<=0x3fe1a4){tried=true;return;}
    const Patch patches[]={
        {0x279a72,0x2b5eb0,reinterpret_cast<ULONG_PTR>(&Relocate)},
        {0x279a88,0x3fe1a4,reinterpret_cast<ULONG_PTR>(&RelocateText)},
        {0x145c95,0x2b5eb0,reinterpret_cast<ULONG_PTR>(&City)},
        {0x145ca9,0x3fe1a4,reinterpret_cast<ULONG_PTR>(&CityText)}
    };
    DWORD old[4]{};
    for(const auto& p:patches){
        const auto s=base+p.rva;
        DWORD r=0;memcpy(&r,s+1,4);
        if(s[0]!=0xe8||p.rva+5+r!=p.target)return;
    }
    tried=true;
    unsigned unlocked=0;
    for(const auto& p:patches){
        if(!VirtualProtect(base+p.rva,5,PAGE_EXECUTE_READWRITE,&old[unlocked]))break;
        ++unlocked;
    }
    if(unlocked==_countof(patches)){
        countQuery=reinterpret_cast<CountQuery>(base+0x2b5eb0);
        format=reinterpret_cast<Format>(base+0x3fe1a4);
        rowCount=count;
        for(const auto& p:patches){
            auto s=base+p.rva;
            DWORD rel=static_cast<DWORD>(p.hook-reinterpret_cast<ULONG_PTR>(s+5));
            memcpy(s+1,&rel,4);
            FlushInstructionCache(GetCurrentProcess(),s,5);
        }
        ready=true;
        Log("Owner State Logos POC v2: both counters active (%u states)",rowCount);
    }
    while(unlocked){
        --unlocked;DWORD ignored=0;
        VirtualProtect(base+patches[unlocked].rva,5,old[unlocked],&ignored);
    }
}
void SetClip(const RECT* r){
    if(ready&&r->left==351&&r->top==102&&r->right==761&&r->bottom==333)clipFrame=presents;
}
constexpr unsigned MatchLight(unsigned current,unsigned normal){
    if(!normal||current>=normal)return 255;
    const unsigned scaled=(current*255+normal/2)/normal;
    return scaled>=248?255:scaled;
}
static_assert(MatchLight(127,255)==127 && MatchLight(254,255)==255 && MatchLight(240,240)==255);
bool ReadTitle(IDirect3DDevice9* d,BYTE* mask){
    auto v=d->lpVtbl;
    IDirect3DSurface9* back=nullptr;
    if(FAILED(v->GetBackBuffer(d,0,0,D3DBACKBUFFER_TYPE_MONO,&back))||!back)return false;
    D3DSURFACE_DESC desc{};
    bool ok=SUCCEEDED(back->lpVtbl->GetDesc(back,&desc)) &&
        (desc.Format==D3DFMT_X8R8G8B8||desc.Format==D3DFMT_A8R8G8B8);
    if(ok&&!titleTarget)ok=SUCCEEDED(v->CreateRenderTarget(d,titleW,titleH,desc.Format,
        D3DMULTISAMPLE_NONE,0,TRUE,&titleTarget,nullptr));
    // Sample just the page-specific CITY INFO title, not the shared OWNER MENU prefix.
    const RECT src={MulDiv(236,desc.Width,1000),MulDiv(89,desc.Height,1000),
        MulDiv(370,desc.Width,1000),MulDiv(124,desc.Height,1000)};
    if(ok)ok=SUCCEEDED(realStretch(d,back,&src,titleTarget,nullptr,D3DTEXF_LINEAR));
    back->lpVtbl->Release(back);
    if(!ok)return false;
    D3DLOCKED_RECT bits{};
    if(FAILED(titleTarget->lpVtbl->LockRect(titleTarget,&bits,nullptr,D3DLOCK_READONLY)))return false;
    // Store brightness, not a fixed-threshold mask: the Quit dialog dims this title.
    for(UINT y=0;y<titleH;++y){
        const DWORD* row=reinterpret_cast<const DWORD*>(static_cast<const BYTE*>(bits.pBits)+y*bits.Pitch);
        for(UINT x=0;x<titleW;++x){
            const DWORD c=row[x];
            const DWORD b=c&255,g=(c>>8)&255,r=(c>>16)&255;
            const DWORD bg=b<g?b:g;
            mask[y*titleW+x]=static_cast<BYTE>(bg<r?bg:r);

        }
    }
    titleTarget->lpVtbl->UnlockRect(titleTarget);
    return true;
}
void Draw(IDirect3DDevice9* d){
    if(!ready||lastDraw==presents||d!=presentDevice)return;
    int screen=-1;
    if(clipFrame==presents){
        screen=0;
        cityVisible=false;
    }else if(selected[1]>=0){
        if(!cityTitleKnown&&cityFrame==presents){
            BYTE sample[titleW*titleH]{};
            if(ReadTitle(d,sample)){
                unsigned ink=0;
                for(unsigned k=0;k<_countof(sample);++k){
                    cityTitle[k]=sample[k]>150?sample[k]:0;
                    ink+=cityTitle[k]!=0;
                }
                cityTitleKnown=ink>=35;
                cityVisible=cityTitleKnown;
                cityLight=255;
                nextTitleCheck=presents+2;
            }
        }else if(cityTitleKnown&&nextTitleCheck<=presents){
            BYTE current[titleW*titleH]{};
            bool matches=false;
            if(ReadTitle(d,current)){
                // Test the same pixel shape at different brightness levels.
                // This keeps the logos on City Information behind the dimmed Quit prompt,
                // but not on another menu that merely shares the Owner Menu heading.
                for(unsigned threshold=150;threshold>=30;threshold-=10){
                    unsigned hits=0,total=0,litNow=0,litBefore=0;
                    for(unsigned k=0;k<_countof(current);++k){
                        const bool ink=current[k]>threshold;
                        if(cityTitle[k]&&ink){++hits;litBefore+=cityTitle[k];litNow+=current[k];}
                        total+=cityTitle[k]||ink;
                    }
                    if(total&&hits*100>=total*78){cityLight=MatchLight(litNow,litBefore);matches=true;break;}
                }
            }
            if(matches!=cityVisible)
                Log(matches?"Owner State Logos: City Information visible again":"Owner State Logos: City Information hidden");
            cityVisible=matches;
            nextTitleCheck=presents+(matches?2:10);
        }
        if(cityVisible||(cityFrame==presents&&!cityTitleKnown))screen=1;
    }
    if(screen<0||selected[screen]<0)return;
    lastDraw=presents;
    const auto idx=selected[screen];
    const auto t=Texture(d,idx);
    if(!t)return;
    auto v=d->lpVtbl;
    IDirect3DSurface9 *back=nullptr,*rt=nullptr;
    if(FAILED(v->GetBackBuffer(d,0,0,D3DBACKBUFFER_TYPE_MONO,&back))||!back)return;
    const bool main=SUCCEEDED(v->GetRenderTarget(d,0,&rt))&&rt==back;
    const auto dim=ReadSize(back);
    if(rt)rt->lpVtbl->Release(rt);
    back->lpVtbl->Release(back);
    if(!main||!dim.w||!dim.h)return;
    IDirect3DStateBlock9* saved=nullptr;
    if(FAILED(v->CreateStateBlock(d,D3DSBT_ALL,&saved))||!saved)return;
    if(FAILED(saved->lpVtbl->Capture(saved))||FAILED(v->BeginScene(d))){saved->lpVtbl->Release(saved);return;}
    D3DVIEWPORT9 viewport={0,0,dim.w,dim.h,0.f,1.f};
    realViewport(d,&viewport);
    v->SetVertexShader(d,nullptr);v->SetPixelShader(d,nullptr);
    v->SetFVF(d,D3DFVF_XYZRHW|D3DFVF_TEX1);
    const auto state=[&](D3DRENDERSTATETYPE s,DWORD n){realState(d,s,n);};
    state(D3DRS_ZENABLE,FALSE);state(D3DRS_ZWRITEENABLE,FALSE);
    state(D3DRS_CULLMODE,D3DCULL_NONE);state(D3DRS_ALPHATESTENABLE,FALSE);
    state(D3DRS_SCISSORTESTENABLE,FALSE);state(D3DRS_STENCILENABLE,FALSE);
    state(D3DRS_FOGENABLE,FALSE);state(D3DRS_COLORWRITEENABLE,15);
    state(D3DRS_SRGBWRITEENABLE,FALSE);state(D3DRS_SEPARATEALPHABLENDENABLE,FALSE);
    state(D3DRS_ALPHABLENDENABLE,TRUE);state(D3DRS_BLENDOP,D3DBLENDOP_ADD);
    state(D3DRS_SRCBLEND,D3DBLEND_SRCALPHA);state(D3DRS_DESTBLEND,D3DBLEND_INVSRCALPHA);
    // The stock menu fades toward black. Multiply logo RGB, not alpha,
    // so the original silhouettes and edge transparency stay intact.
    const DWORD light=screen==1?cityLight:255;
    state(D3DRS_TEXTUREFACTOR,D3DCOLOR_XRGB(light,light,light));
    v->SetTextureStageState(d,0,D3DTSS_COLOROP,D3DTOP_MODULATE);
    v->SetTextureStageState(d,0,D3DTSS_COLORARG2,D3DTA_TFACTOR);
    v->SetTextureStageState(d,0,D3DTSS_COLORARG1,D3DTA_TEXTURE);
    v->SetTextureStageState(d,0,D3DTSS_ALPHAOP,D3DTOP_SELECTARG1);
    v->SetTextureStageState(d,0,D3DTSS_ALPHAARG1,D3DTA_TEXTURE);
    v->SetTextureStageState(d,0,D3DTSS_TEXCOORDINDEX,0);
    v->SetTextureStageState(d,0,D3DTSS_TEXTURETRANSFORMFLAGS,D3DTTFF_DISABLE);
    v->SetTextureStageState(d,1,D3DTSS_COLOROP,D3DTOP_DISABLE);
    v->SetTextureStageState(d,1,D3DTSS_ALPHAOP,D3DTOP_DISABLE);
    v->SetSamplerState(d,0,D3DSAMP_MINFILTER,D3DTEXF_LINEAR);
    v->SetSamplerState(d,0,D3DSAMP_MAGFILTER,D3DTEXF_LINEAR);
    v->SetSamplerState(d,0,D3DSAMP_MIPFILTER,D3DTEXF_NONE);
    v->SetSamplerState(d,0,D3DSAMP_SRGBTEXTURE,FALSE);
    v->SetSamplerState(d,0,D3DSAMP_ADDRESSU,D3DTADDRESS_CLAMP);
    v->SetSamplerState(d,0,D3DSAMP_ADDRESSV,D3DTADDRESS_CLAMP);
    TextureLab::originalSet(d,0,reinterpret_cast<IDirect3DBaseTexture9*>(t));
    const float x=static_cast<float>(dim.w)*(screen==0?.230f:.382f)-.5f;
    // Keep the original vertical midpoint while the icon cell grows.
    const float y=static_cast<float>(dim.h)*(screen==0?.3486f:.7826f)-.5f;
    const float side=static_cast<float>(dim.h)*.0408f;
    const float u=static_cast<float>(rows[idx].count)/4.f,right=x+side*static_cast<float>(rows[idx].count);
    struct Vertex{float x,y,z,rhw,u,v;};
    const Vertex pts[]={{x,y,0,1,0,0},{right,y,0,1,u,0},{x,y+side,0,1,0,1},{right,y+side,0,1,u,1}};
    const HRESULT hr=TextureLab::realDPUP(d,D3DPT_TRIANGLESTRIP,2,pts,sizeof(Vertex));
    v->EndScene(d);
    saved->lpVtbl->Apply(saved);saved->lpVtbl->Release(saved);
    static unsigned lastLight=255;
    if(screen==1&&lastLight!=light){Log("Owner State Logos: City Information brightness %u/255",light);lastLight=light;}
    static int last[2]={-2,-2};
    if(last[screen]!=idx){Log("Owner State Logos POC v2: screen=%d %s draw=0x%08lx",screen,rows[idx].state,hr);last[screen]=idx;}
}
}
