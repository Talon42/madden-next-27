#pragma once

#include <intrin.h>

// Opt-in, log-only face renderer trace; no changes to models or save data.
// Scope to the existing Franchise editor's native model apply call.
namespace FaceRenderDiagnostic {
using ApplyFn=void(__cdecl*)(void*);
using UpdateFn=void(__cdecl*)(void*,unsigned,unsigned);
using RequestFn=void(__cdecl*)(void*,unsigned,unsigned,unsigned);
using LookupFn=void*(__cdecl*)(void*,unsigned,unsigned);
using ApplyLoadedFn=void(__cdecl*)(void*,void*,unsigned);
static ApplyFn apply=nullptr;
static UpdateFn update=nullptr;
static RequestFn request=nullptr;
static LookupFn lookup=nullptr;
static ApplyLoadedFn applyLoaded=nullptr;
static unsigned expectedFace=~0u;
static unsigned lastLookup=~0u;
static void* lastAsset=nullptr;
static unsigned lookupReports=0;
static thread_local bool inApply=false;
static thread_local bool inHeadUpdate=false;
static DWORD lastFace=~0u, lastTone=~0u;
static unsigned reports=0;
static void __cdecl Apply(void* object) {
    const bool active=AppearanceTrialActive();
    const bool was=inApply;
    inApply=active;
    apply(object);
    inApply=was;
    if(!active || reports>=40 || !object) return;
    __try {
        auto* model=*reinterpret_cast<unsigned char**>(*reinterpret_cast<void**>(object));
        if(!model) return;
        const unsigned face=*reinterpret_cast<const unsigned short*>(model+0xb0c);
        const unsigned tone=model[0xb1e];
        if(face==lastFace && tone==lastTone) return;
        lastFace=face; lastTone=tone; ++reports;
        wchar_t msg[180]{};
        swprintf_s(msg,L"Face render: model input face=%u skin=%u object=%p",face,tone,object);
        Gameplay::Log(msg);
    } __except(EXCEPTION_EXECUTE_HANDLER) {}
}
static void __cdecl Update(void* object,unsigned component,unsigned id) {
    const auto caller=reinterpret_cast<std::uintptr_t>(_ReturnAddress());
    const bool observed=inApply && caller==0x64b527 && reports<40;
    if(observed) {
        expectedFace=id;
        wchar_t msg[120]{};
        swprintf_s(msg,L"Face render: head refresh component=%u face=%u",component,id);
        Gameplay::Log(msg);
    }
    const bool was=inHeadUpdate;
    inHeadUpdate=observed;
    update(object,component,id);
    inHeadUpdate=was;
}
static void __cdecl Request(void* stream,unsigned group,unsigned entry,unsigned flags) {
    if(inHeadUpdate && reports<40) {
        wchar_t msg[140]{};
        swprintf_s(msg,L"Face render: resource request group=%u entry=%u flags=%u",group,entry,flags);
        Gameplay::Log(msg);
    }
    request(stream,group,entry,flags);
}
static void* __cdecl Lookup(void* stream,unsigned group,unsigned entry) {
    void* asset=lookup(stream,group,entry);
    if(group==2 && entry==expectedFace && lookupReports<30 &&
       (entry!=lastLookup || asset!=lastAsset)) {
        ++lookupReports;
        lastLookup=entry;
        lastAsset=asset;
        wchar_t msg[150]{};
        swprintf_s(msg,L"Face render: loaded asset lookup face=%u object=%p caller=%p",entry,asset,_ReturnAddress());
        Gameplay::Log(msg);
    }
    return asset;
}
static void __cdecl ApplyLoaded(void* object,void* asset,unsigned component) {
    if(component==2 && lookupReports<30 && asset && asset==lastAsset &&
       reinterpret_cast<std::uintptr_t>(_ReturnAddress())==0x5785ae) {
        wchar_t msg[150]{};
        swprintf_s(msg,L"Face render: binding callback face=%u object=%p asset=%p",lastLookup,object,asset);
        Gameplay::Log(msg);
    }
    applyLoaded(object,asset,component);
}
static void Attach(const Gameplay::ModuleContext& c) {
    constexpr unsigned char applyBytes[]={0x56,0x8b,0x74,0x24,0x08,0x8b,0x06,0x8b,0x08,0x57};
    constexpr unsigned char updateBytes[]={0x51,0x53,0x55,0x56,0x57,0x8b,0x7c,0x24,0x18};
    constexpr unsigned char reqBytes[]={0x57,0x8b,0x7c,0x24,0x08,0x85,0xff};
    constexpr unsigned char lookupBytes[]={0x83,0xec,0x28,0x53,0x56,0x8b,0x74,0x24,0x34};
    if(std::memcmp(c.image+0x171750,lookupBytes,sizeof lookupBytes) ||
       std::memcmp(c.image+0x24b400,applyBytes,sizeof applyBytes) ||
       std::memcmp(c.image+0x178af0,updateBytes,sizeof updateBytes) ||
       std::memcmp(c.image+0x1716e0,reqBytes,sizeof reqBytes)) {
        Gameplay::Log(L"Face render: signatures not verified"); return;
    }
    apply=reinterpret_cast<ApplyFn>(c.image+0x24b400);
    update=reinterpret_cast<UpdateFn>(c.image+0x178af0);
    request=reinterpret_cast<RequestFn>(c.image+0x1716e0);
    lookup=reinterpret_cast<LookupFn>(c.image+0x171750);
    MEMORY_BASIC_INFORMATION m{};
    auto* ptr=*reinterpret_cast<void**>(c.image+0x4affb0);
    if(ptr && VirtualQuery(ptr,&m,sizeof m) && m.AllocationBase==c.image && m.State==MEM_COMMIT &&
       (m.Protect==PAGE_EXECUTE_READ || m.Protect==PAGE_EXECUTE_READWRITE || m.Protect==PAGE_EXECUTE_WRITECOPY))
        applyLoaded=reinterpret_cast<ApplyLoadedFn>(ptr);
    wchar_t desc[150]{};
    swprintf_s(desc,L"Face render: native binding callback=%p",ptr);
    Gameplay::Log(desc);
    if(DetourTransactionBegin()!=NO_ERROR) return;
    if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR ||
       (applyLoaded && DetourAttach(reinterpret_cast<PVOID*>(&applyLoaded),ApplyLoaded)!=NO_ERROR) ||
       DetourAttach(reinterpret_cast<PVOID*>(&lookup),Lookup)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<PVOID*>(&request),Request)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<PVOID*>(&update),Update)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<PVOID*>(&apply),Apply)!=NO_ERROR) {
        DetourTransactionAbort();
        Gameplay::Log(L"Face render: diagnostic unavailable"); return;
    }
    if(DetourTransactionCommit()==NO_ERROR) Gameplay::Log(L"Face render: diagnostic armed");
}
}
