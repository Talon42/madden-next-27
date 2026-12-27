#include "ManualExtension.h"
#include "ExtensionScene.h"
#include "ExtensionDim.h"
#include "../../History/Source/LeagueRecordPanelText.h"
#include <cstdio>
#include <cstring>
namespace ManualExtension {
namespace {
using Query=int(__cdecl*)(int,const char*,...);
using Allocate=void(__cdecl*)(unsigned,unsigned,unsigned,unsigned,unsigned*);
using Bonus=void(__cdecl*)(unsigned,unsigned,unsigned*);
using BonusBound=int(__cdecl*)(unsigned,unsigned,unsigned,unsigned*);
using MoneyFormat=std::uintptr_t(__cdecl*)(unsigned,char*,unsigned);
using UIQuote=void(__cdecl*)(unsigned,unsigned,unsigned,unsigned);
using Preview=int(__cdecl*)(unsigned,unsigned,unsigned,unsigned,unsigned*,unsigned*);
using CapView=int(__cdecl*)(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned*,unsigned*,unsigned*);
using Proposal=int(__cdecl*)(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned*);
using Commit=int(__cdecl*)(unsigned,unsigned);
using Response=int(__cdecl*)(unsigned,unsigned,unsigned);
struct NativeText {unsigned type,length;const char* text;};
static_assert(sizeof(NativeText)==12,"Native x86 string descriptor");
using TextCopy=void(__cdecl*)(NativeText*,const NativeText*);
using TextFormat=void(__cdecl*)(const unsigned char*,NativeText*,const NativeText*,unsigned,const unsigned*);
TextCopy captionCopyStock=nullptr;TextFormat yearFormatStock=nullptr;
Query query=nullptr; Allocate allocate=nullptr; Bonus bonusAlloc=nullptr; BonusBound bonusBound=nullptr; MoneyFormat moneyFormat=nullptr;
UIQuote quoteStock=nullptr; Preview previewStock=nullptr;CapView capStock=nullptr;
Proposal proposalStock=nullptr;Commit commitStock=nullptr;Response responseStock=nullptr;
void* termStock=nullptr;void* capTestStock=nullptr;void* mergeStock=nullptr;void* newsStock=nullptr;
void* sliderCaptionStock=nullptr;void* messageStock=nullptr;void* tableCountStock=nullptr;void* tableCellStock=nullptr;
void* tableCountContinue=reinterpret_cast<void*>(0x563a2f);
void* mergeContinue=reinterpret_cast<void*>(0x734026);void* mergeAbort=reinterpret_cast<void*>(0x734281);
struct Old {Deal deal{};unsigned club=999,pro=999;};
struct UI {unsigned id=Missing,team=999,max=0,error=0,calendarYear=0,scopePhase=999,scopeWeek=999;const unsigned char* sceneBase=nullptr;Old prior{};bool active=false,uncertain=false,regularTable=false,offseasonTable=false;};
struct Work {unsigned id=Missing,team=999,payroll=0;Old prior{};Offer next{};Plan plan{};bool active=false,commitAllowed=false,merged=false,restored=false,failed=false;};
thread_local UI ui{};thread_local Work work{};
thread_local ManualExtensionScene::SceneState sceneState{};
thread_local char text[96]{};
thread_local const unsigned char* observedContractScenes[7]{};
template<typename T> T& Mem(unsigned addr){return *reinterpret_cast<T*>(addr);}
bool SameUI(unsigned id,unsigned team){return Mem<unsigned>(0x8af248)==0 && Mem<unsigned>(0x8af250)==id && Mem<unsigned>(0x8af254)==team;}
bool Visible(){return ui.active&&SameUI(ui.id,ui.team);}
bool RegularTableVisible(){return Visible()&&!ui.uncertain&&ui.regularTable&&sceneState.Visible();}
// Presentation only: exact native formatting buffers -> live type5 text widgets ->
// caller-local resolved renderer RGB. No writes to scene/object/palette/contract.
thread_local ManualExtensionDim::Table dimTable{};
thread_local unsigned dimReports=0;
bool dimEnabled=false;
bool offseasonUiEnabled=false;
void* dimWidgetStock=nullptr;void* dimColorStock=nullptr;
ManualExtensionDim::Scope DimScope(){
    const unsigned slot=ManualExtensionScene::SceneSlot(12,1);
    const bool visible=dimEnabled&&RegularTableVisible()&&ui.sceneBase&&slot<7&&observedContractScenes[slot]==ui.sceneBase;
    return {reinterpret_cast<std::uintptr_t>(ui.sceneBase),ui.id,ui.team,ui.calendarYear,ui.scopePhase,ui.scopeWeek,ui.prior.deal.remaining,
        PreviewCount(ui.prior.deal,Mem<unsigned>(0x9123ac)),visible};
}
bool DimSceneCode(const unsigned char* scene){
    if(!scene)return false;
    static constexpr struct {unsigned at;unsigned char bytes[16];} code[]={
      {0xa3d04,{0x41,0x10,0x1f,0,0,0x80,0x10,0,0,0,0,0x0b,0x10,1,0,0}},
      {0xa3e1b,{0x41,0x10,0xfc,0xff,0xff,0xff,0x1a,0x10,0x8f,0,0,0,0x6f,0x10,0xf7,0xff}},
      {0xa3e34,{0x42,0x41,0x10,0xf8,0xff,0xff,0xff,0x1a,0x10,0xfb,0xff,0xff,0xff,0x1a,0x57,0x6c}},
      {0xa3ed9,{0x41,0x10,0x20,0,0,0x80,0x10,0xfa,0xff,0xff,0xff,0x1a,0x10,0xf7,0xff,0xff}},
      {0xa3f01,{0x41,0x10,0xfa,0xff,0xff,0xff,0x1a,0x10,0xf7,0xff,0xff,0xff,0x1a,0x10,0xfa,0xff}},
      {0x904ed,{0x57,0x7c,1,0,0,0xfc,0xff,0x10,3,0,0,0,0x10,5,0,0}},
      {0x94493,{0x57,0xbc,2,0,0,0xfc,0xff,0x10,3,0,0,0,0x10,5,0,0}}};
    __try{
        for(const auto& p:code)if(std::memcmp(scene+p.at,p.bytes,sizeof p.bytes))return false;
        if(scene[0x90503]!=0x0a||scene[0x944a9]!=0x0a||scene[0xa3e33]!=0x4c||scene[0xa3e2f]!=1)return false;
        return true;
    }__except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
// Native VM active scene array: count +44, entries +48, stride14h;
// group/member words +4/+6 and base +10. Never query or modify UI state.
bool DimContextOwns(std::uintptr_t ctx,std::uintptr_t scene){
    if(!ctx||!scene)return false;
    __try{
        const auto count=*reinterpret_cast<const unsigned*>(ctx+0x44);
        const auto array=*reinterpret_cast<const std::uintptr_t*>(ctx+0x48);
        if(!array||!count||count>128)return false;
        unsigned matches=0;
        for(unsigned i=0;i<count;++i){const auto entry=array+0x14*i;
            const unsigned group=*reinterpret_cast<const unsigned short*>(entry+4),member=*reinterpret_cast<const unsigned short*>(entry+6);
            const auto base=*reinterpret_cast<const std::uintptr_t*>(entry+0x10);
            if(group==12&&member==1){if(base!=scene)return false;++matches;}
            else if(base==scene)return false;
        }
        return matches==1;
    }__except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
bool DimReadText(const char* src,unsigned cap,ManualExtensionDim::Text& t){
    t={};if(!src||!cap||cap>1024)return false;
    __try{for(unsigned i=0;i<cap&&i<sizeof t.bytes;++i){const char c=src[i];t.bytes[i]=c;if(!c){t.len=i;return i!=0;}}}
    __except(EXCEPTION_EXECUTE_HANDLER){return false;}
    return false;
}
void DimBegin(){
    const auto s=DimScope();dimTable.Reset();
    if(ManualExtensionDim::Valid(s)&&DimSceneCode(ui.sceneBase))dimTable.Begin(s);
}
void DimArm(unsigned row,unsigned col,const char* src,unsigned cap,const NativeText* desc){
    const auto s=DimScope();if(!dimTable.Current(s))return;
    ManualExtensionDim::Text t{};
    if(!DimReadText(src,cap,t)){dimTable.Fail();return;}
    dimTable.Arm(s,row,col,reinterpret_cast<std::uintptr_t>(src),reinterpret_cast<std::uintptr_t>(desc),t);
}
void __cdecl DimObserveWidget(const std::uintptr_t* frame,std::uintptr_t vm){
    if(!dimEnabled||!frame||frame[0]!=0x6e4ce7||frame[2]!=3||frame[3]!=1)return;
    const auto s=DimScope();if(!dimTable.Current(s))return;
    const auto obj=frame[1];
    __try{
        const auto ip=vm?*reinterpret_cast<const std::uintptr_t*>(vm+0x10):0;
        const bool tableSetter=ip==s.scene+ManualExtensionDim::HeaderIP||ip==s.scene+ManualExtensionDim::CellIP;
        if(!dimTable.token.valid){if(dimTable.HasObject(obj))dimTable.Fail();return;} // labels/other setters without a format token are not columns
        if(!tableSetter){if(dimTable.HasObject(obj))dimTable.Fail();return;}
        // At native6E4CE4 five arguments were pushed; frame[27] is the
        // interpreter's original [ESP+54h] active scene VM context.
        const auto ctx=frame[27];
        if(!ManualExtensionDim::Within(s.scene,obj,0x28)||!DimContextOwns(ctx,s.scene)||!frame[4]){dimTable.Fail();return;}
        const auto* src=*reinterpret_cast<const NativeText*const*>(frame[4]);
        const auto* dest=*reinterpret_cast<const NativeText*const*>(obj+0x20);
        ManualExtensionDim::Text t{};
        if(!src||!dest||src->type!=1||dest->type!=1||src->length>=1024||dest->length>=1024||
           !DimReadText(src->text,src->length+1,t)||dest->length<t.len){dimTable.Fail();return;}
        if(dimTable.Bind(s,ctx,true,ip,obj,reinterpret_cast<std::uintptr_t>(dest),reinterpret_cast<std::uintptr_t>(src->text),reinterpret_cast<std::uintptr_t>(src),t)&&
           dimTable.Complete(s)&&dimReports<32){++dimReports;Gameplay::LogFormat(L"manual-extension-dim","mapped id=%u old=%u total=%u cells=%u",s.id,s.old,s.total,dimTable.count);}
    }__except(EXCEPTION_EXECUTE_HANDLER){dimTable.Fail();}
}
void __cdecl DimApplyColor(std::uintptr_t* frame,std::uintptr_t obj){
    if(!dimEnabled||!frame||!((frame[0]==0x6dcd9a&&frame[1]==0)||(frame[0]==0x6dce41&&frame[1]==1)))return;
    const auto s=DimScope();if(!dimTable.Complete(s)||!dimTable.HasObject(obj)||!DimContextOwns(dimTable.context,s.scene))return;
    __try{
        if(!ManualExtensionDim::Within(s.scene,obj,0x28))return;
        const auto* desc=*reinterpret_cast<const NativeText*const*>(obj+0x20);
        ManualExtensionDim::Text t{};
        if(!desc||desc->type!=1||desc->length>=1024||!DimReadText(desc->text,desc->length+1,t))return;
        if(dimTable.Locked(s,dimTable.context,true,obj,reinterpret_cast<std::uintptr_t>(desc),t))
            ManualExtensionDim::Attenuate(reinterpret_cast<std::uint32_t*>(frame+2)); // native temporary RGBA arguments ONLY
    }__except(EXCEPTION_EXECUTE_HANDLER){}
}
__declspec(naked) void DimWidgetHook(){__asm{
    pushfd
    pushad
    mov edx,[esp+4]
    lea eax,[esp+36]
    push edx
    push eax
    call DimObserveWidget
    add esp,8
    popad
    popfd
    jmp dword ptr [dimWidgetStock]
}}
__declspec(naked) void DimColorHook(){__asm{
    pushfd
    pushad
    mov edx,[esp+4]
    lea eax,[esp+36]
    push edx
    push eax
    call DimApplyColor
    add esp,8
    popad
    popfd
    jmp dword ptr [dimColorStock]
}}
void ReadRegularTableScope(){
    unsigned season=999,phase=999,week=999;
    ui.regularTable=false;ui.calendarYear=0;ui.scopePhase=999;ui.scopeWeek=999;
    // Keep the exact existing active-season path. Re-sign is a separate
    // quote origin and stage; never generalize the whole offseason.
    if(query(0,"select 'RYES' into \x85 and 'TWES' into \x85 and 'NWES' into \x85 from 'IAES'\n",&season,&phase,&week))return;
    if(!ui.offseasonTable&&ManualExtensionScene::ActiveTeamPhase(season,phase,week)){
        ui.regularTable=true;ui.calendarYear=2026+season;ui.scopePhase=phase;ui.scopeWeek=week;
    }else if(ui.offseasonTable&&offseasonUiEnabled){
        unsigned stage=999,previous=999,mode=999;
        if(!query(0,"select 'ASCM' into \x85 and 'ASPM' into \x85 and 'PYTM' into \x85 from 'NIOM'\n",&stage,&previous,&mode)&&
           ManualExtensionScene::OffseasonReSignPhase(season,phase,week,stage,previous,mode)){
            ui.regularTable=true;ui.calendarYear=2027+season;ui.scopePhase=phase;ui.scopeWeek=week;
        }
    }
}
bool Owner(unsigned team,unsigned& owner){
    constexpr char sql[]="select 'CUFC' into \x82 from 'HCOC' where ('DIGT' = \x85) and ('SPOC' = \x85)\n";
    owner=99;return team<32&&!query(0,sql,&owner,team,0u)&&owner<=1;
}
bool ReadOld(unsigned id,Old& old){
    constexpr char sql[]="select 'DIGT' into \x85 and 'PRYP' into \x85 and 'NOCP' into \x85 and 'LYCP' into \x85 and 'ASCP' into \x85 and 'ASTP' into \x85 and 'OBSP' into \x85 and '0ASP' into \x85 and '1ASP' into \x85 and '2ASP' into \x85 and '3ASP' into \x85 and '4ASP' into \x85 and '5ASP' into \x85 and '6ASP' into \x85 and '0BSP' into \x85 and '1BSP' into \x85 and '2BSP' into \x85 and '3BSP' into \x85 and '4BSP' into \x85 and '5BSP' into \x85 and '6BSP' into \x85 from 'YALP' where ('DIGP' = \x85)\n";
    auto& d=old.deal;
    return id<Missing&&!query(0,sql,&old.club,&old.pro,&d.term,&d.remaining,&d.current,&d.total,&d.bonus,
        &d.base[0],&d.base[1],&d.base[2],&d.base[3],&d.base[4],&d.base[5],&d.base[6],
        &d.guarantee[0],&d.guarantee[1],&d.guarantee[2],&d.guarantee[3],&d.guarantee[4],&d.guarantee[5],&d.guarantee[6],id)&&old.pro<=40;
}
bool ReadPayroll(unsigned team,unsigned& total){
    return team<32&&!query(0,"select 'ASMT' into \x85 from 'MAET' where ('DIGT' = \x85)\n",&total,team);
}
bool BuildOffer(unsigned total,unsigned bonus,unsigned term,unsigned pro,Offer& o){
    o={};o.total=total;o.bonus=bonus;o.term=term;
    if(!term||term>Slots||!total||total>TotalMax||bonus>BonusMax||bonus>total||pro>40)return false;
    allocate(total,bonus,term,pro,o.base);bonusAlloc(bonus,term,o.guarantee);
    return NewValid(o);
}
unsigned AmountBound(unsigned v,unsigned top,unsigned floor){return v<floor?floor:(v>top?top:v);}
bool AdjustMoney(unsigned& total,unsigned& b,unsigned term){
    if(!Visible()||ui.uncertain||!ui.max||term!=Mem<unsigned>(0x9123ac)||!term||term>ui.max)return false;
    const unsigned minTotal=Mem<unsigned>(0x912398),stockMax=Mem<unsigned>(0x91239c),head=NewTotalHeadroom(ui.prior.deal);
    const unsigned top=stockMax<head?stockMax:head;
    if(top<minTotal){ui.error=3;return false;} // native range remains well-formed; no submit.
    const unsigned adjustedTotal=AmountBound(total,top,minTotal);
    unsigned nativeBound=0;
    if(bonusBound(adjustedTotal,term,ui.prior.pro,&nativeBound)){ui.error=2;ui.uncertain=true;return false;}
    const unsigned bonusHead=NewBonusHeadroom(ui.prior.deal),minimumBonus=Mem<unsigned>(0x9123a4);
    unsigned bonusTop=nativeBound<bonusHead?nativeBound:bonusHead;
    if(bonusTop>adjustedTotal)bonusTop=adjustedTotal;
    // Keep the native term-divisible control and do not create a min>max.
    bonusTop-=bonusTop%term;
    const std::uint64_t minRounded=(static_cast<std::uint64_t>(minimumBonus)+term-1)/term*term;
    if(minRounded>bonusTop){ui.error=3;return false;}
    unsigned adjustedBonus=AmountBound(b,bonusTop,static_cast<unsigned>(minRounded));
    adjustedBonus-=adjustedBonus%term;
    if(adjustedBonus<minRounded)adjustedBonus=static_cast<unsigned>(minRounded);
    Mem<unsigned>(0x91239c)=top;Mem<unsigned>(0x9123a8)=bonusTop;
    total=adjustedTotal;b=adjustedBonus;
    Mem<unsigned>(0x912394)=total;Mem<unsigned>(0x9123a0)=b;
    return true;
}
void LimitMoney(){
    if(!Visible()||ui.uncertain||!ui.max)return;
    unsigned total=Mem<unsigned>(0x912394),b=Mem<unsigned>(0x9123a0);
    const unsigned term=Mem<unsigned>(0x9123ac);
    if(!AdjustMoney(total,b,term))return;
    Offer next{};
    if(BuildOffer(total,b,term,ui.prior.pro,next)){
        std::memcpy(reinterpret_cast<void*>(0x91234c),next.base,sizeof next.base);
        std::memcpy(reinterpret_cast<void*>(0x912368),next.guarantee,sizeof next.guarantee);
        if(Append(ui.prior.deal,next).valid&&ui.error==3)ui.error=0;
    }
}
void __cdecl UIQuoteHook(unsigned id,unsigned team,unsigned requested,unsigned mode){
    const auto caller=reinterpret_cast<std::uintptr_t>(_ReturnAddress());
    const bool offseasonEntry=ManualExtensionScene::OffseasonReSignEntry(caller,mode,offseasonUiEnabled);
    const bool entry=ManualExtensionScene::TeamManagementEntry(caller,mode)||offseasonEntry;
    const bool edit=(caller==0x563701||caller==0x56372e)&&mode==0&&ui.regularTable&&ui.id==id&&ui.team==team&&SameUI(id,team);
    dimTable.Reset();
    const auto previousUI=ui;
    const auto previousScene=sceneState;
    sceneState.Reset();
    ui={};
    if(mode!=0||id>=Missing||team>=32){quoteStock(id,team,requested,mode);return;}
    unsigned owner=99;Old prior{};
    const bool owned=Owner(team,owner),read=ReadOld(id,prior);
    if(!owned||!read){ui.id=id;ui.team=team;ui.active=true;ui.uncertain=true;ui.error=2;quoteStock(id,team,requested,mode);return;}
    if(owner!=1||prior.club!=team||!prior.deal.remaining){quoteStock(id,team,requested,mode);return;}
    ui.id=id;ui.team=team;ui.active=true;ui.prior=prior;ui.uncertain=!OldValid(prior.deal);ui.max=AddedMax(prior.deal);
    ui.offseasonTable=offseasonEntry||(edit&&previousUI.offseasonTable);
    if(!ui.uncertain&&(entry||edit))ReadRegularTableScope();
    // Preserve only the same verified screen or pending first load; a term
    // change is not a new scene. Never upgrade a failed clone on an edit.
    if(edit&&ui.regularTable&&ui.offseasonTable==previousUI.offseasonTable&&ui.calendarYear==previousUI.calendarYear&&
       ui.scopePhase==previousUI.scopePhase&&ui.scopeWeek==previousUI.scopeWeek&&
       Same(ui.prior.deal,previousUI.prior.deal)){sceneState=previousScene;ui.sceneBase=previousUI.sceneBase;}
    if(ui.uncertain){ui.error=2;quoteStock(id,team,requested,mode);return;}
    const unsigned allowed=ui.max?ui.max:1;
    if(requested!=15)requested=AmountBound(requested,allowed,1);
    quoteStock(id,team,requested,mode);
    if(Mem<unsigned>(0x9123ac)>allowed||!Mem<unsigned>(0x9123ac))quoteStock(id,team,allowed,mode);
    if(!AllowedTerm(Mem<unsigned>(0x9123ac),allowed)){sceneState.Reset();ui.uncertain=true;ui.error=2;return;}
    Mem<unsigned>(0x9123b0)=1;Mem<unsigned>(0x9123b4)=allowed;
    // Native roster VM successful mode0 quote precedes its 12/1 scene-open.
    // Only initial Team Management entry, never a slider edit, arms a
    // single scoped loader request. Other UI quotes invalidate it.
    if(entry&&ui.regularTable&&!ui.uncertain)sceneState.Arm();
    if(!ui.max){ui.error=1;return;}
    LimitMoney();
}
unsigned __cdecl TermBound(unsigned requested){
    if(!Visible()||ui.uncertain)return requested;
    const unsigned top=ui.max?ui.max:1;
    return AmountBound(requested,top,1);
}
int __cdecl PreviewHook(unsigned id,unsigned total,unsigned bonus,unsigned term,unsigned* a,unsigned* b){
    const auto caller=reinterpret_cast<std::uintptr_t>(_ReturnAddress());
    if((caller==0x563529||caller==0x5637d1)&&Visible()&&!ui.uncertain&&id==ui.id&&a&&b&&term>=1&&term<=7){
        if(caller==0x5637d1&&ui.max&&!AdjustMoney(total,bonus,term)){
            std::memset(a,0,7*sizeof(unsigned));std::memset(b,0,7*sizeof(unsigned));return 0;
        }
        Offer next{};
        if(BuildOffer(total,bonus,term,ui.prior.pro,next)){
            std::memcpy(a,next.base,sizeof next.base);std::memcpy(b,next.guarantee,sizeof next.guarantee);
            if(caller==0x5637d1&&Append(ui.prior.deal,next).valid&&ui.error==3)ui.error=0;
            return 0;
        }
        std::memset(a,0,7*sizeof(unsigned));std::memset(b,0,7*sizeof(unsigned));return 0;
    }
    return previewStock(id,total,bonus,term,a,b);
}
int __cdecl CapViewHook(unsigned team,unsigned id,unsigned total,unsigned bonus,unsigned term,unsigned* hit,unsigned* base,unsigned* b){
    if(reinterpret_cast<std::uintptr_t>(_ReturnAddress())==0x56296b&&Visible()&&!ui.uncertain&&id==ui.id&&team==ui.team)
        return capStock(team,id,0,0,0,hit,base,b);
    return capStock(team,id,total,bonus,term,hit,base,b);
}
void Error(unsigned code,unsigned id,unsigned team,unsigned* status=nullptr){
    ui.error=code;if(status)*status=0x0e;
    responseStock(id,team,0x0e);
    Gameplay::LogFormat(L"manual-extension","refused id=%u club=%u reason=%u without stock replacement",id,team,code);
}
int __cdecl ProposalHook(unsigned id,unsigned team,unsigned total,unsigned bonus,unsigned term,unsigned flag,unsigned tag,unsigned* status){
    if(reinterpret_cast<std::uintptr_t>(_ReturnAddress())!=0x562314||tag||Mem<unsigned>(0x8af248)!=0)return proposalStock(id,team,total,bonus,term,flag,tag,status);
    if(!SameUI(id,team)||(ui.active&&(ui.id!=id||ui.team!=team))){Error(2,id,team,status);return 0;}
    unsigned owner=99;Old old{};
    if(!Owner(team,owner)){ui.id=id;ui.team=team;ui.active=true;ui.uncertain=true;Error(2,id,team,status);return 0;}
    if(owner!=1){
        if(ClassifyRoute(ui.active,work.active,owner,team,team,1)==RefuseStale){Error(2,id,team,status);return 0;}
        return proposalStock(id,team,total,bonus,term,flag,tag,status);
    }
    if(!ReadOld(id,old)){ui.id=id;ui.team=team;ui.active=true;ui.uncertain=true;Error(2,id,team,status);return 0;}
    const auto route=ClassifyRoute(ui.active,work.active,owner,old.club,team,old.deal.remaining);
    if(route==RefuseStale){Error(2,id,team,status);return 0;}
    if(route==StockInactive)return proposalStock(id,team,total,bonus,term,flag,tag,status);
    if(!Visible()||ui.uncertain||!Same(ui.prior.deal,old.deal)||!OldValid(old.deal)){Error(2,id,team,status);return 0;}
    if(!AddedMax(old.deal)){Error(1,id,team,status);return 0;}
    Offer next{};
    if(!BuildOffer(total,bonus,term,old.pro,next)){Error(3,id,team,status);return 0;}
    auto plan=Append(old.deal,next);
    if(!plan.valid){Error(3,id,team,status);return 0;}
    work={};work.id=id;work.team=team;work.prior=old;work.next=next;work.plan=plan;
    if(!ReadPayroll(team,work.payroll)){Error(2,id,team,status);return 0;}
    work.active=true;ui.error=0;
    const int rc=proposalStock(id,team,total,bonus,term,flag,tag,status);
    if(work.failed){Error(4,id,team,status);}
    work.active=false;work.commitAllowed=false;
    return rc;
}
unsigned __cdecl CurrentCharge(const unsigned* frame){
    // 733B1B native compares TEAM.TMSA - old PCSA + proposed hit.
    // On the verified proposal alone, proposed current hit is old PCSA.
    if(!work.active)return 0xffffffffu;
    if(!SameUI(work.id,work.team)||frame[0x60/4]!=work.prior.deal.current){work.failed=true;return 0xffffffffu;}
    return work.prior.deal.current;
}
bool Accepted(unsigned id,unsigned team){
    unsigned total=0,b=0,term=0,status=0;
    constexpr char sql[]="select 'ASTP' into \x85 and 'OBSP' into \x85 and 'NOCP' into \x85 and 'SISP' into \x85 from 'SRLP' where ('DIGP' = \x85) and ('DIGT' = \x85)\n";
    return !query(0,sql,&total,&b,&term,&status,id,team)&&status>=1&&status<=5&&
        total==work.next.total&&b==work.next.bonus&&term==work.next.term;
}
int __cdecl CommitHook(unsigned id,unsigned team){
    if(reinterpret_cast<std::uintptr_t>(_ReturnAddress())!=0x561d6a)return commitStock(id,team);
    if(work.active&&!ApprovalIdentity(work.active,work.failed,work.id,work.team,id,team,SameUI(id,team))){work.failed=true;return 0x22;}
    if(!SameUI(id,team)){
        if(ui.active||work.active){work.failed=true;return 0x22;}
        return commitStock(id,team); // definitively unscoped tag/other UI.
    }
    unsigned owner=99;Old before{};
    if(!Owner(team,owner)){work.failed=true;return 0x22;}
    if(owner!=1){
        if(ClassifyRoute(ui.active,work.active,owner,team,team,1)==RefuseStale){work.failed=true;return 0x22;}
        return commitStock(id,team);
    }
    if(!ReadOld(id,before)){work.failed=true;return 0x22;}
    const auto route=ClassifyRoute(ui.active,work.active,owner,before.club,team,before.deal.remaining);
    if(route==RefuseStale){work.failed=true;return 0x22;}
    if(route==StockInactive)return commitStock(id,team);
    if(!work.active||work.failed||work.id!=id||work.team!=team||!Same(work.prior.deal,before.deal)||before.pro!=work.prior.pro||!Accepted(id,team)){
        work.failed=true;return 0x22; // never replace an unexpired manual deal after invalid context.
    }
    work.commitAllowed=true;work.merged=false;work.restored=false;
    const int rc=commitStock(id,team);
    work.commitAllowed=false;
    Old after{};unsigned payroll=0;
    const bool okay=!rc&&work.merged&&work.restored&&ReadOld(id,after)&&ReadPayroll(team,payroll)&&
        after.club==team&&Same(after.deal,work.plan.combined)&&payroll==work.payroll;
    if(!okay){work.failed=true;Gameplay::LogFormat(L"manual-extension","commit verification failed rc=%d merged=%u restored=%u id=%u team=%u old_pay=%u after_pay=%u",rc,unsigned(work.merged),unsigned(work.restored),id,team,work.payroll,payroll);return 0x22;}
    Gameplay::LogFormat(L"manual-extension","commit_ok id=%u team=%u prior_term=%u prior_remaining=%u added=%u total_remaining=%u prior_hit=%u current_hit=%u old_base=%u old_bonus=%u new_money=%u new_bonus=%u combined_money=%u combined_bonus=%u payroll=%u new_bonus_rounding=%u",
        id,team,before.deal.term,before.deal.remaining,work.next.term,after.deal.remaining,before.deal.current,after.deal.current,work.plan.oldBase,work.plan.oldBonus,work.next.total,work.next.bonus,after.deal.total,after.deal.bonus,payroll,work.plan.newBonusRounding);
    return 0;
}
void ClearRejectedAcceptedRow(){
    // Native 733D85/73548E use the same PGID/club keyed deletion.
    // Only after confirming the exact rejected accepted offer, and
    // never after a possible contract writer, remove this PLRS row.
    if(!work.active||work.merged||!Accepted(work.id,work.team))return;
    const int rc=query(0,"delete from 'SRLP' where ('DIGP' = \x85) and ('DIGT' = \x85)\n",work.id,work.team);
    Gameplay::LogFormat(L"manual-extension","rejected_offer_cleanup player=%u club=%u rc=%d",work.id,work.team,rc);
}
int __cdecl ResponseHook(unsigned id,unsigned team,unsigned status){
    const bool scope=reinterpret_cast<std::uintptr_t>(_ReturnAddress())==0x733e05&&work.active&&status>=1&&status<=5;
    if(!scope)return responseStock(id,team,status);
    if(!ApprovalIdentity(work.active,work.failed,work.id,work.team,id,team,SameUI(id,team))){
        work.failed=true;ui.error=4;ClearRejectedAcceptedRow();return responseStock(id,team,0x0e);
    }
    const int rc=responseStock(id,team,status);
    if(work.failed){
        ClearRejectedAcceptedRow();
        ui.error=4;Mem<unsigned>(0x8af24c)=0x0e;Mem<unsigned char>(0x912384)=0;
    }
    return rc;
}
// Original ESP=frame. Saved PUSHAD register order EDI,ESI,EBP,ESP,
// EBX,EDX,ECX,EAX. Abort before the native PLAY write on mismatch.
int __cdecl Merge(unsigned* frame,unsigned* regs){
    if(!work.commitAllowed)return 0;
    const auto& old=work.prior.deal;const auto& next=work.next;const auto& p=work.plan;
    bool valid=work.active&&p.valid&&SameUI(work.id,work.team)&&
        frame[0xd4/4]==work.id&&frame[0xd8/4]==work.team&&frame[0xdc/4]==next.total&&frame[0xe0/4]==next.bonus&&
        !frame[0xe4/4]&&!frame[0xe8/4]&&regs[0]==next.term&&frame[0x1c/4]==old.remaining&&frame[0x20/4]==old.term&&frame[0x3c/4]==old.current;
    for(unsigned i=0;i<Slots;++i)if(frame[0x8c/4+i]!=old.guarantee[i]||frame[0x70/4+i]!=next.base[i]||frame[0x40/4+i]!=next.guarantee[i])valid=false;
    if(!valid){regs[1]=0x22;work.failed=true;return 2;}
    for(unsigned i=0;i<Slots;++i){frame[0x70/4+i]=p.combined.base[i];frame[0x40/4+i]=p.combined.guarantee[i];}
    frame[0xdc/4]=p.combined.total;frame[0xe0/4]=p.combined.bonus;
    regs[0]=p.combined.remaining;regs[4]=old.current;
    work.merged=true;return 1;
}
void __cdecl Restore(unsigned* frame,unsigned* regs){
    if(work.commitAllowed&&work.merged){
        // Native PLAY/TEAM writes completed. Native news/transaction
        // callbacks shall receive only the actual newly agreed terms.
        frame[0xdc/4]=work.next.total;frame[0xe0/4]=work.next.bonus;regs[0]=work.next.term;
        work.restored=true;
    }
}
const char* __cdecl SliderCaption(unsigned control,unsigned nativeShown,unsigned capacity){
    // Ordinary valid offers use the exact stock "2 Years" text. With
    // seven already remaining the underlying native control is locked
    // at a harmless placeholder1 (native term0 would divide by zero).
    if(control!=2||!Visible()||ui.uncertain||ui.max||nativeShown!=1||capacity<8||capacity>1024)return nullptr;
    return "0 Years"; // no eligible new term, submission still blocked.
}
unsigned __cdecl TableYears(){
    dimTable.Reset();
    if(!RegularTableVisible())return 0xffffffffu;
    DimBegin();
    return PreviewCount(ui.prior.deal,Mem<unsigned>(0x9123ac));
}
int __cdecl TableCell(unsigned row,char* dest,unsigned cap,unsigned index,unsigned caller){
    if(caller!=0x563a54||!RegularTableVisible()||row>2||!dest||!cap||cap>1024)return 0;
    const auto value=PreviewCell(ui.prior.deal,Mem<unsigned>(0x9123ac),
      reinterpret_cast<const unsigned*>(0x91234c),reinterpret_cast<const unsigned*>(0x912368),row,index&0xffffu);
    dest[0]=0; // native 562D90 clears destination before formatting.
    if(value.valid){moneyFormat(value.value,dest,cap);DimArm(row,index&0xffffu,dest,cap,nullptr);}
    return 1;
}
int __cdecl Message(char* dest,unsigned line,unsigned capacity){
    if(!Visible()||!ui.error||!dest||line>2||!capacity||capacity>1024)return 0;
    // Only exceptional extension-safety errors need explicit explanation.
    // Native initial introductory comments and normal negotiation responses
    // are unmodified, even on this manual active extension route.
    if(ui.uncertain||ui.error==2){std::snprintf(text,sizeof text,"%s",line==0?"Cannot verify the current contract.":line==1?"Reopen negotiation and try again.":"No contract changed.");}
    else if(!ui.max||ui.error==1){std::snprintf(text,sizeof text,"%s",line==0?"No extension available.":line==1?"Seven years already remain.":"No new years can be added.");}
    else if(ui.error==4){std::snprintf(text,sizeof text,"%s",line==0?"Extension not confirmed.":line==1?"Reopen contract negotiation to verify.":"No replacement was authorized.");}
    else if(ui.error==3){std::snprintf(text,sizeof text,"%s",line==0?"Offer exceeds contract storage limits.":line==1?"Reduce the new amount or years.":"No replacement was authorized.");}
    else return 0;
    const size_t n=std::strlen(text);if(n>=capacity){if(capacity<=1)return 0;std::memcpy(dest,text,capacity-1);dest[capacity-1]=0;}else std::memcpy(dest,text,n+1);
    return 1;
}
__declspec(naked) void TermHook(){
    __asm {
        pushfd
        pushad
        push esi
        call TermBound
        add esp,4
        mov [esp+4],eax
        popad
        popfd
        jmp dword ptr [termStock]
    }
}
__declspec(naked) void CapTestHook(){
    __asm {
        pushfd
        pushad
        lea eax,[esp+36]
        push eax
        call CurrentCharge
        add esp,4
        cmp eax,-1
        je capDone
        mov [esp],eax
    capDone:
        popad
        popfd
        jmp dword ptr [capTestStock]
    }
}
__declspec(naked) void MergeHook(){
    __asm {
        pushfd
        pushad
        mov ecx,esp
        lea eax,[esp+36]
        push ecx
        push eax
        call Merge
        add esp,8
        cmp eax,1
        je mergeOk
        cmp eax,2
        je mergeFail
        popad
        popfd
        jmp dword ptr [mergeStock]
    mergeOk:
        popad
        popfd
        jmp dword ptr [mergeContinue]
    mergeFail:
        popad
        popfd
        jmp dword ptr [mergeAbort]
    }
}
__declspec(naked) void NewsHook(){
    __asm {
        pushfd
        pushad
        mov ecx,esp
        lea eax,[esp+36]
        push ecx
        push eax
        call Restore
        add esp,8
        popad
        popfd
        jmp dword ptr [newsStock]
    }
}
__declspec(naked) void SliderCaptionHook(){
    __asm {
        pushfd
        pushad
        lea ecx,[esp+36]       // original args: destination, source, capacity
        push dword ptr [ecx+8] // native bounded buffer length
        push edi              // native displayed years
        push esi              // exact selector control index
        call SliderCaption
        add esp,12
        test eax,eax
        jz sliderCaptionDone
        mov [esp+40],eax      // replace only native source string argument
    sliderCaptionDone:
        popad
        popfd
        jmp dword ptr [sliderCaptionStock]
    }
}
__declspec(naked) void MessageHook(){
    __asm {
        pushfd
        pushad
        lea ecx,[esp+36]
        push dword ptr [ecx+8]
        push dword ptr [ecx+4]
        push edi
        call Message
        add esp,12
        test eax,eax
        jnz messageDone
        popad
        popfd
        jmp dword ptr [messageStock]
    messageDone:
        popad
        popfd
        ret
    }
}
__declspec(naked) void TableCountHook(){
    __asm {
        pushfd
        pushad
        call TableYears
        cmp eax,-1
        je stockCount
        mov [esp+24],eax     // saved ECX, native screen result only.
        popad
        popfd
        jmp dword ptr [tableCountContinue]
    stockCount:
        popad
        popfd
        jmp dword ptr [tableCountStock]
    }
}
__declspec(naked) void TableCellHook(){
    __asm {
        pushfd
        pushad
        lea esi,[esp+36]
        push dword ptr [esi]   // original caller return address
        push dword ptr [esi+4] // native word column index
        push edx              // native target capacity
        push ecx              // native destination
        movzx eax,ax
        push eax              // row: bonus, salary, total
        call TableCell
        add esp,20
        test eax,eax
        jnz tableDone
        popad
        popfd
        jmp dword ptr [tableCellStock]
    tableDone:
        popad
        popfd
        ret
    }
}
// Purely synchronous text substitution on two specific native calls.
// The observed stock scene is never written, cloned, or relocated by us.
bool FillTextScope(ManualExtensionScene::TextScope& t,const NativeText* dest,const NativeText* src,bool header,const unsigned* args){
    if(!t.visible||!t.scene||t.scene!=t.observed||!dest||!src)return false;
    // Check exact source descriptor address before attempting any reads.
    if(t.descriptor!=t.scene+(header?ManualExtensionScene::HeaderDescriptor:ManualExtensionScene::CaptionDescriptor))return false;
    __try {
        t.table=*reinterpret_cast<const std::uintptr_t*>(t.scene+0xc);
        t.type=src->type;t.length=src->length;t.text=reinterpret_cast<std::uintptr_t>(src->text);
        t.capacity=dest->length;
        if(!dest->text||t.text!=t.scene+(header?ManualExtensionScene::HeaderText:ManualExtensionScene::CaptionText))return false;
        t.exactText=header?!std::memcmp(src->text,"YEAR %d",8):!std::memcmp(src->text,"Contract",9);
        if(header){if(t.argc!=1||!args)return false;t.ordinal=*args;}
        return true;
    } __except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
void __cdecl CaptionCopyHook(NativeText* dest,const NativeText* src){
    ManualExtensionScene::TextScope t{};
    t.caller=reinterpret_cast<std::uintptr_t>(_ReturnAddress());
    // League Records uses the existing native widget text-copy owner only. No second detour.
    if(const char* label=LeagueRecordHistory::PanelText::Replacement(dest,src,t.caller)){
        const NativeText local{1,static_cast<unsigned>(std::strlen(label)),label};
        captionCopyStock(dest,&local);
        return;
    }
    t.visible=ManualExtensionScene::ExtensionCaptionScope(RegularTableVisible(),ui.offseasonTable);t.observed=reinterpret_cast<std::uintptr_t>(ui.sceneBase);
    t.descriptor=reinterpret_cast<std::uintptr_t>(src);
    if(t.caller==ManualExtensionScene::CaptionCaller&&t.observed&&t.descriptor==t.observed+ManualExtensionScene::CaptionDescriptor){
        t.scene=t.observed;
        if(FillTextScope(t,dest,src,false,nullptr)&&ManualExtensionScene::CaptionAllowed(t)){
            static constexpr char label[]="Extension";
            const NativeText local{1,9,label};
            captionCopyStock(dest,&local);
            Gameplay::Log(L"Manual extension: native scoped Extension caption rendered.");
            return;
        }
    }
    captionCopyStock(dest,src);
}
ManualExtensionScene::ContractScreen FindContractScene(const unsigned char* scene){
    if(scene)for(unsigned i=0;i<7;++i)if(observedContractScenes[i]==scene)return ManualExtensionScene::SlotScreen(i);
    return ManualExtensionScene::ContractScreen::None;
}
bool FillGlobalHeader(ManualExtensionScene::TextScope& t,const NativeText* dest,const NativeText* src,
                      const unsigned* args,ManualExtensionScene::ContractScreen screen){
    const auto g=ManualExtensionScene::Geometry(screen);
    if(screen==ManualExtensionScene::ContractScreen::None||!t.scene||!t.visible||t.argc!=1||
       t.descriptor!=t.scene+g.desc||!dest||!src||!args)return false;
    __try {
        t.table=*reinterpret_cast<const std::uintptr_t*>(t.scene+0xc);
        t.type=src->type;t.length=src->length;t.text=reinterpret_cast<std::uintptr_t>(src->text);
        t.capacity=dest->length;
        if(!dest->text||t.text!=t.scene+g.text)return false;
        t.exactText=!std::memcmp(src->text,g.titleCase?"Year %d":"YEAR %d",8);
        t.ordinal=*args;
        return true;
    } __except(EXCEPTION_EXECUTE_HANDLER){return false;}
}
unsigned ReadCalendarStart(ManualExtensionScene::ContractScreen screen,unsigned ordinal,const unsigned char* scene){
    using Screen=ManualExtensionScene::ContractScreen;
    unsigned season=999,phase=999,week=999,stage=999,mode=999;
    if(query(0,"select 'RYES' into \x85 and 'TWES' into \x85 and 'NWES' into \x85 from 'IAES'\n",&season,&phase,&week)||
       query(0,"select 'ASCM' into \x85 and 'PYTM' into \x85 from 'NIOM'\n",&stage,&mode))return 0;
    const unsigned effective=ManualExtensionScene::EffectiveYear(season,phase,week,stage,mode);
    if(!effective)return 0;
    if(screen==Screen::Info){
        // Native Player Info 64EE9B/64EAE0 both call 570A10, global 912758.
        const unsigned id=Mem<unsigned>(0x912758);
        Old displayed{};
        if(!ReadOld(id,displayed)||displayed.club>=32||!OldValid(displayed.deal))return 0;
        return ManualExtensionScene::InfoStart(effective,displayed.deal.term,displayed.deal.remaining,ordinal);
    }
    if(screen==Screen::RFA)return phase==175?effective:0;
    if(screen!=Screen::Offer||phase==150)return 0;
    const unsigned offerMode=Mem<unsigned>(0x8af248);
    const unsigned term=Mem<unsigned>(0x9123ac);
    if(offerMode>4||!term||term>7)return 0;
    const bool append=Visible();
    const bool combined=append&&RegularTableVisible()&&scene==ui.sceneBase;
    if(append&&ui.uncertain)return 0;
    if(combined){
        if(ordinal>PreviewCount(ui.prior.deal,term))return 0;
    }else if(ordinal>term)return 0;
    // Standard offer Year1 is first offered season. If this is our active
    // append policy but the old+new combined table is not displayed, new
    // money begins after the actual current contract's remaining slots.
    return ManualExtensionScene::OfferStart(effective,append,combined,append?ui.prior.deal.remaining:0,append&&ui.max!=0);
}
void __cdecl CalendarFormatHook(const unsigned char* scene,NativeText* dest,const NativeText* src,unsigned argc,const unsigned* args){
    ManualExtensionScene::TextScope t{};
    t.caller=reinterpret_cast<std::uintptr_t>(_ReturnAddress());
    const auto screen=FindContractScene(scene);
    t.visible=screen!=ManualExtensionScene::ContractScreen::None;
    t.observed=t.visible?reinterpret_cast<std::uintptr_t>(scene):0;
    t.scene=reinterpret_cast<std::uintptr_t>(scene);t.descriptor=reinterpret_cast<std::uintptr_t>(src);t.argc=argc;
    if(t.caller==ManualExtensionScene::HeaderCaller&&t.visible&&argc==1&&
       FillGlobalHeader(t,dest,src,args,screen)&&ManualExtensionScene::GlobalHeaderAllowed(t,screen)){
        const unsigned start=ReadCalendarStart(screen,t.ordinal,scene);
        if(start){
            static constexpr char format[]="%d";
            const NativeText local{1,2,format};
            const unsigned year=start+t.ordinal-1;
            // Original formatter unchanged: exactly one local argument.
            yearFormatStock(scene,dest,&local,1,&year);
            if(RegularTableVisible()&&scene==ui.sceneBase&&t.ordinal>=1&&t.ordinal<=7)
                DimArm(ManualExtensionDim::HeaderRow,t.ordinal-1,dest->text,dest->length+1,dest);
            Gameplay::LogFormat(L"contract-calendar","screen=%u column=%u year=%u",static_cast<unsigned>(screen),t.ordinal,year);
            return;
        }
    }
    yearFormatStock(scene,dest,src,argc,args);
}
struct Pin {unsigned va;unsigned char bytes[12];};
#include "ManualExtensionPins.inc"
bool Match(const unsigned char* image,const Pin& p) {
    const auto* addr=reinterpret_cast<const unsigned char*>(p.va);
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(addr,&m,sizeof m)||m.AllocationBase!=image||m.State!=MEM_COMMIT||(m.Protect&(PAGE_GUARD|PAGE_NOACCESS)))return false;
    const auto delta=reinterpret_cast<std::uintptr_t>(addr)-reinterpret_cast<std::uintptr_t>(m.BaseAddress);
    return sizeof p.bytes<=m.RegionSize&&delta<=m.RegionSize-sizeof p.bytes&&!std::memcmp(addr,p.bytes,sizeof p.bytes);
}
// Text hooks are optional separate transactions. Failure never disables
// verified contract/table hooks or modifies other native text behavior.
bool InstallCaption(const unsigned char* image){
    static constexpr Pin p[]={
       {0x6dd040,{0x8b,0x44,0x24,0x4,0x8b,0x4c,0x24,0x8,0x8b,0x50,0x4,0x53}},
       {0x6dd257,{0xe8,0xe4,0xfd,0xff,0xff,0x56,0xe8,0xfe,0xf4,0xff,0xff,0x83}},
       {0x6dd248,{0x8b,0x4c,0x24,0x1c,0x8b,0x11,0x8b,0x74,0x24,0x10,0x8b,0x46}},
       {0x6e5d4f,{0x8b,0x6d,0x10,0x8b,0x47,0xfc,0x3b,0x45,0x8,0x73,0x11,0x8d}},
       {0x6e1306,{0x8b,0x70,0xc,0x8b,0x48,0x8,0x3,0xf0,0x3b,0xcd,0x89,0x70}}};
    for(const auto& x:p)if(!Match(image,x))return false;
    captionCopyStock=reinterpret_cast<TextCopy>(0x6dd040);
    if(DetourTransactionBegin()!=NO_ERROR)return false;
    if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR||
       DetourAttach(reinterpret_cast<void**>(&captionCopyStock),CaptionCopyHook)!=NO_ERROR){DetourTransactionAbort();return false;}
    return DetourTransactionCommit()==NO_ERROR;
}
bool InstallHeader(const unsigned char* image){
    static constexpr Pin p[]={
       {0x6e3430,{0x8b,0x4c,0x24,0xc,0x85,0xc9,0x74,0x22,0x8b,0x44,0x24,0x8}},
       {0x6e560a,{0xe8,0x21,0xde,0xff,0xff,0x83,0xc4,0x14,0xe9,0x73,0xb,0x0}},
       {0x6e55b5,{0x8b,0x5e,0xc,0x3,0xd8,0x8b,0xcb,0x89,0x5e,0xc,0x8b,0x9}},
       {0x6e1306,{0x8b,0x70,0xc,0x8b,0x48,0x8,0x3,0xf0,0x3b,0xcd,0x89,0x70}}};
    for(const auto& x:p)if(!Match(image,x))return false;
    yearFormatStock=reinterpret_cast<TextFormat>(0x6e3430);
    if(DetourTransactionBegin()!=NO_ERROR)return false;
    if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR||
       DetourAttach(reinterpret_cast<void**>(&yearFormatStock),CalendarFormatHook)!=NO_ERROR){DetourTransactionAbort();return false;}
    return DetourTransactionCommit()==NO_ERROR;
}
bool InstallDim(const unsigned char* image){
    static constexpr Pin p[]={
       {0x6dd1b0,{0x8b,0x44,0x24,0x08,0x83,0xf8,0x0e,0x53,0x56,0x0f,0x87,0xb8}},
       {0x6e4ce4,{0xff,0x14,0xb9,0x83,0xc4,0x14,0xe9,0x9b,0x14,0x00,0x00,0x8b}},
       {0x6dd248,{0x8b,0x4c,0x24,0x1c,0x8b,0x11,0x8b,0x74,0x24,0x10,0x8b,0x46}},
       {0x6976b0,{0x8b,0x4c,0x24,0x04,0x33,0xc0,0x2b,0xc8,0x74,0x1d,0x49,0x74}},
       {0x6dcd95,{0xe8,0x16,0xa9,0xfb,0xff,0x8a,0x06,0x83,0xc4,0x14,0xa8,0x50}},
       {0x6dce3c,{0xe8,0x6f,0xa8,0xfb,0xff,0x0f,0xbe,0x56,0x0e,0x0f,0xbe,0x46}},
       {0x6e4a0b,{0x8b,0x5c,0x24,0x54,0x8b,0x6c,0x24,0x60,0x8b,0x7e,0x0c,0x88}},
       {0x6e2aa0,{0x8b,0x4c,0x24,0x04,0x8b,0x51,0x44,0x33,0xc0,0x85,0xd2,0x76}}};
    for(const auto& x:p)if(!Match(image,x))return false;
    dimWidgetStock=reinterpret_cast<void*>(0x6dd1b0);dimColorStock=reinterpret_cast<void*>(0x6976b0);
    if(DetourTransactionBegin()!=NO_ERROR)return false;
    if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR||
       DetourAttach(&dimWidgetStock,DimWidgetHook)!=NO_ERROR||DetourAttach(&dimColorStock,DimColorHook)!=NO_ERROR){DetourTransactionAbort();return false;}
    return DetourTransactionCommit()==NO_ERROR;
}
bool VerifyOffseasonReSignScope(const unsigned char* image){
    static constexpr Pin p[]={
       {0x66284a,{0xe8,0xa1,0x08,0xf0,0xff,0x83,0xc4,0x10,0x33,0xc0,0x59,0xc3}},
       {0x662839,{0x8b,0x0d,0x24,0x87,0x8c,0x00,0x8b,0x15,0x28,0x87,0x8c,0x00}},
       {0x662a00,{0x8b,0x44,0x24,0x08,0x57,0x66,0x8b,0x38,0xe8,0xf3,0xfd,0xff}},
       {0x662a08,{0xe8,0xf3,0xfd,0xff,0xff,0x8b,0x4c,0x24,0x14,0x89,0x01,0x5f}},
       {0x6517c5,{0xe8,0x26,0x11,0x01,0x00,0x83,0xc4,0x10,0xc3,0x8b,0x44,0x24}},
       {0x673417,{0xe8,0xd4,0xf4,0xfe,0xff,0x83,0xc4,0x10,0xc3,0x8b,0x4c,0x24}},
       {0x6628f0,{0x8b,0x44,0x24,0x04,0x05,0x00,0x00,0x00,0x80,0x83,0xf8,0x16}}};
    for(const auto& x:p)if(!Match(image,x))return false;
    return true;
}
bool Install(const unsigned char* image) {
    if(reinterpret_cast<std::uintptr_t>(image)!=0x400000)return false;
    for(const auto& p:pins)if(!Match(image,p))return false;
    query=reinterpret_cast<Query>(0x6b5eb0);allocate=reinterpret_cast<Allocate>(0x704d30);bonusAlloc=reinterpret_cast<Bonus>(0x704e60);bonusBound=reinterpret_cast<BonusBound>(0x704c90);moneyFormat=reinterpret_cast<MoneyFormat>(0x67b4d0);
    quoteStock=reinterpret_cast<UIQuote>(0x5630f0);previewStock=reinterpret_cast<Preview>(0x7053d0);capStock=reinterpret_cast<CapView>(0x702340);
    proposalStock=reinterpret_cast<Proposal>(0x733d70);commitStock=reinterpret_cast<Commit>(0x735400);responseStock=reinterpret_cast<Response>(0x561d20);
    termStock=reinterpret_cast<void*>(0x56370c);capTestStock=reinterpret_cast<void*>(0x733b1b);mergeStock=reinterpret_cast<void*>(0x733fb6);newsStock=reinterpret_cast<void*>(0x734196);
    sliderCaptionStock=reinterpret_cast<void*>(0x665ce6);messageStock=reinterpret_cast<void*>(0x562470);
    tableCountStock=reinterpret_cast<void*>(0x563a29);tableCellStock=reinterpret_cast<void*>(0x562d90);
    if(DetourTransactionBegin()!=NO_ERROR)return false;
    if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR||
       DetourAttach(reinterpret_cast<void**>(&quoteStock),UIQuoteHook)!=NO_ERROR||
       DetourAttach(reinterpret_cast<void**>(&previewStock),PreviewHook)!=NO_ERROR||
       DetourAttach(reinterpret_cast<void**>(&capStock),CapViewHook)!=NO_ERROR||
       DetourAttach(reinterpret_cast<void**>(&proposalStock),ProposalHook)!=NO_ERROR||
       DetourAttach(reinterpret_cast<void**>(&commitStock),CommitHook)!=NO_ERROR||
       DetourAttach(reinterpret_cast<void**>(&responseStock),ResponseHook)!=NO_ERROR||
       DetourAttach(&termStock,TermHook)!=NO_ERROR||DetourAttach(&capTestStock,CapTestHook)!=NO_ERROR||
       DetourAttach(&mergeStock,MergeHook)!=NO_ERROR||DetourAttach(&newsStock,NewsHook)!=NO_ERROR||
       DetourAttach(&sliderCaptionStock,SliderCaptionHook)!=NO_ERROR||
       DetourAttach(&messageStock,MessageHook)!=NO_ERROR||DetourAttach(&tableCountStock,TableCountHook)!=NO_ERROR||DetourAttach(&tableCellStock,TableCellHook)!=NO_ERROR){DetourTransactionAbort();return false;}
    if(DetourTransactionCommit()!=NO_ERROR)return false;
    const bool caption=InstallCaption(image),header=InstallHeader(image);
    dimEnabled=header&&InstallDim(image);
    offseasonUiEnabled=dimEnabled&&VerifyOffseasonReSignScope(image);
    Gameplay::LogFormat(L"manual-extension","optional native text caption=%u calendar=%u",caption?1u:0u,header?1u:0u);
    Gameplay::LogFormat(L"manual-extension-dim","optional locked-column renderer=%u",dimEnabled?1u:0u);
    Gameplay::LogFormat(L"manual-extension","optional offseason Re-sign combined table=%u",offseasonUiEnabled?1u:0u);
    return true;
}
}
// Called solely by the stock scene-loader observation adapter.
// Only a successful stock 12/1 load enables the combined rows. An
// exact repeated 12/1 load must independently meet the same guards.
bool ConsumeExtensionScene(unsigned group,unsigned scene,unsigned* year) {
    if(group!=12||scene!=1)return false;
    if(sceneState.state!=ManualExtensionScene::Presentation::Await&&
       sceneState.state!=ManualExtensionScene::Presentation::Verified)return false;
    bool valid=year&&Visible()&&!ui.uncertain&&ui.regularTable;
    if(valid){
        unsigned owner=99;Old actual{};
        valid=Owner(ui.team,owner)&&owner==1&&ReadOld(ui.id,actual)&&actual.club==ui.team&&Same(ui.prior.deal,actual.deal);
    }
    if(valid){
        const unsigned expect=ui.calendarYear,phase=ui.scopePhase,week=ui.scopeWeek;
        ReadRegularTableScope();
        valid=ui.regularTable&&ui.calendarYear==expect&&ui.scopePhase==phase&&ui.scopeWeek==week;
    }
    if(!sceneState.Begin(group,scene,valid))return false;
    *year=ui.calendarYear;
    return true;
}
void ObserveContractScene(unsigned group,unsigned scene,const unsigned char* stock){
    if(!stock)return;
    // No allocation/reclamation or scene bytes read here. Pointer identity
    // only; stale address reused by another group is forgotten.
    for(auto& p:observedContractScenes)if(p==stock)p=nullptr;
    const unsigned slot=ManualExtensionScene::SceneSlot(group,scene);
    if(slot<7)observedContractScenes[slot]=stock;
}
bool FinishExtensionScene(const unsigned char* stock){
    dimTable.Reset();
    const bool success=sceneState.Finish(stock!=nullptr);
    ui.sceneBase=success?stock:nullptr;
    return success;
}
}

