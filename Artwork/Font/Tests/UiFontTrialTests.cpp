#define WIN32_LEAN_AND_MEAN
#define CINTERFACE
#define NOMINMAX
#include <Windows.h>
#include <TlHelp32.h>
#include <d3d9.h>
#include <detours.h>
#include <intrin.h>
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>

namespace Fixture {
IDirect3DDevice9* device=nullptr;
DWORD renderThread=0;
unsigned failLock=0,failSet=0,creates=0,capWidth=2048,capHeight=1024,vtxQueries=0;
IDirect3DBaseTexture9* active=nullptr;
void Log(const char*,...) {}
UINT PixelSize(D3DFORMAT f){return f==D3DFMT_A8R8G8B8?4:0;}
DWORD ReadTexel(const BYTE* p,UINT x,D3DFORMAT){DWORD n=0;std::memcpy(&n,p+x*4,4);return n;}
void Release(IDirect3DTexture9*& t){if(t){t->lpVtbl->Release(t);t=nullptr;}}
bool BadgeTexCoordOffset(IDirect3DDevice9*,UINT& offset){++vtxQueries;offset=24;return true;}
struct Stock {
    IDirect3DTexture9 texture{};
    unsigned w,h,refs=1;
    std::vector<DWORD> buffer;
    std::vector<BYTE> privateData;
};
Stock* Subject(IDirect3DTexture9* d){return reinterpret_cast<Stock*>(d);}
D3DRESOURCETYPE STDMETHODCALLTYPE Type(IDirect3DTexture9*){return D3DRTYPE_TEXTURE;}
DWORD STDMETHODCALLTYPE Levels(IDirect3DTexture9*){return 1;}
ULONG STDMETHODCALLTYPE AddRef(IDirect3DTexture9* t){return ++Subject(t)->refs;}
ULONG STDMETHODCALLTYPE ReleaseStock(IDirect3DTexture9* t){
    auto* obj=Subject(t);const auto n=--obj->refs;
    if(!n)delete obj;
    return n;
}
HRESULT STDMETHODCALLTYPE Desc(IDirect3DTexture9* t,UINT level,D3DSURFACE_DESC* d){
    if(level||!d)return D3DERR_INVALIDCALL;
    d->Format=D3DFMT_A8R8G8B8;d->Width=Subject(t)->w;d->Height=Subject(t)->h;return D3D_OK;
}
HRESULT STDMETHODCALLTYPE Map(IDirect3DTexture9* t,UINT level,D3DLOCKED_RECT* r,const RECT*,DWORD){
    if(level||!r||failLock)return D3DERR_INVALIDCALL;
    r->Pitch=Subject(t)->w*4;r->pBits=Subject(t)->buffer.data();return D3D_OK;
}
HRESULT STDMETHODCALLTYPE Unmap(IDirect3DTexture9*,UINT){return D3D_OK;}
HRESULT STDMETHODCALLTYPE GetPrivate(IDirect3DTexture9* t,REFGUID,void* out,DWORD* n){
    auto& buffer=Subject(t)->privateData;
    if(buffer.empty()||*n<buffer.size())return D3DERR_NOTFOUND;
    std::memcpy(out,buffer.data(),buffer.size());*n=DWORD(buffer.size());return D3D_OK;
}
HRESULT STDMETHODCALLTYPE PutPrivate(IDirect3DTexture9* t,REFGUID,const void* in,DWORD n,DWORD){
    auto& buffer=Subject(t)->privateData;
    const auto* data=static_cast<const BYTE*>(in);buffer.assign(data,data+n);return D3D_OK;
}
IDirect3DTexture9Vtbl vtable{};
IDirect3DTexture9* Make(unsigned w,unsigned h){
    auto t=new Stock();t->w=w;t->h=h;t->buffer.resize(w*h);t->texture.lpVtbl=&vtable;
    return &t->texture;
}
HRESULT STDMETHODCALLTYPE Create(IDirect3DDevice9*,UINT w,UINT h,UINT levels,DWORD usage,D3DFORMAT f,D3DPOOL pool,IDirect3DTexture9** out,HANDLE* sharing){
    assert(levels==1&&!usage&&f==D3DFMT_A8R8G8B8&&pool==D3DPOOL_MANAGED&&!sharing&&w<=capWidth&&h<=capHeight);
    ++creates;*out=Make(w,h);return D3D_OK;
}
HRESULT STDMETHODCALLTYPE Caps(IDirect3DDevice9*,D3DCAPS9* c){
    c->MaxTextureWidth=capWidth;c->MaxTextureHeight=capHeight;c->MaxTextureAspectRatio=16;
    return D3D_OK;
}
HRESULT STDMETHODCALLTYPE GetTexture(IDirect3DDevice9*,DWORD stage,IDirect3DBaseTexture9** out){
    if(!out||stage)return D3DERR_INVALIDCALL;
    *out=active;if(active)active->lpVtbl->AddRef(active);return D3D_OK;
}
HRESULT STDMETHODCALLTYPE SetTexture(IDirect3DDevice9*,DWORD stage,IDirect3DBaseTexture9* in){
    if(failSet||stage)return D3DERR_INVALIDCALL;
    active=in;return D3D_OK;
}
decltype(IDirect3DDevice9Vtbl::SetTexture) originalSet=SetTexture;
#include "UiFontTrial.h"
#include "LiveWidgets.generated.h"

struct VmFixture {
    alignas(4) BYTE ctx[0xcc+224*20]{};
    std::vector<unsigned> scene;
    UiFontRoutes::Rule rule{};
    uintptr_t base=0,widget=0,desc=0,text=0;
    static void U(uintptr_t p,unsigned n){*reinterpret_cast<unsigned*>(p)=n;}
    static void H(uintptr_t p,unsigned short n){*reinterpret_cast<unsigned short*>(p)=n;}
    void Init(unsigned g,unsigned m,unsigned strike){
        rule=UiFontRoutes::Get(g,m);assert(rule.size);
        scene.assign((rule.size+3)/4,0);
        base=reinterpret_cast<uintptr_t>(scene.data());
        widget=base+48+rule.objects*20;
        desc=base+rule.descriptorOffset;
        text=desc+12*rule.descriptors;
        U(base,rule.objects);U(base+4,base+48);U(base+8,rule.descriptors);U(base+12,desc);
        U(desc,1);U(desc+4,1);U(desc+8,text);
        U(widget,unsigned(1u<<24)|strike<<16);U(widget+0x20,desc);
        U(text,0x41);
        const auto c=reinterpret_cast<uintptr_t>(ctx);
        const auto row=c+0xcc;
        U(c,0x5549535f);U(c+0x40,224);U(c+0x44,1);U(c+0x48,row);
        H(row+4,static_cast<unsigned short>(g));H(row+6,static_cast<unsigned short>(m));U(row+0x10,base);
    }
};
void TestScope(){
    uintptr_t contextPointers[4]{};
    const uintptr_t globals[4]={reinterpret_cast<uintptr_t>(&contextPointers[0]),reinterpret_cast<uintptr_t>(&contextPointers[1]),reinterpret_cast<uintptr_t>(&contextPointers[2]),reinterpret_cast<uintptr_t>(&contextPointers[3])};
    VmFixture vm;
    unsigned total=0,accepted=0,denied=0;
    for(unsigned g=0;g<26;++g)for(unsigned m=0;m<84;++m){
        const auto r=UiFontRoutes::Get(g,m);
        if(!r.size)continue;
        vm.Init(g,m,11);
        if(!UiFontPolicy::Text(vm.rule,unsigned(vm.text-vm.base),1)||
           !UiFontPolicy::Region(r,unsigned(vm.widget-vm.base),unsigned(vm.desc-vm.base)))continue;
        contextPointers[0]=reinterpret_cast<uintptr_t>(vm.ctx);
        contextPointers[1]=reinterpret_cast<uintptr_t>(vm.ctx);
        bool aliases=true;
        assert(UiFontTrial::ExactScope(reinterpret_cast<void*>(vm.widget),aliases,globals)==(r.allow?11:-1));
        ++total;if(r.allow)++accepted;else ++denied;
        if(!r.allow)continue;
        auto* ob=reinterpret_cast<BYTE*>(vm.widget);
        for(unsigned strike=0;strike<19;++strike){
            ob[2]=static_cast<BYTE>(strike);
            assert(UiFontTrial::ExactScope(ob,aliases,globals)==int(strike));
            ob[3]=2;
            assert(UiFontTrial::ExactScope(ob,aliases,globals)==-1);
            ob[3]=1;
        }
        VmFixture::U(vm.widget+0x20,vm.desc+1);
        assert(UiFontTrial::ExactScope(ob,aliases,globals)==-1);
        VmFixture::U(vm.widget+0x20,vm.desc);
        VmFixture::U(vm.desc+8,0);
        assert(UiFontTrial::ExactScope(ob,aliases,globals)==-1);
        VmFixture::U(vm.desc+8,vm.text);
        unsigned dynamicText[4]={0x41424344,0,0,0}; unsigned dynamicDesc[3]={1,4,reinterpret_cast<unsigned>(dynamicText)}; VmFixture::U(vm.widget+0x20,reinterpret_cast<unsigned>(dynamicDesc)); assert(UiFontTrial::ExactScope(ob,aliases,globals)==18); VmFixture::U(vm.widget+0x20,vm.desc);
        VmFixture::U(vm.base+4,0x30); VmFixture::U(reinterpret_cast<unsigned>(vm.ctx)+0x40,1); assert(UiFontTrial::ExactScope(ob,aliases,globals)==18);
        ob[2]=15;
        assert(UiFontTrial::ExactScope(ob,aliases,globals)==15&&!aliases);
        VmFixture::U(vm.text,0xa1);
        assert(UiFontTrial::ExactScope(ob,aliases,globals)==15&&aliases);
        VmFixture::U(vm.desc+4,4); VmFixture::U(vm.text,0x00a10041); assert(UiFontTrial::ExactScope(ob,aliases,globals)==15&&!aliases);
    }
    assert(accepted>=300&&denied>=60);
    contextPointers[0]=0x1000;
    contextPointers[1]=0;
    bool aliases=true;
    assert(UiFontTrial::ExactScope(reinterpret_cast<void*>(vm.widget),aliases,globals)==-1);
    std::printf("PASS %u synthetic VM scene shapes, %u permitted/%u denied, 19 members each and malformed inputs\n",total,accepted,denied);
}
void TestLiveClone(){
    VmFixture vm;vm.Init(16,7,11);
    uintptr_t ctx[4]={reinterpret_cast<uintptr_t>(vm.ctx),0,0,0};
    const uintptr_t globals[4]={reinterpret_cast<uintptr_t>(&ctx[0]),reinterpret_cast<uintptr_t>(&ctx[1]),reinterpret_cast<uintptr_t>(&ctx[2]),reinterpret_cast<uintptr_t>(&ctx[3])};
    vm.scene.assign((759923+3)/4,0);const auto base=reinterpret_cast<uintptr_t>(vm.scene.data());
    VmFixture::U(reinterpret_cast<uintptr_t>(vm.ctx)+0xcc+0x10,base);
    VmFixture::U(base,1421);VmFixture::U(base+4,base+0xafd00);VmFixture::U(base+8,779);VmFixture::U(base+12,base+0xb6e00);VmFixture::U(base+16,190);VmFixture::U(base+20,base+0xb92fc);
    unsigned tested=0;
    for(const auto& v:LiveWidgets::Records){
        unsigned text=v.alias?0xa1:0x41;
        auto w=base+v.widget,d=base+v.descriptor;
        VmFixture::U(w,(1u<<24)|(v.strike<<16));VmFixture::U(w+32,d);
        VmFixture::U(d,1);VmFixture::U(d+4,1);VmFixture::U(d+8,reinterpret_cast<uintptr_t>(&text));
        bool aliases=true;
        assert(UiFontTrial::ExactScope(reinterpret_cast<void*>(w),aliases,globals)==int(v.strike));
        if(v.strike==11||v.strike==12||v.strike==15)assert(aliases==v.alias);
        for(const unsigned off:{0u,4u,8u,12u,16u,20u}){
            const auto old=*reinterpret_cast<const unsigned*>(base+off);VmFixture::U(base+off,old+1);
            assert(UiFontTrial::ExactScope(reinterpret_cast<void*>(w),aliases,globals)==-1);VmFixture::U(base+off,old);
        }
        auto row=reinterpret_cast<uintptr_t>(vm.ctx)+0xcc;
        VmFixture::H(row+4,7);VmFixture::H(row+6,14);assert(UiFontTrial::ExactScope(reinterpret_cast<void*>(w),aliases,globals)==-1);
        VmFixture::H(row+4,16);VmFixture::H(row+6,7);++tested;
    }
    assert(tested==298);std::printf("PASS %u LIVE-observed 16/7 clone text widgets; exact expanded shape only; reject every corrupted field and route\n",tested);
}
IDirect3DTexture9* Font(unsigned i,bool flip,DWORD rgb){
    const auto& a=UiFontData::Faces[i];auto* stock=Make(a.w,a.h);
    auto& b=Subject(stock)->buffer;
    for(unsigned y=0;y<a.h;++y)for(unsigned x=0;x<a.w;++x)
        b[y*a.w+x]=(UiFontData::Native(a,(flip?a.h-1-y:y)*a.w+x)*17u<<24)|rgb;
    return stock;
}
// Independently replay native glyph lookup/advance and kerning semantics using actual
// generated tables, preserving native header, glyph IDs and all stock bytes.
int Advance(const UiFontTrial::NativeFont& f,unsigned code){
    const auto* h=reinterpret_cast<const BYTE*>(f.words[1]);const auto* g=reinterpret_cast<const BYTE*>(f.words[2]);
    unsigned short n=0;memcpy(&n,h+10,2);for(unsigned i=0;i<n;++i){unsigned short c=0;memcpy(&c,g+12*i,2);if(c==code)return static_cast<signed char>(g[12*i+8]);}return 0;
}
int __cdecl MockChar(void* f,unsigned c){return Advance(*static_cast<const UiFontTrial::NativeFont*>(f),c);}
int __cdecl MockWidth(void* f,const char* t,unsigned flags){
    const auto& c=*static_cast<const UiFontTrial::NativeFont*>(f);const auto* k=reinterpret_cast<const BYTE*>(c.words[3]);unsigned n=0;if(k)memcpy(&n,k,4);
    int w=0,best=0,previous=-1;while(*t){const unsigned code=static_cast<unsigned char>(*t++);if(code==10){best=std::max(best,w);w=0;previous=-1;continue;}
        if(previous>=0&&!(flags&4)&&k)for(unsigned i=0;i<n;++i){unsigned short a=0,b=0;memcpy(&a,k+4+8*i,2);memcpy(&b,k+6+8*i,2);if(unsigned(previous)==a&&code==b){w+=static_cast<signed char>(k[8+8*i]);break;}}
        w+=MockChar(f,code);previous=int(code);
    }return std::max(best,w);
}
unsigned mockFailMode=0,mockStockCalls=0;int __cdecl MockRender(void* f,const char*,unsigned,float,const void*){if(f==UiFontTrial::checkedSource){++mockStockCalls;return 0;}const auto& c=*static_cast<const UiFontTrial::NativeFont*>(f);if(UiFontTrial::fixedEditScope){const auto& n=*static_cast<const UiFontTrial::NativeFont*>(UiFontTrial::checkedSource);assert(c.words[2]==reinterpret_cast<unsigned>(EditableFontData::Glyphs)&&c.words[3]==n.words[3]);for(unsigned j=0;j<12;++j)if(j!=2&&j!=9&&j!=10)assert(c.words[j]==n.words[j]);++UiFontTrial::cloneSuccess;return 0;}const auto& a=SuppliedFontData::Faces[UiFontTrial::checkedStrike];assert(c.words[2]==reinterpret_cast<unsigned>(SuppliedFontData::Glyphs+a.glyphOffset));assert(c.words[3]==(a.kernBytes?reinterpret_cast<unsigned>(SuppliedFontData::Kerns+a.kernOffset):0));if(mockFailMode)++UiFontTrial::cloneFailure;if(mockFailMode!=1)++UiFontTrial::cloneSuccess;return 0;}
void TestMetrics(){
    UiFontTrial::charStock=MockChar;UiFontTrial::widthStock=MockWidth;UiFontTrial::renderStock=MockRender;
    unsigned tested=0,changed=0;
    for(unsigned id=0;id<19;++id){
        const auto& a=SuppliedFontData::Faces[id];const unsigned n=a.glyphCount;
        std::vector<BYTE> raw(a.nativeExtent,0);memcpy(raw.data(),SuppliedFontData::NativeHeaders+32*id,32);memcpy(raw.data()+32,SuppliedFontData::NativeGlyphs+a.nativeGlyphOffset,n*12);
        if(a.nativeKern)memcpy(raw.data()+a.nativeKern,SuppliedFontData::NativeKerns+a.nativeKernOffset,a.nativeKernBytes);
        UiFontTrial::NativeFont f{};const auto base=reinterpret_cast<unsigned>(raw.data());f.words[1]=base;f.words[2]=base+32;f.words[3]=a.nativeKern?base+a.nativeKern:0;f.words[4]=base+a.nativeAtlas;
        assert(UiFontTrial::VerifyFont(&f,id));raw[32]^=1;assert(!UiFontTrial::VerifyFont(&f,id));raw[32]^=1;
        const auto copy=f;const auto rawCopy=raw;
        UiFontTrial::widgetStrike=int(id);UiFontTrial::metricScope=true;UiFontTrial::checkedSource=&f;UiFontTrial::checkedStrike=int(id);
        UiFontTrial::NativeFont clone{};assert(UiFontTrial::CloneFont(&f,id,clone,true));float u=0,v=0;memcpy(&u,&clone.words[9],4);memcpy(&v,&clone.words[10],4);assert(u==1.f/a.w&&v==1.f/a.h);
        for(unsigned i=0;i<n;++i){unsigned short code=0;memcpy(&code,raw.data()+32+i*12,2);const int actual=UiFontTrial::CharWidth(&f,code);assert(actual==Advance(clone,code));changed+=actual!=Advance(f,code);++tested;}
        const char* line="JACKSON Williams 99";assert(UiFontTrial::Width(&f,line,0)==MockWidth(&clone,line,0));assert(UiFontTrial::Width(&f,line,4)==MockWidth(&clone,line,4));assert(UiFontTrial::Width(&f,"Madden\nNFL",0)==MockWidth(&clone,"Madden\nNFL",0));assert(UiFontTrial::Render(&f,line,0,0,nullptr)==0);
        auto entry=reinterpret_cast<UiFontTrial::CharFn>(&UiFontTrial::CharWidthEntry);assert(entry(&f,65)==Advance(clone,65));
        if(id==11){mockFailMode=1;assert(UiFontTrial::Render(&f,line,0,0,nullptr)==0&&mockStockCalls==1&&UiFontTrial::stopped);UiFontTrial::stopped=0;mockFailMode=2;assert(UiFontTrial::Render(&f,line,0,0,nullptr)==0&&mockStockCalls==1&&UiFontTrial::stopped);UiFontTrial::stopped=0;mockFailMode=0;}

        UiFontTrial::metricScope=false;assert(!UiFontTrial::CloneFont(&f,id,clone,true));assert(UiFontTrial::Width(&f,line,0)==MockWidth(&f,line,0));assert(!memcmp(&f,&copy,sizeof f)&&raw==rawCopy);
    }
    assert(tested>=1500&&changed>100);std::printf("PASS %u native glyph IDs; %u changed advances; shared cloned width/render, stock restoration and exact source identity\n",tested,changed);
}
void TestEditableScopeAndMetrics(){
    uintptr_t contextPointers[4]{};
    const uintptr_t globals[4]={reinterpret_cast<uintptr_t>(&contextPointers[0]),reinterpret_cast<uintptr_t>(&contextPointers[1]),reinterpret_cast<uintptr_t>(&contextPointers[2]),reinterpret_cast<uintptr_t>(&contextPointers[3])};
    VmFixture vm;unsigned positive=0;
    for(const auto& r:EditableFontRoutes::Rules){
        vm.Init(r.group,r.member,13);assert(vm.rule.allow);contextPointers[0]=reinterpret_cast<uintptr_t>(vm.ctx);
        const auto widget=vm.base+r.offset;VmFixture::U(widget,(1u<<24)|(13u<<16));VmFixture::U(widget+32,vm.desc);
        bool alias=true,edit=false;assert(UiFontTrial::ExactScope(reinterpret_cast<void*>(widget),alias,globals,&edit)==13&&edit);
        VmFixture::U(widget,(1u<<24)|(12u<<16));edit=true;assert(UiFontTrial::ExactScope(reinterpret_cast<void*>(widget),alias,globals,&edit)==12&&!edit);
        const auto other=widget+4;VmFixture::U(other,(1u<<24)|(13u<<16));VmFixture::U(other+32,vm.desc);edit=true;
        assert(UiFontTrial::ExactScope(reinterpret_cast<void*>(other),alias,globals,&edit)==13&&!edit);
        ++positive;
    }
    assert(positive==130);assert(!EditableFontRoutes::Contains(11,74,0x2688)&&!EditableFontRoutes::Contains(11,76,0x154c));
    assert(EditableFontRoutes::Contains(16,7,503900)&&EditableFontRoutes::Contains(16,7,504092));
    const unsigned id=EditableFontData::Strike;assert(id==13);const auto& a=SuppliedFontData::Faces[id];
    std::vector<BYTE> raw(a.nativeExtent,0);memcpy(raw.data(),SuppliedFontData::NativeHeaders+32*id,32);memcpy(raw.data()+32,SuppliedFontData::NativeGlyphs+a.nativeGlyphOffset,a.glyphCount*12);
    if(a.nativeKern)memcpy(raw.data()+a.nativeKern,SuppliedFontData::NativeKerns+a.nativeKernOffset,a.nativeKernBytes);
    UiFontTrial::NativeFont f{};const auto base=reinterpret_cast<unsigned>(raw.data());f.words[1]=base;f.words[2]=base+32;f.words[3]=a.nativeKern?base+a.nativeKern:0;f.words[4]=base+a.nativeAtlas;
    const float u=1.f/UiFontData::Faces[id].w,v=1.f/UiFontData::Faces[id].h;memcpy(&f.words[9],&u,4);memcpy(&f.words[10],&v,4);assert(UiFontTrial::VerifyFont(&f,id));const auto before=f;const auto bytes=raw;
    UiFontTrial::widgetStrike=13;UiFontTrial::checkedSource=&f;UiFontTrial::checkedStrike=13;UiFontTrial::metricScope=true;UiFontTrial::fixedEditScope=true;
    UiFontTrial::NativeFont clone{},measure{};assert(UiFontTrial::CloneFont(&f,id,clone,true)&&UiFontTrial::CloneFont(&f,id,measure,false)&&!memcmp(&measure,&f,sizeof f));
    assert(clone.words[2]==reinterpret_cast<unsigned>(EditableFontData::Glyphs)&&clone.words[3]==f.words[3]);for(unsigned j=0;j<12;++j)if(j!=2&&j!=9&&j!=10)assert(clone.words[j]==f.words[j]);
    float cu=0,cv=0;memcpy(&cu,&clone.words[9],4);memcpy(&cv,&clone.words[10],4);assert(cu==1.f/EditableFontData::Width&&cv==1.f/EditableFontData::Height);
    unsigned pairCases=0;for(unsigned i=0;i<a.glyphCount;++i){const BYTE* x=raw.data()+32+i*12;const BYTE* xx=EditableFontData::Glyphs+i*12;assert(!memcmp(x,xx,2)&&x[8]==xx[8]&&x[11]==xx[11]);for(unsigned j=0;j<a.glyphCount;++j){const BYTE* y=raw.data()+32+j*12;const char line[]={char(x[0]),char(y[0]),0};assert(MockWidth(&clone,line,0)==MockWidth(&f,line,0)&&MockWidth(&clone,line,4)==MockWidth(&f,line,4));++pairCases;}}assert(pairCases==10201);
    const char* cases[]={"TestSim","franchise00","Wiiiiiii","Matthew Stafford","My Franchise 2026","fjdklffjk","ABCxyz123","", "A\nB"};
    unsigned prefixes=0;for(const char* text:cases){const auto n=strlen(text);for(size_t i=0;i<=n;++i){char prefix[128]{};memcpy(prefix,text,i);
        assert(UiFontTrial::Width(&f,prefix,0)==MockWidth(&f,prefix,0));assert(UiFontTrial::Width(&f,prefix,4)==MockWidth(&f,prefix,4));++prefixes;}}
    for(unsigned i=0;i<a.glyphCount;++i){unsigned short code=0;memcpy(&code,raw.data()+32+i*12,2);assert(UiFontTrial::CharWidth(&f,code)==MockChar(&f,code));}
    assert(UiFontTrial::Width(&f,"TestSim",4)==40&&UiFontTrial::Width(&f,"franchise00",4)==59);
    assert(UiFontTrial::Render(&f,"TestSim",0,0,nullptr)==0);
    {UiFontTrial::SavedMetricScope saved;UiFontTrial::fixedEditScope=false;}assert(UiFontTrial::fixedEditScope);
    UiFontTrial::fixedEditScope=false;assert(UiFontTrial::Width(&f,"TestSim",4)==45&&UiFontTrial::Width(&f,"franchise00",4)==64);assert(UiFontTrial::CloneFont(&f,id,clone,true)&&clone.words[2]!=f.words[2]);
    assert(!memcmp(&f,&before,sizeof f)&&raw==bytes);UiFontTrial::metricScope=false;UiFontTrial::checkedSource=nullptr;UiFontTrial::widgetStrike=-1;
    std::printf("PASS %u exact editable text widgets, adjacent/noneditable/denied rejected; %u prefix widths, all 101 advances and 10201 render pairs, native kerning/measurement exact; coherent rendered ink geometry; ordinary Sofia unchanged\n",positive,prefixes);
}
void TestEditableDraw(){
    capWidth=2048;capHeight=1024;IDirect3DDevice9Vtbl methods{};methods.CreateTexture=Create;methods.GetDeviceCaps=Caps;methods.GetTexture=GetTexture;IDirect3DDevice9 dev{&methods};
    device=&dev;UiFontTrial::Reset(device);UiFontTrial::installed=true;UiFontTrial::cloneDraw=true;UiFontTrial::widgetStrike=13;unsigned start=creates;
    for(unsigned flip=0;flip<2;++flip){auto* t=Font(13,flip!=0,0xffffff);auto* native=reinterpret_cast<IDirect3DBaseTexture9*>(t);active=native;BYTE v[6*32]{};
        UiFontTrial::fixedEditScope=true;IDirect3DBaseTexture9* fixedTexture=nullptr;
        {UiFontTrial::DrawScope draw(device,D3DPT_TRIANGLELIST,2,32,v,reinterpret_cast<void*>(UiFontPolicy::DrawReturn),false);assert(draw.bound&&draw.hd&&active!=native);fixedTexture=active;
         const auto* out=Subject(draw.hd);assert(out->w==EditableFontData::Width*4&&out->h==EditableFontData::Height*4);assert(UiFontPolicy::Decode(EditableFontData::Runs,EditableFontData::Count,out->w,out->h,flip!=0,[&](unsigned x,unsigned y,unsigned a){assert(out->buffer[y*out->w+x]==((a<<24)|0xffffff));}));}
        assert(active==native);UiFontTrial::fixedEditScope=false;
        {UiFontTrial::DrawScope draw(device,D3DPT_TRIANGLELIST,2,32,v,reinterpret_cast<void*>(UiFontPolicy::DrawReturn),false);assert(draw.bound&&active!=fixedTexture&&active!=native);}
        assert(active==native);UiFontTrial::fixedEditScope=true;
        {UiFontTrial::DrawScope draw(device,D3DPT_TRIANGLELIST,2,32,v,reinterpret_cast<void*>(UiFontPolicy::DrawReturn),false);assert(draw.bound&&active==fixedTexture);}
        assert(active==native);active=nullptr;Release(t);
    }
    assert(creates==start+4);assert(!UiFontTrial::Get({12,0xffffff,0,1},device));assert(!UiFontTrial::Get({14,0xffffff,0,2},device));
    UiFontTrial::fixedEditScope=false;UiFontTrial::cloneDraw=false;UiFontTrial::Reset(nullptr);device=nullptr;std::printf("PASS fixed and ordinary strike13 texture variants isolated and cached, both orientations; rejected invalid variant, original binding restored\n");
}
void TestDraw(){
    vtable.GetType=Type;vtable.GetLevelCount=Levels;vtable.AddRef=AddRef;vtable.Release=ReleaseStock;
    vtable.GetLevelDesc=Desc;vtable.LockRect=Map;vtable.UnlockRect=Unmap;
    vtable.GetPrivateData=GetPrivate;vtable.SetPrivateData=PutPrivate;
    IDirect3DDevice9Vtbl methods{};
    methods.CreateTexture=Create;methods.GetDeviceCaps=Caps;methods.GetTexture=GetTexture;
    IDirect3DDevice9 dev{&methods}, other{&methods};
    device=&dev;UiFontTrial::Reset(device);UiFontTrial::installed=true;UiFontTrial::cloneDraw=true;
    for(unsigned m=0;m<19;++m)for(unsigned flip=0;flip<2;++flip){
        auto* t=Font(m,flip!=0,0x123456);
        auto* native=reinterpret_cast<IDirect3DBaseTexture9*>(t);
        active=native;UiFontTrial::widgetStrike=int(m);UiFontTrial::shieldSharedAlias=true;
        const auto& f=SuppliedFontData::Faces[m];
        BYTE v[6*32]{};
        auto vertex=[&](unsigned n,float x,float y){float uv[2]={x,float(flip?1.0f-y:y)};std::memcpy(v+n*32+24,uv,8);};
        for(unsigned i=0;i<6;++i)vertex(i,0,0);
        const auto add0=creates;
        {
            UiFontTrial::DrawScope draw(device,D3DPT_TRIANGLELIST,2,32,v,reinterpret_cast<void*>(UiFontPolicy::DrawReturn),false);
            assert(draw.bound&&draw.hd&&active!=native);
            const auto* out=Subject(draw.hd);
            assert(out->w==f.w*4&&out->h==f.h*4&&out->refs==2);
            assert(UiFontPolicy::Decode(SuppliedFontData::Runs+f.first,f.count,out->w,out->h,flip!=0,[&](unsigned x,unsigned y,unsigned a){assert(out->buffer[y*out->w+x]==((a<<24)|0x123456));}));
        }
        assert(active==native&&Subject(t)->refs==1&&creates==add0+1);
        assert(UiFontTrial::resident<=UiFontPolicy::CacheBytes);
        {
            UiFontTrial::DrawScope draw(device,D3DPT_TRIANGLELIST,2,32,v,reinterpret_cast<void*>(UiFontPolicy::DrawReturn),false);
            assert(draw.bound&&creates==add0+1);
        }
        // Alias-bearing or ordinary stock layout bypasses replacement entirely.
        UiFontTrial::cloneDraw=false;
        { UiFontTrial::DrawScope draw(device,D3DPT_TRIANGLELIST,2,32,v,reinterpret_cast<void*>(UiFontPolicy::DrawReturn),false);assert(!draw.bound&&active==native); }
        UiFontTrial::cloneDraw=true;
        {
            UiFontTrial::DrawScope draw(device,D3DPT_TRIANGLELIST,2,32,v,reinterpret_cast<void*>(UiFontPolicy::DrawReturn),true);
            assert(!draw.bound&&active==native);
        }
        {
            UiFontTrial::DrawScope wrongDraw(device,D3DPT_TRIANGLELIST,2,32,v,reinterpret_cast<void*>(0x50266c),false);
            assert(!wrongDraw.bound&&active==native);
        }
        UiFontTrial::widgetStrike=int((m+1)%19);
        {
            UiFontTrial::DrawScope draw(device,D3DPT_TRIANGLELIST,2,32,v,reinterpret_cast<void*>(UiFontPolicy::DrawReturn),false);
            assert(!draw.bound&&active==native);
        }
        UiFontTrial::widgetStrike=-1;active=nullptr;Release(t);
    }
    assert(creates==38);
    auto* t=Font(11,false,0xffffff);
    auto* n=reinterpret_cast<IDirect3DBaseTexture9*>(t);
    (Subject(t)->buffer)[3000]^=(1u<<24);
    assert(!UiFontTrial::Identify(n,11).member);
    Release(t);
    t=Font(11,false,0xffffff);n=reinterpret_cast<IDirect3DBaseTexture9*>(t);
    failLock=1;assert(!UiFontTrial::Identify(n,11).member);failLock=0;
    assert(UiFontTrial::Identify(n,11).member==12);
    active=n;UiFontTrial::widgetStrike=11;
    {BYTE v[6*32]{};failSet=1;UiFontTrial::DrawScope bad(device,D3DPT_TRIANGLELIST,2,32,v,reinterpret_cast<void*>(UiFontPolicy::DrawReturn),false);assert(!bad.bound&&active==n);failSet=0;}
    const auto priorResident=UiFontTrial::resident;
    UiFontTrial::Reset(device);
    assert(UiFontTrial::resident==priorResident);
    capWidth=256;capHeight=256;device=&other;UiFontTrial::Reset(device);
    assert(!UiFontTrial::resident);
    BYTE v[6*32]{};
    {
        UiFontTrial::DrawScope draw(device,D3DPT_TRIANGLELIST,2,32,v,reinterpret_cast<void*>(UiFontPolicy::DrawReturn),false);
        assert(!draw.bound&&active==n);
    }
    UiFontTrial::Reset(nullptr);device=nullptr;active=nullptr;Release(t);
    std::printf("PASS %u actual atlas allocations; exact texture swap/restore and fallback; cache cap and switch\n",creates);
}
}
namespace Fixture {
void TestFlyoutCenter(){
    using namespace UiFontTrial;
    uintptr_t pointers[4]{}; const uintptr_t global[4]={reinterpret_cast<uintptr_t>(&pointers[0]),reinterpret_cast<uintptr_t>(&pointers[1]),reinterpret_cast<uintptr_t>(&pointers[2]),reinterpret_cast<uintptr_t>(&pointers[3])};
    for(const auto& row:FlyoutCenter::Routes){
        for(const auto& entry:row.entries){
            VmFixture f;f.Init(row.group,row.member,12);
            const auto w=f.base+entry.widget,d=f.base+entry.descriptor,t=f.base+entry.text;
            f.U(w,0x010c0001); f.U(w+32,d); f.U(d,1); f.U(d+4,25);f.U(d+8,t);f.U(t,0x41);
            pointers[0]=reinterpret_cast<uintptr_t>(f.ctx);bool alias=true,edit=true,center=false;
            assert(ExactScope(reinterpret_cast<void*>(w),alias,global,&edit,&center)==12&&center&&!edit&&!alias);
            center=false;f.U(d+4,24);assert(ExactScope(reinterpret_cast<void*>(w),alias,global,&edit,&center)==12&&!center);
            f.U(d+4,25);f.U(d+8,t+4);f.U(t+4,0x41);assert(ExactScope(reinterpret_cast<void*>(w),alias,global,&edit,&center)==12&&!center);
            assert(!FlyoutCenter::Match(row.group,row.member,entry.widget+4,entry.descriptor,entry.text,25,12,1));
        }
    }
    const auto& face=SuppliedFontData::Faces[12];const auto* raw=SuppliedFontData::Glyphs+face.glyphOffset;
    for(unsigned i=0;i<FlyoutCenter::Count;++i){
        if(i%12==10)assert(int(static_cast<signed char>(FlyoutCenter::Glyphs.glyphs[i]))==int(static_cast<signed char>(raw[i]))-3);
        else assert(raw[i]==FlyoutCenter::Glyphs.glyphs[i]);
    }
    NativeFont native{},render{},measure{};
    widgetStrike=checkedStrike=12;checkedSource=&native;metricScope=true;fixedEditScope=false;flyoutCenterScope=true;
    assert(CloneFont(&native,12,render,true)&&CloneFont(&native,12,measure,false));
    assert(render.words[2]==reinterpret_cast<unsigned>(FlyoutCenter::Glyphs.glyphs));
    assert(measure.words[2]==reinterpret_cast<unsigned>(raw));
    flyoutCenterScope=false;
    assert(CloneFont(&native,12,render,true)&&render.words[2]==reinterpret_cast<unsigned>(raw));
    widgetStrike=checkedStrike=-1;checkedSource=nullptr;metricScope=false;
    std::puts("PASS 30 verified flyout bindings, all negative cases, signed Y-bearing-only shift, width/layout unchanged");
}
}
namespace Fixture {
void TestContractYear(){
    using namespace UiFontTrial;
    uintptr_t ptr[4]{};const uintptr_t global[4]={reinterpret_cast<uintptr_t>(&ptr[0]),reinterpret_cast<uintptr_t>(&ptr[1]),reinterpret_cast<uintptr_t>(&ptr[2]),reinterpret_cast<uintptr_t>(&ptr[3])};
    unsigned pairs[4][2]={{3,22},{4,20},{7,9},{12,3}};
    for(const auto& pair:pairs)for(unsigned i=0;i<15;++i){
      VmFixture f;f.Init(pair[0],pair[1],11);const auto w=f.base+355592+116*i,d=f.base+464900+12*i,t=f.base+475716+24*i;
      f.U(w,0x010b0010);f.U(w+32,d);f.U(d,1);f.U(d+4,20);f.U(d+8,t);memcpy(reinterpret_cast<void*>(t),"2024",5);
      ptr[0]=reinterpret_cast<uintptr_t>(f.ctx);bool alias=true,edit=true,center=false;
      assert(ExactScope(reinterpret_cast<void*>(w),alias,global,&edit,&center)==11&&center&&!edit&&!alias);
      memcpy(reinterpret_cast<void*>(t),"Year",5);center=true;assert(ExactScope(reinterpret_cast<void*>(w),alias,global,&edit,&center)==11&&!center);
      memcpy(reinterpret_cast<void*>(t),"20240",6);assert(ExactScope(reinterpret_cast<void*>(w),alias,global,&edit,&center)==11&&!center);
      memcpy(reinterpret_cast<void*>(t),"1899",5);assert(ExactScope(reinterpret_cast<void*>(w),alias,global,&edit,&center)==11&&!center);
      memcpy(reinterpret_cast<void*>(t),"2030",5);assert(ExactScope(reinterpret_cast<void*>(w),alias,global,&edit,&center)==11&&center);
      assert(!ContractYearCenter::Match(pair[0],pair[1],355592+116*i+4,464900+12*i,475716+24*i,20,11,1,"2030"));
    }
    const auto& face=SuppliedFontData::Faces[11];const auto* raw=SuppliedFontData::Glyphs+face.glyphOffset;
    for(unsigned i=0;i<ContractYearCenter::Count;++i){
      if(i%12==10)assert(int(static_cast<signed char>(ContractYearCenter::Glyphs.glyphs[i]))==int(static_cast<signed char>(raw[i]))+1);
      else assert(raw[i]==ContractYearCenter::Glyphs.glyphs[i]);
    }
    NativeFont native{},render{},measure{};widgetStrike=checkedStrike=11;checkedSource=&native;metricScope=true;fixedEditScope=false;flyoutCenterScope=true;
    assert(CloneFont(&native,11,render,true)&&CloneFont(&native,11,measure,false));
    assert(render.words[2]==reinterpret_cast<unsigned>(ContractYearCenter::Glyphs.glyphs)&&measure.words[2]==reinterpret_cast<unsigned>(raw));
    flyoutCenterScope=false;widgetStrike=checkedStrike=-1;checkedSource=nullptr;metricScope=false;
    puts("PASS 60 exact contract-year header bindings, valid 4-digit years only, negative labels/years/nonmatching widget rejected; render-only +1 y bearing, actual layout unchanged");
}
}
int main(){
    Fixture::TestContractYear();
    Fixture::TestFlyoutCenter();
    Fixture::TestScope();
    Fixture::TestLiveClone();
    Fixture::TestMetrics();
    Fixture::TestEditableScopeAndMetrics();
    Fixture::TestDraw();
    Fixture::TestEditableDraw();
}
