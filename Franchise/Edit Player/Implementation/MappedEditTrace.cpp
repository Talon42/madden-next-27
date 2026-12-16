#include <intrin.h>
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../Gameplay/Runtime/Diagnostics.h"
#include <detours.h>
#include <cstring>
#include <cwchar>
#include <string>
#include <utility>
#include "MappedEdits.h"

void RecordTopGeometry();
namespace {
using Dispatch = bool(__cdecl*)(unsigned, unsigned, const void*, const void*, void*);
Dispatch original = nullptr, franchise=nullptr;
volatile unsigned* selection=nullptr;
constexpr unsigned char franchiseSig[]={0x0f,0xb7,0x44,0x24,4,0x83,0xf8,0x1b,0x0f,0x87,0xdc,2,0,0,0xff,0x24,0x85,0x30,0x36,0x67,0};
constexpr unsigned char getter[]={0xa1,0x58,0x27,0x91,0,0xc3};
bool installed = false;
constexpr unsigned routerRva=0x24a1a0;
constexpr unsigned char expected[]={0x0f,0xb7,0x44,0x24,0x04,0x48,0x83,0xf8,0x15,0x0f,0x87,0xf4,0x01,0x00,0x00,0xff,0x24,0x85,0xa8,0xa3,0x64,0x00};


constexpr unsigned char querySig[]={0xa1,0x00,0xa6,0xe1,0x00,0x8b,0x15,0x04,0xa6,0xe1,0x00,0x83,0xec,0x0c,0x53,0x8b,0x5c,0x24,0x14,0x55,0x56,0x8b,0xf0,0x0f};

using Query=int(__cdecl*)(void*,const char*,...);
Query query=nullptr;
using UpdateArgs = std::array<unsigned,2*FranchiseEdit::MaxWrites+2>;
template<std::size_t... I>
int InvokeUpdate(const char* sql, const UpdateArgs& args, std::index_sequence<I...>) {
    return query(nullptr,sql,args[I]...);
}
template<std::size_t N=1>
int CallMappedUpdate(std::size_t count,const char* sql,const UpdateArgs& args,bool teamGuard) {
    if(count==N) return teamGuard ? InvokeUpdate(sql,args,std::make_index_sequence<2*N+2>{}) :
        InvokeUpdate(sql,args,std::make_index_sequence<2*N+1>{});
    if constexpr(N<FranchiseEdit::MaxWrites) return CallMappedUpdate<N+1>(count,sql,args,teamGuard);
    return -1;
}




using NativeOverall=int(__cdecl*)(int);
NativeOverall nativeOverall=nullptr;
using NativeCommit=int(__cdecl*)(int);
NativeCommit nativeCommit=nullptr;
bool franchiseSelection=false;
bool franchiseEditor=false;
unsigned editorPlayer=0;

// The native loader and commit both reference this editor workspace.
// Observe it first because it includes bookkeeping alongside player fields.
constexpr unsigned stageRva=0x9af674;
constexpr auto stageSize=FranchiseEdit::StageSize;
unsigned char* stage=nullptr;
FranchiseEdit::Stage initialStage{};
bool captured=false;
using FaceCursor=int(__cdecl*)(unsigned);
FaceCursor prepareFaceCursor=nullptr;
unsigned char* faceCursor=nullptr;
bool faceSnapshot=false;
unsigned openingFace=0,openingTone=0;
bool ReadPlayerFace(unsigned id,unsigned& face,unsigned& tone) {
    constexpr char read[]="select 'xEFP' into \x85 and 'IKSP' into \x85 from 'YALP' where ('DIGP' = \x85)\n";
    face=tone=~0u;
    return query && !query(nullptr,read,&face,&tone,id) && face<=1023 && tone<=7;
}
bool ReadFaceSelection(unsigned category,unsigned row,unsigned& face,unsigned& tone) {
    if (!prepareFaceCursor || !faceCursor || category>2 || row>434) return false;
    const int count=prepareFaceCursor(category);
    if(count<=0 || row>=static_cast<unsigned>(count)) return false;
    auto* index=reinterpret_cast<unsigned short*>(faceCursor+4); // stock cursor current row
    const auto saved=*index;
    *index=static_cast<unsigned short>(row);
    face=tone=~0u;
    constexpr char faceSql[]="fetch from \x8a 'xEFP' into \x82\n";
    constexpr char toneSql[]="fetch from \x8a 'IKSP' into \x82\n";
    unsigned faceId=~0u,toneId=~0u;
    const int faceResult=query(nullptr,faceSql,faceCursor,&faceId);
    *index=static_cast<unsigned short>(row); // a fetch may move the cursor
    const int toneResult=query(nullptr,toneSql,faceCursor,&toneId);
    *index=saved;
    if(faceResult || toneResult || faceId>1023 || toneId>7) return false;
    face=faceId; tone=toneId;
    return true;
}
bool CaptureStage() {
    MEMORY_BASIC_INFORMATION m{};
    if(!stage || !VirtualQuery(stage,&m,sizeof m) || m.State!=MEM_COMMIT ||
       (m.Protect&(PAGE_GUARD|PAGE_NOACCESS)) ||
       stage+stageSize>static_cast<unsigned char*>(m.BaseAddress)+m.RegionSize) return false;
    std::memcpy(initialStage.data(),stage,stageSize);
    return true;
}

template<bool league>
bool __cdecl Record(unsigned selector,unsigned command,const void* a,const void* b,void* c) {
    unsigned screen=selector&65535;
    if(league && screen==7) franchiseSelection=true;
    if(!league && screen==14) franchiseSelection=false;
    if(!league && screen==17 && command==0x80000001) {
        franchiseEditor=franchiseSelection;
        editorPlayer=*selection;
    }
    const bool handled=(league?franchise:original)(selector,command,a,b,c);
    if(!league && screen==17 && command==0x80000001) {
        captured=handled && franchiseEditor && editorPlayer==*selection && CaptureStage();
        faceSnapshot=captured && ReadPlayerFace(editorPlayer,openingFace,openingTone);
    }
    if(!league && screen==17 && command==0x80000002) {
        captured=false;
        faceSnapshot=false;
        franchiseEditor=false;
        franchiseSelection=false;
        editorPlayer=0;
    }
    return handled;
}
}
Gameplay::ModuleResult EditPlayerMenuTraceTick(const Gameplay::ModuleContext& ctx) {
    using Gameplay::ModuleStatus;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6) return {ModuleStatus::Unsupported};
    if(installed) return {ModuleStatus::Active};
    auto* site=ctx.image+routerRva;
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(site,&m,sizeof(m)) || m.State!=MEM_COMMIT || m.AllocationBase!=ctx.image ||
       (m.Protect&(PAGE_GUARD|PAGE_NOACCESS)) || std::memcmp(site,expected,sizeof(expected)))
        return {ctx.startup?ModuleStatus::Pending:ModuleStatus::Failed,L"Verified menu selector signature unavailable"};

    auto* root=ctx.image+0x273340;
    auto* slot=ctx.image+0x512758;
    if(std::memcmp(root,franchiseSig,sizeof franchiseSig) ||
       std::memcmp(ctx.image+0x170a10,getter,sizeof getter) ||
       !VirtualQuery(slot,&m,sizeof m) || m.State!=MEM_COMMIT || (m.Protect!=PAGE_READWRITE && m.Protect!=PAGE_EXECUTE_READWRITE && m.Protect!=PAGE_WRITECOPY && m.Protect!=PAGE_READONLY && m.Protect!=PAGE_EXECUTE_WRITECOPY && m.Protect!=PAGE_EXECUTE_READ) ||
       m.AllocationBase!=ctx.image || reinterpret_cast<unsigned>(slot)!=0x912758u)
        return {ctx.startup?ModuleStatus::Pending:ModuleStatus::Failed,L"Selection trace signatures unavailable"};
    if(!std::memcmp(ctx.image+0x2b5eb0,querySig,sizeof querySig))
        query=reinterpret_cast<Query>(ctx.image+0x2b5eb0);
    else Gameplay::Log(L"League audit: query signature unavailable");
    selection=reinterpret_cast<volatile unsigned*>(slot);
    franchise=reinterpret_cast<Dispatch>(root);
    original=reinterpret_cast<Dispatch>(site);
    if(!query) return {ModuleStatus::Failed,L"Franchise player query signature unavailable"};
    static constexpr unsigned char faceSig[]={0x0f,0xbf,0x05,0xbc,0x67,0x8c,0,0x83,0xec,0x0c,0x56,0x8b,0x74,0x24,0x14,0x3b,0xc6,0xa1,0xa8,0x67};
    if(!std::memcmp(ctx.image+0x24b960,faceSig,sizeof faceSig)) {
        prepareFaceCursor=reinterpret_cast<FaceCursor>(ctx.image+0x24b960);
        faceCursor=ctx.image+0x4c67a8;
    }
    static constexpr unsigned char overallSig[]={0x83,0xec,0x44,0xa1,0xf8,0xf6,0xda,0,0x8b,0x15,0x0c,0xf7,0xda,0,0x8b,0x0d,0xc0,0xf6,0xda,0};
    static constexpr unsigned char calcSig[]={0x8b,0x4c,0x24,4,0xd9,0x05,0x4c,0xa5,0x80,0,0x83,0xf9,0x14,0x0f,0x87,0xc2,4,0,0,0xff};
    if(!std::memcmp(ctx.image+0x24b0a0,overallSig,sizeof overallSig) &&
       !std::memcmp(ctx.image+0x30a750,calcSig,sizeof calcSig))
        nativeOverall=reinterpret_cast<NativeOverall>(ctx.image+0x24b0a0);
    else Gameplay::Log(L"Franchise Edit: player overall calculator not available; ratings disabled");
    if(DetourTransactionBegin()!=NO_ERROR) return {ModuleStatus::Failed};
    if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR ||
       DetourAttach(reinterpret_cast<PVOID*>(&original),Record<false>)!=NO_ERROR ||
       DetourAttach(reinterpret_cast<PVOID*>(&franchise),Record<true>)!=NO_ERROR) {
        DetourTransactionAbort();
        return {ModuleStatus::Failed};
    }
    if(DetourTransactionCommit()!=NO_ERROR) return {ModuleStatus::Failed};
    stage=ctx.image+stageRva;
    installed=true;
    return {ModuleStatus::Active,L"Franchise and standalone editor context"};
}

