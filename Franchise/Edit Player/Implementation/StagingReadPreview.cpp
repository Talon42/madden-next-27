#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../Gameplay/Runtime/Diagnostics.h"
#include <cstring>
#include <cstdint>

Gameplay::ModuleResult CommitGuardTick(const Gameplay::ModuleContext& ctx) {
    using Status=Gameplay::ModuleStatus;
    static bool installed=false;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6) return {Status::Unsupported};
    if(installed) return {Status::Active};
    // Preview DLL only: suppress the existing-player transaction in editor
    // close. Leave its one argument and stack cleanup intact, and leave
    // Franchise Save, contracts, and all non-editor game actions untouched.
    auto* site=ctx.image+0x24ce2e;
    constexpr unsigned char before[]={0x6a,0x01,0xe8,0x9b,0xf7,0xff,0xff,0x83,0xc4,0x04};
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(site,&m,sizeof m) || m.State!=MEM_COMMIT || m.AllocationBase!=ctx.image ||
       (m.Protect&(PAGE_GUARD|PAGE_NOACCESS)) ||
       reinterpret_cast<std::uintptr_t>(site)-reinterpret_cast<std::uintptr_t>(m.BaseAddress)+sizeof(before)>m.RegionSize ||
       std::memcmp(site,before,sizeof before))
        return {ctx.startup?Status::Pending:Status::Failed,L"Preview commit barrier could not match the native editor"};
    DWORD old=0;
    if(!VirtualProtect(site+2,5,PAGE_EXECUTE_READWRITE,&old))
        return {Status::Failed,L"Preview commit barrier could not be applied"};
    std::memset(site+2,0x90,5);
    FlushInstructionCache(GetCurrentProcess(),site+2,5);
    DWORD unused=0;
    if(!VirtualProtect(site+2,5,old,&unused))
        Gameplay::Log(L"Editor preview: could not restore original page protection.");
    installed=true;
    return {Status::Active,L"Native existing-player editor writes disabled for this dev build"};
}
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../Gameplay/Runtime/Diagnostics.h"
#include <detours.h>
#include <wincrypt.h>
#include <cstring>
#include <cwchar>
#include <cstdio>
#include <initializer_list>

