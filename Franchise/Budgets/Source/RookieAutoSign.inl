// Included inside RookieScaleTrial's private namespace after PickPrice.
// All actual financial writes go through the existing manual rookie route.
// No direct save-table, roster-release, cap, or CPU-control modifications.
namespace AutoSign {
using Validate=int (__cdecl*)(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned*);
using Accept=int (__cdecl*)(unsigned,unsigned,unsigned,unsigned,unsigned);
using Predicate=unsigned char (__cdecl*)();
Validate validate=nullptr;
Accept accept=nullptr;
Predicate stockPredicate=nullptr;
using Assist=unsigned char (__cdecl*)(unsigned);
Assist stockAssist=nullptr;
void* stockSelected=nullptr;
unsigned chosenTeam=999,chosenTeamIndex=999;bool selectedPending=false,selectedBlocked=false;
bool hooksReady=false,sceneArmed=false;
unsigned char* sceneBase=nullptr;
thread_local bool running=false;
constexpr unsigned Missing=32767;
struct Row { unsigned player=Missing,team=999,club=999,term=999,remaining=999,total=0,bonus=0,hit=0; };
struct Owner { unsigned human=999,cpu=999; };
struct Result { unsigned signedCount=0,blocked=0;bool uncertain=false; };
constexpr char stageSQL[]="select 'TWES' into \x85 and 'NWES' into \x85 from 'IAES'\n";
constexpr char taskSQL[]="select 'ASCM' into \x85 from 'NIOM'\n";
constexpr char ownerSQL[]="select 'CUFC' into \x82 and 'PDFC' into \x82 from 'HCOC' where ('DIGT' = \x85) and ('SPOC' = \x85)\n";
constexpr char pickCountSQL[]="select count(*) into \x84 from 'LPRD' where ('MNPD' = \x85)\n";
constexpr char pickSQL[]="select 'DIGP' into \x85 and 'MTRD' into \x85 from 'LPRD' where ('MNPD' = \x85)\n";
constexpr char playerSQL[]="select 'DIGT' into \x85 and 'NOCP' into \x85 and 'LYCP' into \x85 and 'ASTP' into \x85 and 'OBSP' into \x85 and 'ASCP' into \x85 from 'YALP' where ('DIGP' = \x85)\n";
constexpr char pendingSQL[]="select count(*) into \x84 from 'SORD' where ('DIGP' = \x85)\n";
constexpr char payrollSQL[]="select 'ASMT' into \x85 from 'MAET' where ('DIGT' = \x85)\n";
constexpr char teamSQL[]="select 'ANST' into \x88 from 'MAET' where ('DIGT' = \x85)\n";
constexpr char countSQL[]="select count(*) into \x84 from 'YALP' where ('DIGT' = \x85)\n";
bool Scope(){
    unsigned phase=999,week=999,stage=999;
    return hooksReady&&query&&!query(0,stageSQL,&phase,&week)&&
       !query(0,taskSQL,&stage)&&phase==175&&week==22&&stage==20;
}
bool Owners(Owner (&owners)[32]){
    bool human=false;
    for(unsigned t=0;t<32;++t){
        auto& o=owners[t];
        if(query(0,ownerSQL,&o.human,&o.cpu,t,0u)||o.human>1||o.cpu>1)return false;
        // Atypical unassisted CPU-owned teams must retain stock warning paths.
        if(!o.human&&!o.cpu)return false;
        human|=o.human==1;
    }
    return human;
}
bool ReadPlayer(Row& p){
    return p.player<Missing&&!query(0,playerSQL,&p.club,&p.term,&p.remaining,
        &p.total,&p.bonus,&p.hit,p.player);
}
bool ReadAll(Row (&rows)[224]){
    for(unsigned slot=0;slot<224;++slot){
        auto& p=rows[slot];
        unsigned short count=0xffff;
        if(query(0,pickCountSQL,&count,slot)||count!=1||query(0,pickSQL,&p.player,&p.team,slot)||p.team>=32||!ReadPlayer(p))return false;
        for(unsigned j=0;j<slot;++j)if(rows[j].player==p.player)return false;
    }
    return true;
}
bool Already(const Row& p){return p.club==p.team&&p.term==4&&p.remaining==4&&p.total&&p.hit;}
bool DraftUnsigned(const Row& p){return p.club==1015&&!p.term&&!p.remaining;}
bool Pending(unsigned player){
    unsigned short count=0xffff;
    return query(0,pendingSQL,&count,player)||count!=0;
}
unsigned RoundedCap(unsigned cap,unsigned unit){
    return unit?static_cast<unsigned>((std::uint64_t(cap)+unit/2)/unit):0;
}
struct Need { unsigned team=999,slots=0;std::uint64_t dollars=0; };
// One quote helper for both the warning and the batch plan. Native 704D30
// returns the actual base schedule and 704E60 splits the divisible bonus.
struct QuoteRow { unsigned player=Missing,total=0,bonus=0,charge=0; };
bool ExactQuote(unsigned player,QuoteRow& q){
    const auto d=PickPrice(player);
    if(!d.total||d.total>262143||d.bonus>d.total||d.bonus>131071||d.bonus%4)return false;
    unsigned a[7]{};allocate(d.total,d.bonus,4,0,a);
    for(unsigned i=0;i<4;++i)if(!a[i]||a[i]>65535||a[i]+d.bonus/4>131071)return false;
    q={player,d.total,d.bonus,a[0]+d.bonus/4};return true;
}
bool RemainingNeed(Need& need,unsigned target=999,bool* clear=nullptr){
    if(clear)*clear=false;
    Owner owners[32]{};Row rows[224]{};
    unsigned cap=0,unit=0,remaining[32]{};
    std::uint64_t charge[32]{};
    if(!Scope()||!Owners(owners)||!ReadAll(rows)||query(0,kCapQuery,&cap,&unit)||unit!=10000)return false;
    const unsigned limit=RoundedCap(cap,unit);
    for(auto& p:rows){
        if(!owners[p.team].human||(target<32&&p.team!=target)||Already(p))continue;
        if(!DraftUnsigned(p))return false;
        QuoteRow q{};if(!ExactQuote(p.player,q))return false;
        charge[p.team]+=q.charge;++remaining[p.team];
    }
    for(unsigned t=0;t<32;++t){
        if(!remaining[t]||(target<32&&t!=target))continue;
        unsigned payroll=0;unsigned short count=0xffff;
        if(query(0,payrollSQL,&payroll,t)||query(0,countSQL,&count,t)||count>55)return false;
        const std::uint64_t combined=std::uint64_t(payroll)+charge[t];
        const auto dollars=combined>limit?(combined-limit)*unit:0;
        const unsigned slots=count+remaining[t]>55?count+remaining[t]-55:0;
        if(dollars||slots){need={t,slots,dollars};return true;}
    }
    if(clear)*clear=true;
    return false; // no calculable cap or roster shortage
}
void PrettyMoney(std::uint64_t amount,char (&out)[24]){
    char rev[24]{};unsigned j=0,digits=0;
    do{
        if(digits&&digits%3==0)rev[j++]=',';
        rev[j++]=static_cast<char>('0'+amount%10);amount/=10;++digits;
    }while(amount&&j<sizeof rev-1);
    unsigned k=0;while(j)out[k++]=rev[--j];out[k]=0;
}
void FormatNeed(const Need& need,char (&one)[64],char (&two)[48]){
    char money[24]{};PrettyMoney(need.dollars,money);
    one[0]=two[0]=0;
    if(need.dollars)std::snprintf(one,sizeof one,"$%s CAP ROOM NEEDED TO SIGN DRAFT PICKS",money);
    if(need.slots){
        char* target=need.dollars?two:one;const auto size=need.dollars?sizeof two:sizeof one;
        std::snprintf(target,size,"%u ROSTER SLOT%s NEEDED TO SIGN DRAFT PICKS",need.slots,need.slots==1?"":"S");
    }
}
void RefreshWarning(unsigned target=999,bool generic=false,bool signPrompt=false){
    if(!sceneBase)return;
    MEMORY_BASIC_INFORMATION mem{};
    if(!VirtualQuery(sceneBase,&mem,sizeof mem)||mem.State!=MEM_COMMIT||mem.Protect!=PAGE_READWRITE||
       RookieAutoSignScene::PatchedSize>mem.RegionSize-static_cast<std::size_t>(sceneBase-static_cast<unsigned char*>(mem.BaseAddress)))return;
    Need need{};char one[64]{},two[48]{};bool clear=false;
    if(!generic&&RemainingNeed(need,target,&clear)){
        FormatNeed(need,one,two);
        Gameplay::LogFormat(L"rookie-auto-sign","need club=%u cap_dollars=%llu roster_slots=%u",need.team,
            static_cast<unsigned long long>(need.dollars),need.slots);
    }else{
        std::snprintf(one,sizeof one,"%s",signPrompt&&clear?"USE SIGN PLAYERS TO SIGN REMAINING DRAFT PICKS":RookieAutoSignScene::New1);
        std::snprintf(two,sizeof two,"%s",RookieAutoSignScene::New2);
    }
    if(!RookieAutoSignScene::RuntimeWarning(sceneBase,RookieAutoSignScene::PatchedSize,one,two))
        Gameplay::LogComponent(L"rookie-auto-sign",L"Exact warning text state unavailable; original safe Cancel warning retained.");
}
// Build the entire selected club (or every human club during a confirmed
// Skip All loop) before accepting even one deal. Keep the exact stock
// read/validate/accept core used by the independently tested batch route.
struct BatchEntry { unsigned team=999;QuoteRow q{}; };
struct BatchTeam { unsigned payroll=0;unsigned short count=0;unsigned n=0;std::uint64_t charge=0; };
struct BatchPlan { BatchEntry picks[224]{};BatchTeam teams[32]{};unsigned n=0,cap=0,unit=0; };
bool PlanBatch(unsigned target,BatchPlan& plan,Result& r){
    Owner owners[32]{};Row rows[224]{};
    if(!Owners(owners)||(target<32&&!owners[target].human)||!ReadAll(rows)||
       query(0,kCapQuery,&plan.cap,&plan.unit)||plan.unit!=10000){r.uncertain=true;return false;}
    for(auto& p:rows){
        if(!owners[p.team].human||(target<32&&p.team!=target)||Already(p))continue;
        ++r.blocked;QuoteRow q{};
        if(!DraftUnsigned(p)||Pending(p.player)||!ExactQuote(p.player,q)){r.uncertain=true;continue;}
        plan.picks[plan.n++]={p.team,q};auto& t=plan.teams[p.team];++t.n;t.charge+=q.charge;
    }
    if(r.uncertain)return false;
    const unsigned limit=RoundedCap(plan.cap,plan.unit);
    for(unsigned club=0;club<32;++club){
        auto& t=plan.teams[club];if(!t.n)continue;
        if(query(0,payrollSQL,&t.payroll,club)||query(0,countSQL,&t.count,club)||t.count>55){r.uncertain=true;return false;}
        if(std::uint64_t(t.payroll)+t.charge>limit||unsigned(t.count)+t.n>55)return false;
    }
    // All owners' aggregate constraints pass before any native validation.
    for(unsigned i=0;i<plan.n;++i){
        const auto& p=plan.picks[i];const auto& q=p.q;unsigned status=0;
        if(validate(q.player,p.team,q.total,q.bonus,4,1,&status)||status!=1){r.uncertain=true;return false;}
    }
    return true;
}
bool VerifyBatch(const BatchPlan& plan){
    unsigned cap=0,unit=0;Owner owners[32]{};Row rows[224]{};
    if(!Scope()||!Owners(owners)||!ReadAll(rows)||query(0,kCapQuery,&cap,&unit)||cap!=plan.cap||unit!=plan.unit)return false;
    for(unsigned club=0;club<32;++club){
        const auto& t=plan.teams[club];if(!t.n)continue;
        unsigned current=0;unsigned short count=0xffff;
        if(!owners[club].human||query(0,payrollSQL,&current,club)||current!=t.payroll||query(0,countSQL,&count,club)||count!=t.count)return false;
    }
    for(unsigned i=0;i<plan.n;++i){
        const auto& p=plan.picks[i];const auto& q=p.q;QuoteRow refreshed{};
        const Row* row=nullptr;for(const auto& r:rows)if(r.player==q.player){row=&r;break;}
        if(!row||row->team!=p.team||!DraftUnsigned(*row)||Pending(q.player)||!ExactQuote(q.player,refreshed)||
           refreshed.total!=q.total||refreshed.bonus!=q.bonus||refreshed.charge!=q.charge)return false;
    }
    return true;
}
void CommitBatch(BatchPlan& plan,Result& r){
    // Native 72C170 has independent PLAY/TEAM/auxiliary writes. Preflight
    // eliminates deterministic partial batches, not unproven I/O rollback.
    for(unsigned i=0;i<plan.n;++i){
        const auto& e=plan.picks[i];const auto& q=e.q;auto& t=plan.teams[e.team];
        if(accept(q.player,e.team,q.total,q.bonus,4)){r.uncertain=true;break;}
        Row p{};p.player=q.player;p.team=e.team;
        unsigned afterPayroll=0;unsigned short afterCount=0xffff;
        if(!ReadPlayer(p)||!Already(p)||p.total!=q.total||p.bonus!=q.bonus||p.hit!=q.charge||
           query(0,payrollSQL,&afterPayroll,e.team)||afterPayroll!=t.payroll+q.charge||
           query(0,countSQL,&afterCount,e.team)||afterCount!=t.count+1){r.uncertain=true;break;}
        t.payroll=afterPayroll;t.count=afterCount;++r.signedCount;--r.blocked;
    }
}
Result RunBatch(unsigned target,bool skip){
    Result r{};
    if((!skip&&(target>=32||!sceneArmed))||(skip&&target!=999)||running||!Scope()){r.uncertain=true;return r;}
    running=true;BatchPlan plan{};
    if(PlanBatch(target,plan,r)){
        if(!VerifyBatch(plan))r.uncertain=true;
        else CommitBatch(plan,r);
    }
    running=false;
    Gameplay::LogFormat(L"rookie-auto-sign","draft batch skip=%u plan=%u signed=%u blocked=%u uncertain=%u",
        skip?1u:0u,plan.n,r.signedCount,r.blocked,r.uncertain?1u:0u);
    return r;
}
Result Attempt(unsigned target){return RunBatch(target,false);}
// Confirmed Skip All schedule loop invokes a new scene-scoped native
// callback before stock ID3 closes the current task. Unlike the manual
// button this preflights every user team before signing any of them.
using ScheduleDispatch=unsigned char (__cdecl*)(unsigned,void*,unsigned,unsigned*);
ScheduleDispatch stockSchedule=nullptr;
bool skipReady=false;unsigned char* skipBase=nullptr;
bool SkipMemory(){
    if(!skipReady||!skipBase)return false;
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(skipBase,&m,sizeof m)||m.State!=MEM_COMMIT||m.Protect!=PAGE_READWRITE)return false;
    const auto offset=static_cast<std::size_t>(skipBase-static_cast<unsigned char*>(m.BaseAddress));
    return offset<=m.RegionSize&&RookieSkipScene::PatchedSize<=m.RegionSize-offset&&
           RookieSkipScene::Relocated(skipBase,RookieSkipScene::PatchedSize);
}
bool SkipEligible(){skipBase=nullptr;return hooksReady&&skipReady;}
void SkipActivated(unsigned char* scene){skipBase=scene;}
void SkipWarning(){
    if(!SkipMemory())return;
    Need need{};char one[64]{},two[48]{};
    if(RemainingNeed(need))FormatNeed(need,one,two);
    else std::snprintf(one,sizeof one,"SIGN DRAFT PICKS BEFORE ADVANCING");
    if(!RookieSkipScene::Warning(skipBase,RookieSkipScene::PatchedSize,one,two))
        Gameplay::LogComponent(L"rookie-auto-sign",L"Skip warning text state unavailable; stop before task advance.");
}
bool SkipGate(){
    if(!SkipMemory()||!RookieSkipScene::Restore(skipBase,RookieSkipScene::PatchedSize))return false;
    unsigned stage=999;
    if(!query||query(0,taskSQL,&stage)){SkipWarning();return false;}
    // Other tasks preserve stock native behavior and receive no mutations.
    if(stage!=20)return true;
    if(!Scope()){SkipWarning();return false;}
    const auto r=RunBatch(999,true);
    if(r.blocked||r.uncertain){SkipWarning();return false;}
    return true; // all human draft picks are now signed; stock CPU loop is safe
}
unsigned char __cdecl ScheduleHook(unsigned id,void* args,unsigned context,unsigned* result){
    if(skipReady&&skipBase&&(id==0x80000013||id==0x80000014)&&result){
        if(id==0x80000013)*result=SkipGate()?1u:0u;
        else {*result=0;if(SkipMemory())RookieSkipScene::Restore(skipBase,RookieSkipScene::PatchedSize);}
        return 1;
    }
    return stockSchedule(id,args,context,result);
}
// Read-only interactive gate: entry/advance never signs human players.
// A positive result preserves the task and requires explicit Sign Players > Yes.
bool CheckAdvance(){
    Owner owners[32]{};Row rows[224]{};
    if(!Scope()||!Owners(owners)||!ReadAll(rows)){RefreshWarning(999,true);return true;}
    bool unsignedPick=false,uncertain=false;
    for(auto& p:rows){
        if(!owners[p.team].human||Already(p))continue;
        unsignedPick=true;
        if(!DraftUnsigned(p)||Pending(p.player))uncertain=true;
    }
    if(unsignedPick){RefreshWarning(999,uncertain,true);return true;}
    return false;
}
// Native Sign Draft Picks VM advance predicate. This is before the modal
// or native transaction teardown. The companion scene redirects the two
// destructive warning selections to native Cancel.
unsigned char __cdecl AdvanceHook(){
    if(!sceneArmed||!Scope()||reinterpret_cast<std::uintptr_t>(_ReturnAddress())!=0x6412e2)
        return stockPredicate();
    if(selectedPending){selectedPending=false;return selectedBlocked?1:0;}
    return CheckAdvance()?1:stockPredicate();
}
// Read the exact native UI cursor and restore its selector afterwards.
// The selected team and selected row must agree before any signing.
bool CursorTeam(unsigned index,std::uintptr_t cursor,std::uintptr_t population,
                const char* sql,unsigned& team){
    if(index>=*reinterpret_cast<const volatile unsigned*>(population))return false;
    auto* at=reinterpret_cast<volatile unsigned short*>(cursor+4);
    const unsigned short old=*at;*at=static_cast<unsigned short>(index);
    team=999;
    const auto e=query(0,sql,reinterpret_cast<void*>(cursor),&team);
    *at=old;
    return !e&&team<32;
}
bool Human(unsigned team){Owner owners[32]{};return team<32&&Owners(owners)&&owners[team].human==1;}
unsigned char __cdecl AssistHook(unsigned index){
    if(sceneArmed&&Scope()&&reinterpret_cast<std::uintptr_t>(_ReturnAddress())==0x6412cb){
        chosenTeam=999;chosenTeamIndex=999;unsigned team=999;
        if(CursorTeam(index,0x8c6000,0xda3f1c,"fetch from \x8a 'MAET'.'DIGT' into \x82\n",team)&&Human(team)){
            chosenTeam=team;chosenTeamIndex=index;return 0;
        }
    }
    return stockAssist(index);
}
int __cdecl SelectedAction(unsigned,std::uintptr_t caller){
    if(!sceneArmed||!Scope()||caller!=0x64128c)return 0;
    selectedPending=true;selectedBlocked=true;
    unsigned team=999;
    if(chosenTeam<32&&CursorTeam(chosenTeamIndex,0x8c6000,0xda3f1c,
        "fetch from \x8a 'MAET'.'DIGT' into \x82\n",team)&&team==chosenTeam&&Human(team)){
        auto r=Attempt(team);
        selectedBlocked=r.blocked||r.uncertain;
        if(selectedBlocked)RefreshWarning(team);
    }else RefreshWarning(chosenTeam,true);
    chosenTeam=999;chosenTeamIndex=999;
    return 1;
}
#ifndef ROOKIE_AUTOSIGN_MOCK_TEST
__declspec(naked) void SelectedHook(){
    __asm {
        pushfd
        pushad
        push dword ptr [esp+36]
        push edi
        call SelectedAction
        add esp,8
        test eax,eax
        jz stock
        popad
        popfd
        ret
    stock:
        popad
        popfd
        jmp dword ptr [stockSelected]
    }
}
#endif
bool Eligible(){
    sceneArmed=false;sceneBase=nullptr;chosenTeam=999;chosenTeamIndex=999;selectedPending=false;selectedBlocked=false;
    if(!Scope())return false;
    Owner own[32]{};Row rows[224]{};
    return Owners(own)&&ReadAll(rows);
}
void Activated(unsigned char* scene){
    sceneBase=scene;
    sceneArmed=true;
}
}