int __cdecl TestCommit(int mode) {
    if(!installed) return 0;
    if(!franchiseEditor) return nativeCommit(mode);
    if(mode!=1 || !captured || editorPlayer!=*selection) {
        Gameplay::Log(L"Stage audit: no matching editor-open snapshot");
        return 0;
    }
    FranchiseEdit::Stage staged{};
    std::memcpy(staged.data(),stage,stageSize);
    auto plan=FranchiseEdit::PlanEdits(initialStage,staged);
    using FranchiseEdit::Result;
    if (plan.result==Result::Unmapped || plan.result==Result::Invalid || plan.result==Result::BatchTooLarge) {
        wchar_t line[128]{};
        swprintf_s(line,L"Franchise Edit: no changes saved; unsupported staged value at %03X (%u -> %u)",
            static_cast<unsigned>(plan.rejectedOffset),
            FranchiseEdit::Value(initialStage,plan.rejectedOffset & ~std::size_t{3}),
            FranchiseEdit::Value(staged,plan.rejectedOffset & ~std::size_t{3}));
        Gameplay::Log(line);
        return 0;
    }
    if (plan.result==Result::NoChanges) {
        Gameplay::Log(L"Franchise Edit: Done with no player changes");
        return 0;
    }
    const auto player=editorPlayer;
    constexpr char countSql[]="select count(*) into \x82 from 'YALP' where ('DIGP' = \x85)\n";
    unsigned count=0;
    if(!player || !query || query(nullptr,countSql,&count,player) || count!=1) {
        Gameplay::Log(L"Franchise Edit: selected player was not unique");
        return 0;
    }
    if(plan.HasFaceSelection()) {
        unsigned face=0,tone=0;
        if(!faceSnapshot || !ReadFaceSelection(FranchiseEdit::Value(staged,FranchiseEdit::FaceCategoryOffset),
              FranchiseEdit::Value(staged,FranchiseEdit::FaceIndexOffset),face,tone) ||
           !plan.ResolveFace(openingFace,openingTone,face,tone)) {
            Gameplay::Log(L"Franchise Edit: face selection could not be resolved; nothing saved");
            return 0;
        }
#ifndef MADDEN_EDIT_PLAYER_PRODUCTION
        wchar_t faceLog[120]{};
        swprintf_s(faceLog,L"Franchise Edit: mapped face asset %u -> %u, skin %u -> %u",openingFace,face,openingTone,tone);
        Gameplay::Log(faceLog);
#endif
        if(!plan.count) return 0;
    }
    unsigned team=~0u;
    const auto* move=plan.PositionChange();
    if(move) {
        constexpr char readTeam[]="select 'DIGT' into \x85 from 'YALP' where ('DIGP' = \x85) and ('SOPP' = \x85)\n";
        unsigned groupCount=0;
        const unsigned group=FranchiseEdit::PositionGroup(move->before);
        unsigned pair=group;
        for(unsigned i=0;i<FranchiseEdit::PositionCount;++i)
            if(i!=group && FranchiseEdit::PositionGroup(i)==group) pair=i;
        constexpr char countGroup[]="select count(*) into \x82 from 'YALP' where ('DIGT' = \x85) and (('SOPP' = \x85) or ('SOPP' = \x85))\n";
        if(query(nullptr,readTeam,&team,player,move->before) || team<1 || team>32 ||
           query(nullptr,countGroup,&groupCount,team,group,pair) ||
           !FranchiseEdit::CanMovePosition(move->before,move->after,groupCount)) {
            Gameplay::Log(L"Franchise Edit: position change blocked by roster minimums or team verification; nothing saved");
            return 0;
        }
    }
    if(plan.NeedsOverall()) {
        constexpr char read[]="select 'SOPP' into \x85 and 'RVOP' into \x85 from 'YALP' where ('DIGP' = \x85)\n";
        unsigned position=~0u,before=~0u;
        if(!nativeOverall || query(nullptr,read,&position,&before,player) || position>20 ||
           position!=FranchiseEdit::Value(initialStage,FranchiseEdit::PositionOffset) || before!=FranchiseEdit::Value(initialStage,0x038) ||
           !plan.AddOverall(before,static_cast<unsigned>(nativeOverall(1)))) {
            Gameplay::Log(L"Franchise Edit: ratings not saved; live position, starting OVR or native calculation failed validation");
            return 0;
        }
    }
    auto Verify=[&](bool committed) {
        for(std::size_t i=0;i<plan.count;++i) {
            const auto& c=plan.changes[i];
            unsigned value=0;
            const std::string sql=std::string("select '")+c.field->key+
                "' into \x85 from 'YALP' where ('DIGP' = \x85)\n";
            if(query(nullptr,sql.c_str(),&value,player) || value!=(committed?c.after:c.before))
                return false;
        }
        return true;
    };
    if(!Verify(false) || player!=*selection) {
        Gameplay::Log(L"Franchise Edit: no changes saved; live player values differ from the opening snapshot");
        return 0;
    }
    std::string sql="update 'YALP' set ";
    std::array<unsigned,2*FranchiseEdit::MaxWrites+2> args{};
    for(std::size_t i=0;i<plan.count;++i) {
        if(i) sql+=" and ";
        sql+="'"; sql+=plan.changes[i].field->key; sql+="' = \x85";
        args[i]=plan.changes[i].after;
    }
    sql+=" where ('DIGP' = \x85)";
    args[plan.count]=player;
    for(std::size_t i=0;i<plan.count;++i) {
        sql+=" and ('"; sql+=plan.changes[i].field->key; sql+="' = \x85)";
        args[plan.count+1+i]=plan.changes[i].before;
    }
    // For a position edit, guard the team as well as the original position.
    if(move) {
        sql+=" and ('DIGT' = \x85)";
        args[2*plan.count+1]=team;
    }
    sql+="\n";
    if(CallMappedUpdate(plan.count,sql.c_str(),args,move!=nullptr) || !Verify(true)) {
        Gameplay::Log(L"Franchise Edit: the edited player could not be verified after the write");
        return 0;
    }
    wchar_t line[112]{};
    swprintf_s(line,L"Franchise Edit: saved %u guarded player fields (including derived overall if changed)",
        static_cast<unsigned>(plan.count));
    Gameplay::Log(line);
    return 0;

}
void SetCommitTarget(unsigned char* p) { nativeCommit=reinterpret_cast<NativeCommit>(p); }
bool AppearanceTrialActive() { return installed && (franchiseEditor || franchiseSelection); }