static unsigned char* layoutBuffer=nullptr;
namespace {
#include "CanaryFingerprint.h"
using Load=void*(__cdecl*)(unsigned,unsigned);
Load fetchStock=nullptr;
bool hooked=false, enabled=false; LONG loads=0; constexpr LONG loadLimit=8;
constexpr unsigned char loaderSig[]={0x53,0x56,0x57,0x6a,0xff,0xe8,0xc6,0x6e,0x12,0,0x0f,0xb7,0x74,0x24,0x14,0xa1,0xa8,0x5a,0x92,0};
bool HasHash(const void* bytes,DWORD n,const unsigned char* expect) {
    HCRYPTPROV provider=0;
    HCRYPTHASH hash=0;
    bool ok=false;
    if(CryptAcquireContextW(&provider,nullptr,nullptr,PROV_RSA_AES,CRYPT_VERIFYCONTEXT) &&
       CryptCreateHash(provider,CALG_SHA_256,0,0,&hash)) {
        unsigned char actual[32]{};
        DWORD size=sizeof actual;
        __try {ok=CryptHashData(hash,static_cast<const BYTE*>(bytes),n,0) &&
                   CryptGetHashParam(hash,HP_HASHVAL,actual,&size,0) && size==sizeof actual &&
                   !std::memcmp(actual,expect,sizeof actual);}
        __except(EXCEPTION_EXECUTE_HANDLER) {ok=false;}
    }
    if(hash) CryptDestroyHash(hash);
    if(provider) CryptReleaseContext(provider,0);
    return ok;
}

#include "Flow.inc"
alignas(16) unsigned char copies[loadLimit][(topSize+15)&~15u];
void* __cdecl OpenStockOrPreview(unsigned group,unsigned scene) {
    auto* stock=static_cast<unsigned char*>(fetchStock(group,scene));
    group &= 65535;
    scene &= 65535;
    if(!enabled || !stock || !((group==16 && scene==7)||(group==7 && scene==14))) return stock;
    const LONG n=InterlockedIncrement(&loads);
    if(n>loadLimit) return stock;
    wchar_t msg[192]{};
    swprintf_s(msg,L"TopPreview %llu load=%ld group=%u/%u buffer=%p",GetTickCount64(),n,group,scene,stock);
    Gameplay::Log(msg);
    MEMORY_BASIC_INFORMATION m{};
    auto* first=stock+0x9ce1d;
    if(!VirtualQuery(first,&m,sizeof m) || m.State!=MEM_COMMIT ||
       m.Protect!=PAGE_READWRITE ||
       stock+0xae1a1>static_cast<unsigned char*>(m.BaseAddress)+m.RegionSize ||
       !HasHash(stock,stockSize,stockSha)) {
        Gameplay::Log(L"TopPreview skipped (cached, unexpected or non-writable buffer)");
        return stock;
    }
    if(group==16) {
        auto& dst=copies[n-1];
        std::memcpy(dst,stock,stockSize);
        ApplyTop(dst);
        layoutBuffer=dst;
        Gameplay::Log(L"TopPreview: supplied expanded scene with 12 buttons and guarded Edit");
        return dst;
    }
    #include "Cancel.inc"
    Gameplay::Log(group==16?L"Popup layout: installed guarded mode-1 Franchise Edit":
                            L"Popup layout: suppressed standalone index 8 candidate");
    return stock;
}
}
Gameplay::ModuleResult LabelTraceTick(const Gameplay::ModuleContext& ctx) {
    using S=Gameplay::ModuleStatus;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6) return {S::Unsupported};
    auto guard=CommitGuardTick(ctx);
    if(guard.status!=S::Active) return guard;
    if(enabled) return {S::Active};
    auto* target=ctx.image+0x1750b0;
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(target,&m,sizeof m) || m.State!=MEM_COMMIT || m.AllocationBase!=ctx.image ||
       (m.Protect&(PAGE_GUARD|PAGE_NOACCESS)) || std::memcmp(target,loaderSig,sizeof loaderSig))
        return {ctx.startup?S::Pending:S::Failed,L"Native scene-loader signature unavailable; kept original"};
    if(!hooked) {

        fetchStock=reinterpret_cast<Load>(target);
        auto rc=DetourTransactionBegin();
        if(rc!=NO_ERROR) return {S::Failed,L"Could not start preview setup"};
        rc=DetourUpdateThread(GetCurrentThread());
        if(rc==NO_ERROR) rc=DetourAttach(reinterpret_cast<PVOID*>(&fetchStock),OpenStockOrPreview);
        if(rc!=NO_ERROR){DetourTransactionAbort();return {S::Failed,L"Could not attach preview scene adapter"};}
        if(DetourTransactionCommit()!=NO_ERROR) return {S::Failed,L"Could not activate preview scene adapter"};
        hooked=true;
    }
    enabled=true;
    const unsigned ranges[][2]={{0x24b1b0,0x24b510},{0x24c490,0x24ca80},{0x24ce10,0x24ce80}};
    for(const auto& range:ranges) {
        for(unsigned rva=range[0];rva<range[1];rva+=16) {
            auto* code=ctx.image+rva;
            MEMORY_BASIC_INFORMATION m{};
            if(!VirtualQuery(code,&m,sizeof m) || m.State!=MEM_COMMIT || m.AllocationBase!=ctx.image ||
               (m.Protect&(PAGE_GUARD|PAGE_NOACCESS)) ||
               code+16>static_cast<unsigned char*>(m.BaseAddress)+m.RegionSize) break;
            wchar_t line[100]{};
            swprintf_s(line,L"Editor staging %06X ",rva);
            for(unsigned i=0;i<16;++i) {
                wchar_t pair[3]{};
                swprintf_s(pair,L"%02X",code[i]);
                wcscat_s(line,pair);
            }
            Gameplay::Log(line);
        }
    }
    return {S::Active,L"Top and popup preview, editor commit disabled"};
}



void RecordTopGeometry() {
    static unsigned samples=0;
    static ULONGLONG prev=0;
    auto* p=layoutBuffer;
    if(!p || samples>=12 || GetTickCount64()-prev<250) return;
    prev=GetTickCount64();
    ++samples;
    auto val=[p](unsigned pos){float x;std::memcpy(&x,p+pos,4);return static_cast<double>(x);};
    wchar_t msg[240]{};
    swprintf_s(msg,L"TopGeometry buffer sample %u parent x=%.2g scale=%.3g Progression x=%.5g width=%.5g Edit x=%.5g width=%.5g marker=%.5g",
        samples,val(0x5abfc+8),val(0x5abfc+44),val(0x5b954+8),val(0x5b954+0xbc),val(0x5d694+8),val(0x5d694+0xbc),val(0x5abfc+0x12c));
    Gameplay::Log(msg);
}
