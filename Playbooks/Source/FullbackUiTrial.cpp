#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <detours.h>
#include <cstring>
#include <cstdint>
#include "FullbackUi.h"
#include "../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../Gameplay/Runtime/Diagnostics.h"

namespace FullbackUiTrial {
namespace {
using namespace FullbackUi;
// Native scene VM: argv is the second argument; metadata is the third.
using Router=bool(__cdecl*)(unsigned command,const void* argv,const void* metadata,unsigned* result);
using Editor=void(__cdecl*)(unsigned);
using SlotLabel=const char*(__cdecl*)(unsigned);
SlotLabel stockSlotLabel=nullptr;
Router depth=nullptr, scout=nullptr, ufas=nullptr, rfas=nullptr, nflDraft=nullptr, signDraft=nullptr, trade=nullptr, tradeBlock=nullptr, roster=nullptr, retired=nullptr, draftPreview=nullptr, coach=nullptr, progression=nullptr, combine=nullptr, manage=nullptr, fantasy=nullptr;
Editor editor=nullptr;
unsigned char* image=nullptr;
bool depthReady=false;
bool editorReady=false;
bool scenesReady=false;
LONG logs=0;

bool __cdecl FilterDepth(unsigned cmd,const void* a,const void* b,unsigned* out) {
    if(cmd==0x80000000u) {
        const auto ok=depth(cmd,a,b,out);
        depthReady=ok;
        // A previous depth view can retain the FB position; don't show an
        // HB tab with a different row underneath it.
        if(ok && *reinterpret_cast<const unsigned*>(image+0x9afe54u)==Fullback) {
            unsigned raw=1,result=0;
            depth(0x8000000fu,&raw,b,&result);
        }
        return ok;
    }
    if(cmd==0x80000001u) depthReady=false;
    if(!depthReady || !out) return depth(cmd,a,b,out);
    switch(cmd) {
    case 0x80000009u: {
        const auto ok=depth(cmd,a,b,out);
        if(ok && *out==OldDepthCount) --*out;
        return ok;
    }
    case 0x8000000du: {
        const auto ok=depth(cmd,a,b,out);
        if(ok && *out<OldDepthCount) *out=DisplayedPosition(*out);
        return ok;
    }
    case 0x8000000eu: {  // label request: ordinal plus string argument.
        if(!a) return depth(cmd,a,b,out);
        const auto* original=static_cast<const std::uintptr_t*>(a);
        if(original[0]>=OldDepthCount-1) return depth(cmd,a,b,out);
        const std::uintptr_t translated[]{NativePosition(static_cast<unsigned>(original[0])),original[1]};
        const auto ok=depth(cmd,translated,b,out);
        if(ok && *out<OldDepthCount) *out=DisplayedPosition(*out);
        return ok;
    }
    case 0x8000000fu: {  // selection: native player/depth storage remains intact.
        if(!a) return depth(cmd,a,b,out);
        const auto displayed=*static_cast<const unsigned*>(a);
        if(displayed>=OldDepthCount-1) return false;
        const auto native=NativePosition(displayed);
        const auto ok=depth(cmd,&native,b,out);
        if(ok && *out==native) *out=displayed;
        if(ok && InterlockedIncrement(&logs)<=10)
            Gameplay::LogFormat(L"fullback-ui-test","depth selection displayed=%u native=%u",displayed,native);
        return ok;
    }
    default:
        return depth(cmd,a,b,out);
    }
}

template<unsigned Count, unsigned CountCommand, unsigned LabelCommand>
bool FilterPositionMenu(Router fn,unsigned cmd,const void* a,const void* b,unsigned* out) {
    if(cmd==0x80000000u+CountCommand && out) {
        const auto ok=fn(cmd,a,b,out);
        if(ok && *out==Count) --*out;
        return ok;
    }
    if(cmd==0x80000000u+LabelCommand && a) {
        // Both VM calls supply position ordinal, string object, and a
        // preview/apply flag. Preserve the latter two exactly.
        const auto* args=static_cast<const std::uintptr_t*>(a);
        if(args[0]>=Count-1) return false;
        const std::uintptr_t translated[]{NativePosition(static_cast<unsigned>(args[0])),args[1],args[2]};
        return fn(cmd,translated,b,out);
    }
    return fn(cmd,a,b,out);
}
bool __cdecl FilterScouting(unsigned cmd,const void* a,const void* b,unsigned* out) {
    return FilterPositionMenu<22,3,5>(scout,cmd,a,b,out);
}
bool __cdecl FilterUfas(unsigned cmd,const void* a,const void* b,unsigned* out) {
    return FilterPositionMenu<23,4,5>(ufas,cmd,a,b,out);
}

bool __cdecl FilterRfas(unsigned cmd,const void* a,const void* b,unsigned* out) {
    // Default team, player rows, sort and column metadata are not positions.
    if(cmd==0x8000000fu && out) {
        const auto ok=rfas(cmd,a,b,out);
        if(ok && *out==23) --*out;
        return ok;
    }
    if((cmd==0x80000010u || cmd==0x80000012u) && a) {
        const auto* args=static_cast<const std::uintptr_t*>(a);
        const unsigned field=cmd==0x80000010u?0:1;
        if(args[field]>=22) return false;
        std::uintptr_t translated[]{args[0],args[1]};
        translated[field]=NativePosition(static_cast<unsigned>(args[field]));
        return rfas(cmd,translated,b,out);
    }
    return rfas(cmd,a,b,out);
}

template<unsigned N>
bool Remap(Router fn,unsigned cmd,const void* a,const void* b,unsigned* out,
           unsigned field,unsigned count,unsigned skip) {
    if(!a) return fn(cmd,a,b,out);
    const auto* args=static_cast<const std::uintptr_t*>(a);
    std::uintptr_t translated[N]{};
    for(unsigned i=0;i<N;++i) translated[i]=args[i];
    if(translated[field]>=count-1) return false;
    translated[field]=NativePosition(static_cast<unsigned>(translated[field]),skip);
    return fn(cmd,translated,b,out);
}
bool __cdecl FilterNflDraft(unsigned cmd,const void* a,const void* b,unsigned* out) {
    switch(cmd) {
    case 0x80000005u:return Remap<2>(nflDraft,cmd,a,b,out,1,18,3);
    case 0x80000009u:return Remap<2>(nflDraft,cmd,a,b,out,0,18,3);
    case 0x80000015u:return Remap<1>(nflDraft,cmd,a,b,out,0,18,3);
    }
    const auto ok=nflDraft(cmd,a,b,out);
    if(ok && out && cmd==0x80000008u && *out==18) --*out;
    return ok;
}
bool __cdecl FilterSignDraft(unsigned cmd,const void* a,const void* b,unsigned* out) {
    switch(cmd) {
    case 0x80000001u:return Remap<3>(signDraft,cmd,a,b,out,1,18,3);
    case 0x80000008u:return Remap<2>(signDraft,cmd,a,b,out,0,18,3);
    case 0x80000010u:return Remap<2>(signDraft,cmd,a,b,out,1,18,3);
    }
    const auto ok=signDraft(cmd,a,b,out);
    if(ok && out && cmd==0x80000004u && *out==18) --*out;
    return ok;
}
bool __cdecl FilterTrade(unsigned cmd,const void* a,const void* b,unsigned* out) {
    // This menu can append Draft Picks after ALL. Use the native count
    // for the particular context (not the maximum) before remapping.
    if(cmd==0x80000005u && a) {
        unsigned count=0;
        if(trade(0x80000004u,nullptr,b,&count) && (count==22 || count==23))
            return Remap<2>(trade,cmd,a,b,out,0,count,2);
        return trade(cmd,a,b,out);
    }
    const auto ok=trade(cmd,a,b,out);
    if(ok && out && cmd==0x80000004u && (*out==22 || *out==23)) --*out;
    if(ok && out && cmd==0x8000001bu && *out<=22) *out=DisplayedPosition(*out);
    return ok;
}
bool __cdecl FilterTradeBlock(unsigned cmd,const void* a,const void* b,unsigned* out) {
    switch(cmd) {
    case 0x8000000bu:return Remap<1>(tradeBlock,cmd,a,b,out,0,17,2);
    case 0x8000000cu:return Remap<2>(tradeBlock,cmd,a,b,out,1,17,2);
    case 0x8000000du:return Remap<5>(tradeBlock,cmd,a,b,out,1,17,2);
    case 0x8000000eu:return Remap<3>(tradeBlock,cmd,a,b,out,1,17,2);
    }
    const auto ok=tradeBlock(cmd,a,b,out);
    if(ok && out && cmd==0x8000000au && *out==17) --*out;
    if(ok && out && cmd==0x80000002u && *out<17) *out=DisplayedPosition(*out);
    return ok;
}
bool __cdecl FilterRoster(unsigned cmd,const void* a,const void* b,unsigned* out) {
    if(cmd==0x80000005u) return Remap<1>(roster,cmd,a,b,out,0,22,2);
    if(cmd==0x80000019u) return Remap<2>(roster,cmd,a,b,out,0,22,2);
    const auto ok=roster(cmd,a,b,out);
    if(ok && out && cmd==0x80000003u && *out==22) --*out;
    return ok;
}
bool __cdecl FilterRetired(unsigned cmd,const void* a,const void* b,unsigned* out) {
    switch(cmd) {
    case 0x80000001u:return Remap<2>(retired,cmd,a,b,out,1,18,3);
    case 0x80000003u:return Remap<2>(retired,cmd,a,b,out,0,18,3);
    case 0x80000005u:return Remap<3>(retired,cmd,a,b,out,2,18,3);
    }
    const auto ok=retired(cmd,a,b,out);
    // Native retired-player SQL uses 17 grouped IDs, not 21 natural IDs.
    // Keep ALL, skip FB, and do not expose adjacent table entries 18..21.
    if(ok && out && cmd==0x8000000eu && *out==22) *out=17;
    return ok;
}
bool __cdecl FilterCombine(unsigned cmd,const void* a,const void* b,unsigned* out) {
    if(cmd==0x80000004u) return Remap<3>(combine,cmd,a,b,out,2,19,2);
    if(cmd==0x8000000cu) return Remap<2>(combine,cmd,a,b,out,0,19,2);
    const auto ok=combine(cmd,a,b,out);
    if(ok && out && cmd==0x8000000au && *out==19) --*out;
    return ok;
}
bool __cdecl FilterManagement(unsigned cmd,const void* a,const void* b,unsigned* out) {
    switch(cmd) {
    case 0x8000000cu:return Remap<2>(manage,cmd,a,b,out,0,22,2);
    case 0x8000000du:return Remap<3>(manage,cmd,a,b,out,2,22,2);
    case 0x80000020u:return Remap<1>(manage,cmd,a,b,out,0,22,2);
    }
    const auto ok=manage(cmd,a,b,out);
    if(ok && out && cmd==0x8000000bu && *out==22) --*out;
    return ok;
}
bool __cdecl FilterFantasy(unsigned cmd,const void* a,const void* b,unsigned* out) {
    switch(cmd) {
    case 0x80000002u:
    case 0x80000005u:return Remap<1>(fantasy,cmd,a,b,out,0,19,3);
    case 0x80000018u:return Remap<2>(fantasy,cmd,a,b,out,0,19,3);
    case 0x8000001bu:
        if(a) {
            const auto* args=static_cast<const std::uintptr_t*>(a);
            if(args[1]>=18) return false;
            const auto native=NativePosition(static_cast<unsigned>(args[1]),3);
            // The asset sends selected-1 as the other argument. Only
            // advance it when that action's exact relation is present.
            const std::uintptr_t translated[]{
                args[0]==args[1]-1 ? static_cast<std::uintptr_t>(native)-1 : args[0],native};
            return fantasy(cmd,translated,b,out);
        }
        break;
    }
    const auto ok=fantasy(cmd,a,b,out);
    if(ok && out && cmd==0x80000019u && *out==19) --*out;
    return ok;
}
bool __cdecl FilterDraftPreview(unsigned cmd,const void* a,const void* b,unsigned* out) {
    if(cmd==0x80000003u) return Remap<2>(draftPreview,cmd,a,b,out,0,18,2);
    if(cmd==0x8000000du) return Remap<1>(draftPreview,cmd,a,b,out,0,18,2);
    const auto ok=draftPreview(cmd,a,b,out);
    if(ok && out && cmd==0x80000002u && *out==18) --*out;
    return ok;
}
bool __cdecl FilterCoach(unsigned cmd,const void* a,const void* b,unsigned* out) {
    switch(cmd) {
    case 0x80000007u:return Remap<4>(coach,cmd,a,b,out,1,17,2);
    case 0x80000008u:return Remap<4>(coach,cmd,a,b,out,0,17,2);
    case 0x80000009u:return Remap<3>(coach,cmd,a,b,out,1,17,2);
    case 0x8000000cu:return Remap<2>(coach,cmd,a,b,out,0,17,2);
    }
    const auto ok=coach(cmd,a,b,out);
    if(ok && out && cmd==0x80000003u && *out==17) --*out;
    return ok;
}
bool __cdecl FilterProgression(unsigned cmd,const void* a,const void* b,unsigned* out) {
    switch(cmd) {
    case 0x80000005u:return Remap<3>(progression,cmd,a,b,out,0,22,2);
    case 0x80000007u:return Remap<2>(progression,cmd,a,b,out,1,22,2);
    case 0x80000014u:return Remap<2>(progression,cmd,a,b,out,0,22,2);
    }
    const auto ok=progression(cmd,a,b,out);
    if(ok && out && cmd==0x80000003u && *out==22) --*out;
    return ok;
}
const char* __cdecl FormationSlotName(unsigned nativeRole) {
    // This is a physical backfield alignment, not an available roster
    // position. Keep all eleven visual slots and the native switch keys.
    return nativeRole==2 ? "LEAD" : stockSlotLabel(nativeRole);
}

void __cdecl BuildEditor(unsigned mode) {
    editor(mode);
    if(!editorReady) return;
    auto* list=*reinterpret_cast<unsigned**>(image+0x9af854u);
    if(!list) return;
    MEMORY_BASIC_INFORMATION mem{};
    if(!VirtualQuery(list,&mem,sizeof mem)||mem.State!=MEM_COMMIT ||
       (mem.Protect & (PAGE_GUARD|PAGE_NOACCESS)) ||
       reinterpret_cast<std::uintptr_t>(list)+0x5c >
           reinterpret_cast<std::uintptr_t>(mem.BaseAddress)+mem.RegionSize) return;
    auto& count=list[0x54/sizeof(unsigned)];
    const auto before=count;
    count=CompactEditor(list,count);
    if(before!=count)
        Gameplay::LogFormat(L"fullback-ui-test","position picker: %u -> %u choices",before,count);
}

bool Match(const unsigned char* at,const unsigned char* signature,std::size_t size) {
    MEMORY_BASIC_INFORMATION mem{};
    return VirtualQuery(at,&mem,sizeof mem) && mem.AllocationBase==image &&
           mem.State==MEM_COMMIT && !(mem.Protect&(PAGE_GUARD|PAGE_NOACCESS)) &&
           at+size<=static_cast<unsigned char*>(mem.BaseAddress)+mem.RegionSize &&
           std::memcmp(at,signature,size)==0;
}
}

bool SceneEnabled() { return scenesReady; }

Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& ctx) {
    using S=Gameplay::ModuleStatus;
    static bool active=false;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6) return {S::Unsupported};
    if(active) return {S::Active};
    if(!ctx.startup) return {S::Failed,L"Fullback UI trial requires startup"};
    image=ctx.image;
    constexpr unsigned char depthSig[]{0x8b,0x44,0x24,0x04,0x05,0,0,0,0x80,0x83,0xf8,0x1f,0x56,0x0f,0x87,0xda,0x02,0,0};
    constexpr unsigned char editSig[]{0x53,0xe8,0xba,0xcd,0x09,0x00,0x6a,0x00,0x6a,0x5c};
    constexpr unsigned char callSig[]{0xe8,0x5e,0x23,0x00,0x00};
    constexpr unsigned depthRva=0x258090u, editorRva=0x24c490u, callRva=0x24a12du;
    constexpr unsigned scoutRva=0x2628f0u, ufaRva=0x240100u, rfaRva=0x23e210u;
    constexpr unsigned char scoutSig[]{0x8b,0x44,0x24,0x04,0x05,0,0,0,0x80,0x83,0xf8,0x16};
    constexpr unsigned char ufaSig[]{0x8b,0x44,0x24,0x04,0x83,0xec,0x20,0x05,0,0,0,0x80,0x83,0xf8,0x1e};
    constexpr unsigned char rfaSig[]{0x8b,0x44,0x24,0x04,0x05,0xff,0xff,0xff,0x7f,0x83,0xf8,0x15,0x56,0x57};
    constexpr unsigned nflRva=0x23af60u, signRva=0x241090u, tradeRva=0x169f70u;
    constexpr unsigned slotCallRva=0x2436c2u, slotLabelRva=0x17f600u;
    constexpr unsigned char nflSig[]{0x8b,0x44,0x24,0x04,0x53,0x05,0xff,0xff,0xff,0x7f,0x83,0xf8,0x29,0x56,0x57};
    constexpr unsigned char signSig[]{0x8b,0x44,0x24,0x04,0x53,0x05,0xff,0xff,0xff,0x7f,0x83,0xf8,0x1c,0x56,0x57};
    constexpr unsigned char tradeSig[]{0x51,0x8b,0x44,0x24,0x10,0x53,0x55,0x8b,0x6c,0x24,0x1c,0x56};
    constexpr unsigned char slotSig[]{0xe8,0x39,0xbf,0xf3,0xff};
    constexpr unsigned char slotLabelSig[]{0x8b,0x44,0x24,0x04,0x50,0x6a,0x00};
    constexpr unsigned tradeBlockRva=0x164e70u, rosterRva=0x25b260u, retiredRva=0x23e800u, combineRva=0x275100u;
    constexpr unsigned char blockSig[]{0x8b,0x44,0x24,0x04,0x05,0xff,0xff,0xff,0x7f,0x83,0xf8,0x0d,0x57};
    constexpr unsigned char rosterSig[]{0x8b,0x44,0x24,0x04,0x53,0x05,0,0,0,0x80,0x83,0xf8,0x1a,0x56,0x57};
    constexpr unsigned char previewSig[]{0x8b,0x44,0x24,0x04,0x3d,0x0b,0,0,0x80,0x56};
    constexpr unsigned char combineSig[]{0x8b,0x44,0x24,0x04,0x83,0xec,0x0c,0x05,0xff,0xff,0xff,0x7f,0x83,0xf8,0x18};
    constexpr unsigned manageRva=0x22ab70u, fantasyRva=0x2591b0u;
    constexpr unsigned char manageSig[]{0x8b,0x44,0x24,0x04,0x53,0x05,0xff,0xff,0xff,0x7f,0x83,0xf8,0x29,0x56,0x57};
    constexpr unsigned char fantasySig[]{0x8b,0x44,0x24,0x04,0x05,0xfe,0xff,0xff,0x7f,0x83,0xf8,0x23,0x56};
    constexpr unsigned coachRva=0x155550u, previewRva=0x2389c0u, progressionRva=0x23d450u;
    constexpr unsigned char draftPreviewSig[]{0x8b,0x44,0x24,0x04,0x05,0,0,0,0x80,0x83,0xf8,0x0d,0x56,0x57};
    constexpr unsigned char coachSig[]{0x8b,0x44,0x24,0x0c,0x53,0x8b,0x5c,0x24,0x08,0x56,0x8b,0x74,0x24,0x18,0x57};
    constexpr unsigned char progressionSig[]{0x8b,0x44,0x24,0x04,0x05,0,0,0,0x80,0x83,0xec,0x14,0x83,0xf8,0x17};
    if(!Match(image+coachRva,coachSig,sizeof coachSig) ||
       !Match(image+previewRva,draftPreviewSig,sizeof draftPreviewSig) ||
       !Match(image+progressionRva,progressionSig,sizeof progressionSig) ||
       !Match(image+manageRva,manageSig,sizeof manageSig) ||
       !Match(image+fantasyRva,fantasySig,sizeof fantasySig) ||
       !Match(image+tradeBlockRva,blockSig,sizeof blockSig) ||
       !Match(image+rosterRva,rosterSig,sizeof rosterSig) ||
       !Match(image+retiredRva,previewSig,sizeof previewSig) ||
       !Match(image+combineRva,combineSig,sizeof combineSig) ||
       !Match(image+nflRva,nflSig,sizeof nflSig) ||
       !Match(image+signRva,signSig,sizeof signSig) ||
       !Match(image+tradeRva,tradeSig,sizeof tradeSig) ||
       !Match(image+slotCallRva,slotSig,sizeof slotSig) ||
       !Match(image+slotLabelRva,slotLabelSig,sizeof slotLabelSig) ||
       !Match(image+rfaRva,rfaSig,sizeof rfaSig) ||
       !Match(image+scoutRva,scoutSig,sizeof scoutSig) ||
       !Match(image+ufaRva,ufaSig,sizeof ufaSig) ||
       !Match(image+depthRva,depthSig,sizeof depthSig) ||
       !Match(image+editorRva,editSig,sizeof editSig) ||
       !Match(image+callRva,callSig,sizeof callSig))
        return {S::Pending,L"Waiting for exact depth-chart and editor UI code"};
    depth=reinterpret_cast<Router>(image+depthRva);
    scout=reinterpret_cast<Router>(image+scoutRva);
    ufas=reinterpret_cast<Router>(image+ufaRva);
    rfas=reinterpret_cast<Router>(image+rfaRva);
    editor=reinterpret_cast<Editor>(image+editorRva);
    nflDraft=reinterpret_cast<Router>(image+nflRva);
    signDraft=reinterpret_cast<Router>(image+signRva);
    trade=reinterpret_cast<Router>(image+tradeRva);
    stockSlotLabel=reinterpret_cast<SlotLabel>(image+slotLabelRva);
    tradeBlock=reinterpret_cast<Router>(image+tradeBlockRva);
    roster=reinterpret_cast<Router>(image+rosterRva);
    retired=reinterpret_cast<Router>(image+retiredRva);
    combine=reinterpret_cast<Router>(image+combineRva);
    manage=reinterpret_cast<Router>(image+manageRva);
    fantasy=reinterpret_cast<Router>(image+fantasyRva);
    draftPreview=reinterpret_cast<Router>(image+previewRva);
    coach=reinterpret_cast<Router>(image+coachRva);
    progression=reinterpret_cast<Router>(image+progressionRva);
    if(DetourTransactionBegin()!=NO_ERROR) return {S::Failed,L"Could not prepare depth UI adapter"};
    if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&depth),FilterDepth)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&scout),FilterScouting)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&ufas),FilterUfas)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&rfas),FilterRfas)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&nflDraft),FilterNflDraft)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&signDraft),FilterSignDraft)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&trade),FilterTrade)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&tradeBlock),FilterTradeBlock)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&roster),FilterRoster)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&retired),FilterRetired)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&combine),FilterCombine)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&manage),FilterManagement)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&fantasy),FilterFantasy)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&draftPreview),FilterDraftPreview)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&coach),FilterCoach)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<void**>(&progression),FilterProgression)!=NO_ERROR) {
        DetourTransactionAbort();
        return {S::Failed,L"Could not attach depth UI adapter"};
    }
    struct Call { unsigned char* site; const unsigned char* expected; std::uintptr_t entry; DWORD old=0; bool applied=false; };
    Call changes[]{
        {image+callRva,callSig,reinterpret_cast<std::uintptr_t>(&BuildEditor)},
        {image+slotCallRva,slotSig,reinterpret_cast<std::uintptr_t>(&FormationSlotName)}
    };
    auto restore=[&]() {
        for(auto& x:changes) if(x.applied) {
            DWORD temp=0;
            if(VirtualProtect(x.site,5,PAGE_EXECUTE_READWRITE,&temp)) {
                std::memcpy(x.site,x.expected,5);
                FlushInstructionCache(GetCurrentProcess(),x.site,5);
                VirtualProtect(x.site,5,x.old,&temp);
            }
        }
    };
    for(auto& x:changes) {
        DWORD unused=0;
        if(!VirtualProtect(x.site,5,PAGE_EXECUTE_READWRITE,&x.old)) {
            restore();
            DetourTransactionAbort();
            return {S::Failed,L"Position UI call site was not writable"};
        }
        unsigned char bytes[5]{0xe8};
        auto rel=static_cast<std::uint32_t>(x.entry-reinterpret_cast<std::uintptr_t>(x.site+5));
        std::memcpy(bytes+1,&rel,4);
        std::memcpy(x.site,bytes,5);
        x.applied=true;
        if(!FlushInstructionCache(GetCurrentProcess(),x.site,5) ||
           !VirtualProtect(x.site,5,x.old,&unused)) {
            restore();
            DetourTransactionAbort();
            return {S::Failed,L"Could not apply position UI calls"};
        }
    }
    if(DetourTransactionCommit()!=NO_ERROR) {
        restore();
        return {S::Failed,L"Could not activate position UI adapters"};
    }
    editorReady=true;
    scenesReady=true;
    active=true;
    return {S::Active,L"Depth, editor, rosters, scouting, free agency, draft, trade and formation diagram (test only)"};
}
}

