// Opt-in desktop trial, called from the existing franchise depth-chart module.
namespace SpecialistTrial {
using Cut=int(__cdecl*)(unsigned,unsigned,unsigned,unsigned*);
using Need=int(__cdecl*)(unsigned,unsigned,void*,void*,void*,void*,void*);
using Release=int(__cdecl*)(unsigned,unsigned);
using Close=int(__cdecl*)(Cursor*);
Cut stockCut=nullptr;
Need stockNeed=nullptr;
Release release=nullptr;
Close close=nullptr;
bool busy=false,disabled=false,armed=false;
struct Specialist {unsigned id,ovr; bool unavailable;};
struct FreePolicy {
    static int Extra(const Specialist* a,unsigned n) {
        int keep=-1,drop=-1;
        for(unsigned i=0;i<n;++i) if(!a[i].unavailable) {
            if(keep<0 || a[i].ovr>a[keep].ovr ||
               (a[i].ovr==a[keep].ovr && a[i].id<a[keep].id)) keep=static_cast<int>(i);
            if(drop<0 || a[i].ovr<a[drop].ovr ||
               (a[i].ovr==a[drop].ovr && a[i].id>a[drop].id)) drop=static_cast<int>(i);
        }
        return keep==drop ? -1 : drop;
    }
};
constexpr char countRoster[]="select count(*) into \x82 from 'YALP' where ('DIGT' = \x85)\n";
constexpr char openPlayer[]="declare \x8a cursor for select * from 'YALP' where ('DIGT' = \x85) and ('SOPP' = \x82)\n";
constexpr char fetchPlayer[]="fetch from \x8a 'DIGP' into \x85 and 'RVOP' into \x85\n";
constexpr char countInjury[]="select count(*) into \x82 from 'YJNI' where ('DIGP' = \x85) and ('DIGT' = \x85)\n";
constexpr char readInjury[]="select 'LJNI' into \x85 and 'RINI' into \x85 from 'YJNI' where ('DIGP' = \x85) and ('DIGT' = \x85)\n";
constexpr char owner[]="select 'CUFC' into \x82 and 'RRFC' into \x82 from 'HCOC' where ('DIGT' = \x85) and ('SPOC' = \x82)\n";
constexpr char rosterPlayer[]="select 'DIGT' into \x85 from 'YALP' where ('DIGP' = \x85)\n";

bool Cpu(unsigned team) {
    unsigned human=99,cpu=99;
    return team<32 && !query(nullptr,owner,&human,&cpu,team,0) && human==0 && cpu==1;
}
bool Read(unsigned team,unsigned pos,Specialist (&a)[12],unsigned& n) {
    Cursor c{0,0,0xffffffffu,0};
    n=0;
    int rc=query(nullptr,openPlayer,&c,team,pos);
    if(!rc) for(;;) {
        unsigned id=0x7fff,ovr=999;
        rc=query(nullptr,fetchPlayer,&c,&id,&ovr);
        if(rc) break;
        if(id>=0x7fff||ovr>99||n>=12) {rc=-1;break;}
        a[n++]={id,ovr,false};
    }
    const int closed=c.handle?close(&c):0;
    if(closed||(rc!=0x14&&rc!=0x15&&rc!=0x17)) return false;
    for(unsigned i=0;i<n;++i) {
        unsigned found=0,length=999,ir=99;
        if(query(nullptr,countInjury,&found,a[i].id,team)||found>1)return false;
        if(found) {
            if(query(nullptr,readInjury,&length,&ir,a[i].id,team)||length>255||ir>1)return false;
            a[i].unavailable=(length!=0||ir!=0);
        }
    }
    return true;
}
unsigned Normalize(unsigned team,unsigned budget,bool maintenance) {
    if(!Cpu(team))return 0;
    // Sum the actual grouped PPIR floor; 44 is not a fixed roster rule.
    // Reject uninitialized or implausible native vectors without releasing.
    using Minimum=void(__cdecl*)(unsigned,unsigned*);
    unsigned minimum[17]{},floor=0;
    reinterpret_cast<Minimum>(image+0x31de30)(1,minimum);
    for(unsigned n:minimum) {
        if(n>55)return 0;
        floor+=n;
    }
    if(floor<44||floor>55)return 0;
    unsigned count=0;
    if(query(nullptr,countRoster,&count,team)||count>64||count<=floor)return 0;
    unsigned cut=0;
    for(unsigned pos=19;pos<=20&&cut<budget;++pos) while(cut<budget && count>floor) {
        Specialist a[12]{};
        unsigned n=0;
        if(!Read(team,pos,a,n))return cut;
        const int i=FreePolicy::Extra(a,n);
        if(i<0)break;
        const unsigned id=a[i].id;
        unsigned signedTeam=1023;
        if(query(nullptr,rosterPlayer,&signedTeam,id)||signedTeam!=team) return cut;
        const int rc=release(id,team);
        unsigned newTeam=1023;
        if(rc||query(nullptr,rosterPlayer,&newTeam,id)||newTeam!=1009) {
            disabled=true;
            Gameplay::LogFormat(L"specialists-trial","Release not verified: team=%u player=%u rc=%d team-now=%u; trial suspended.",team,id,rc,newTeam);
            return cut;
        }
        --count;
        ++cut;
        Gameplay::LogFormat(L"specialists-trial","CPU team=%u position=%u released extra player=%u OVR=%u (%s).",team,pos,id,a[i].ovr,maintenance?"maintenance":"cut priority");
    }
    return cut;
}
bool ActiveWeek(const WeekState& now) {
    return !now.rc && (now.phase==0||now.phase==25) && now.week<18;
}
bool Phase() {return ActiveWeek(Snapshot());}
void Sweep(const char* from,bool report) {
    if(!armed||busy||disabled)return;
    const auto now=Snapshot();
    if(!ActiveWeek(now))return;
    busy=true;
    unsigned cuts=0;
    for(unsigned club=0;club<32&&!disabled;++club)cuts+=Normalize(club,8,true);
    busy=false;
    if(report||cuts)Gameplay::LogFormat(L"specialists-trial","%s: season=%u phase=%u week=%u releases=%u guard=%u.",
                                          from,now.year,now.phase,now.week,cuts,unsigned(disabled));
}
int __cdecl CutFirst(unsigned team,unsigned group,unsigned requested,unsigned* applied) {
    if(busy||disabled||group!=1||!requested||requested>16||!Phase())
        return stockCut(team,group,requested,applied);
    busy=true;
    const unsigned n=Normalize(team,requested,false);
    busy=false;
    if(!n)return stockCut(team,group,requested,applied);
    if(n>=requested){if(applied)*applied=n;return 0;}
    unsigned rest=0;
    const int rc=stockCut(team,group,requested-n,applied?&rest:nullptr);
    if(applied)*applied=n+(rc?0u:rest);
    return rc;
}
int __cdecl NeedFirst(unsigned team,unsigned group,void* a,void* b,void* c,void* d,void* e) {
    const auto site=reinterpret_cast<std::uintptr_t>(_ReturnAddress())-reinterpret_cast<std::uintptr_t>(image);
    if(group==1&&team<32&&(site==0x2f0066||site==0x2f7547))Sweep("pre-fill fallback",false);
    return stockNeed(team,group,a,b,c,d,e);
}
// Opt-in companion to the weekly specialist trial. Change only the native
// pruning candidate, never the number of required deletions or the delete API.
namespace Market {
constexpr unsigned First=15, Groups=17, Reserve=5, MaxPerPos=37, Missing=0x7fff;
using Cleanup=int(__cdecl*)();
using Delete=int(__cdecl*)(unsigned);
Cleanup cleanup=nullptr;
Delete erase=nullptr;
const void* selectReturn=nullptr;
struct State {
    unsigned ids[2][MaxPerPos]{}, size[2]{}, vacancies[2]{}, eligible[2]{};
    unsigned quota=0, removed=0;
    bool entered=false, initialized=false;
};
State state;
DWORD thread=0;
constexpr char cursorSql[]="declare \x8a cursor for select * from 'YALP' where ('DIGT' = \x85) and ('SOPP' = \x85) and (('DIOP' < \x85) or ('DIOP' > \x85)) and (('DIOP' < \x85) or ('DIOP' > \x85)) order by 'RVOP' desc\n";
bool End(int rc) {return rc==0x14||rc==0x15||rc==0x17;}
bool Survey(unsigned p) {
    const unsigned pos=19+p;
    for(unsigned team=0;team<32;++team) {
        Specialist players[12]{};
        unsigned n=0;
        if(!Read(team,pos,players,n))return false;
        bool healthy=false;
        for(unsigned i=0;i<n;++i)healthy|=!players[i].unavailable;
        if(!healthy)++state.vacancies[p];
    }
    Cursor c{0,0,0xffffffffu,0};
    int rc=query(nullptr,cursorSql,&c,1009u,pos,0xff7au,0xffbau,0xffbbu,0xfff2u);
    if(!rc)for(;;) {
        unsigned id=Missing,ovr=999;
        rc=query(nullptr,fetchPlayer,&c,&id,&ovr);
        if(rc)break;
        if(id>=Missing||ovr>99||++state.eligible[p]>3500){rc=-1;break;}
        if(state.size[p]>=state.vacancies[p]+Reserve)continue;
        unsigned rows=0,length=0,ir=0;
        if(query(nullptr,countInjury,&rows,id,1009u)||rows>1||
           (rows&&query(nullptr,readInjury,&length,&ir,id,1009u))){rc=-1;break;}
        if(!length&&!ir)state.ids[p][state.size[p]++]=id;
    }
    const int closed=c.handle?close(&c):0;
    return !closed&&End(rc);
}
unsigned __cdecl SelectGroup(const unsigned char* frame,unsigned normal) {
    if(!state.entered||thread!=GetCurrentThreadId())return normal;
    unsigned short n[Groups],target[Groups];
    unsigned need=0;
    std::memcpy(n,frame+0x54,sizeof n);
    std::memcpy(target,frame+0x78,sizeof target);
    std::memcpy(&need,frame+0x1c,sizeof need);
    if(!state.initialized) {
        state.initialized=true;
        state.quota=need;
        unsigned total=0;
        for(auto count:n)total+=count;
        if(n[15]!=state.eligible[0]||n[16]!=state.eligible[1]||need>total) {
            Gameplay::LogFormat(L"specialists-trial","Market census mismatch: stock K/P=%u/%u survey=%u/%u removals=%u pool=%u; stock cleanup.",n[15],n[16],state.eligible[0],state.eligible[1],need,total);
            state.size[0]=state.size[1]=0;
        } else {
            while(state.size[0]+state.size[1]>total-need) {
                // Spend spare reserves before coverage, and do not bias toward K or P.
                int a=int(state.size[0])-int(state.vacancies[0]);
                int b=int(state.size[1])-int(state.vacancies[1]);
                const unsigned i=!state.size[0]||(state.size[1]&&(b>a||(b==a&&state.size[1]>state.size[0])))?1u:0u;
                --state.size[i];
            }
            Gameplay::LogFormat(L"specialists-trial","Market cleanup: eligible K/P=%u/%u; vacant K/P=%u/%u; protected K/P=%u/%u; removal quota=%u.",
                state.eligible[0],state.eligible[1],state.vacancies[0],state.vacancies[1],state.size[0],state.size[1],need);
        }
    }
    if(!state.size[0]&&!state.size[1])return normal;
    unsigned pick=normal;
    int best=-65536;
    for(unsigned g=0;g<Groups;++g) {
        const unsigned keep=g<First?0:state.size[g-First];
        if(n[g]<=keep)continue;
        const int rank=int(n[g])-int(keep)-int(target[g]);
        if(rank>best){best=rank;pick=g;}
    }
    return pick;
}
__declspec(naked) void Choose() {
    __asm {
        pushad
        movzx eax, bl
        lea ecx, [esp+32]
        push eax
        push ecx
        call SelectGroup
        add esp, 8
        mov byte ptr [esp+16], al
        popad
        test esi, esi
        mov word ptr [esp+24h], 0
        jmp dword ptr [selectReturn]
    }
}
int __cdecl Fetch(void* ctx,const char* q,Cursor* c,unsigned* id,unsigned* position) {
    for(;;) {
        const int rc=query(ctx,q,c,id,position);
        if(rc||!state.entered||thread!=GetCurrentThreadId()||*position<19||*position>20)return rc;
        const unsigned p=*position-19;
        const auto end=state.ids[p]+state.size[p];
        if(std::find(state.ids[p],end,*id)==end)return rc;
        *id=Missing;
    }
}
int __cdecl Erase(unsigned id) {
    const int rc=erase(id);
    if(!rc&&state.entered&&thread==GetCurrentThreadId())++state.removed;
    return rc;
}
int __cdecl Run() {
    if(state.entered)return cleanup();
    state=State{};
    const auto before=Snapshot();
    if(before.rc||!Survey(0)||!Survey(1)) {
        Gameplay::LogComponent(L"specialists-trial",L"Could not read specialist market; stock cleanup.");
        return cleanup();
    }
    thread=GetCurrentThreadId();
    state.entered=true;
    const int rc=cleanup();
    state.entered=false;
    thread=0;
    unsigned retained[2]{};
    for(unsigned p=0;p<2;++p)for(unsigned i=0;i<state.size[p]&&state.initialized;++i) {
        unsigned team=1023;
        if(!query(nullptr,rosterPlayer,&team,state.ids[p][i])&&team==1009)++retained[p];
    }
    Gameplay::LogFormat(L"specialists-trial","Market cleanup done: year=%u phase=%u deleted=%u/%u protected still FA K/P=%u/%u status=%d.",before.year,before.phase,state.removed,state.quota,retained[0],retained[1],rc);
    return rc;
}
#ifndef MADDEN_NO_FULLBACK_DRAFT_TRIAL
// Release weekly maintenance does not depend on unrelated draft/progression trials.
int __cdecl BeginWeek(unsigned week,unsigned phase) {
    Sweep("start-of-week",false);
    using Begin=int(__cdecl*)(unsigned,unsigned);
    return reinterpret_cast<Begin>(image+0x348ea0)(week,phase);
}
#endif
bool Install() {
    struct Patch {unsigned rva,n,op; unsigned char sig[9]; std::uintptr_t to; unsigned char* ptr; DWORD old;};
    Patch patches[]={
        {0x379c49,5,0xe8,{0xe8,0xe2,0xc7,0xf8,0xff},reinterpret_cast<std::uintptr_t>(&Run),nullptr,0},
        {0x30669f,9,0xe9,{0x85,0xf6,0x66,0xc7,0x44,0x24,0x24,0,0},reinterpret_cast<std::uintptr_t>(&Choose),nullptr,0},
        {0x3066c6,5,0xe8,{0xe8,0xe5,0xf7,0xfa,0xff},reinterpret_cast<std::uintptr_t>(&Fetch),nullptr,0},
        {0x30670e,5,0xe8,{0xe8,0xad,0xe4,0xff,0xff},reinterpret_cast<std::uintptr_t>(&Erase),nullptr,0},
#ifndef MADDEN_NO_FULLBACK_DRAFT_TRIAL
        {0x3494ad,5,0xe8,{0xe8,0xee,0xf9,0xff,0xff},reinterpret_cast<std::uintptr_t>(&BeginWeek),nullptr,0},
        {0x349751,5,0xe8,{0xe8,0x4a,0xf7,0xff,0xff},reinterpret_cast<std::uintptr_t>(&BeginWeek),nullptr,0},
#endif
    };
    for(auto& p:patches) {
        p.ptr=const_cast<unsigned char*>(image+p.rva);
        if(!Match(p.ptr,p.sig,p.n))return false;
    }
    unsigned count=0;
    for(auto& p:patches) {
        if(!VirtualProtect(p.ptr,p.n,PAGE_EXECUTE_READWRITE,&p.old))break;
        ++count;
    }
    const bool ok=count==sizeof patches/sizeof patches[0];
    if(ok) {
        cleanup=reinterpret_cast<Cleanup>(image+0x306430);
        erase=reinterpret_cast<Delete>(image+0x304bc0);
        selectReturn=image+0x3066a8;
        for(auto& p:patches) {
            unsigned char code[9]{0x90,0x90,0x90,0x90,0x90,0x90,0x90,0x90,0x90};
            code[0]=static_cast<unsigned char>(p.op);
            const auto delta=static_cast<std::uint32_t>(p.to-reinterpret_cast<std::uintptr_t>(p.ptr+5));
            std::memcpy(code+1,&delta,4);
            std::memcpy(p.ptr,code,p.n);
            FlushInstructionCache(GetCurrentProcess(),p.ptr,p.n);
        }
    }
    while(count) {
        auto& p=patches[--count];
        DWORD ignored=0;
        VirtualProtect(p.ptr,p.n,p.old,&ignored);
    }
    return ok;
}
} // Market

bool Install() {
    const unsigned char cutSig[]{0x81,0xec,0xc0,0x03,0,0,0x53,0x55};
    const unsigned char needSig[]{0x81,0xec,0x88,0x01,0,0,0xa1,0,0x61,0x8e,0,0x53};
    const unsigned char releaseSig[]{0x56,0x8b,0x74,0x24,0x0c,0x57,0x8b,0x7c,0x24,0x0c,0x6a,0};
    const unsigned char closeSig[]{0x8b,0x54,0x24,4,0x8b,0x42,0x0c,0x85,0xc0,0x74,0x7a,0xc7};
    const unsigned char minimumSig[]{0x8b,0x44,0x24,4,0x83,0xe8,0,0x56,0x74,0x46,0x48,0x74};
    const unsigned char fillA[]{0xe8,0x7a,0x97,0xff,0xff};
    const unsigned char fillB[]{0xe8,0x99,0x22,0xff,0xff};
    if(!Match(image+0x2e9da0,cutSig,sizeof cutSig)||
       !Match(image+0x2e97e0,needSig,sizeof needSig)||
       !Match(image+0x346030,releaseSig,sizeof releaseSig)||
       !Match(image+0x2b3750,closeSig,sizeof closeSig)||
       !Match(image+0x31de30,minimumSig,sizeof minimumSig)||
       !Match(image+0x2f0061,fillA,sizeof fillA)||!Match(image+0x2f7542,fillB,sizeof fillB))return false;
    stockCut=reinterpret_cast<Cut>(image+0x2e9da0);
    stockNeed=reinterpret_cast<Need>(image+0x2e97e0);
    release=reinterpret_cast<Release>(image+0x346030);
    close=reinterpret_cast<Close>(image+0x2b3750);
    if(DetourTransactionBegin()!=NO_ERROR)return false;
    if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR||
       DetourAttach(reinterpret_cast<void**>(&stockCut),reinterpret_cast<void*>(&CutFirst))!=NO_ERROR||
       DetourAttach(reinterpret_cast<void**>(&stockNeed),reinterpret_cast<void*>(&NeedFirst))!=NO_ERROR) {
        DetourTransactionAbort();return false;
    }
    armed=DetourTransactionCommit()==NO_ERROR;
    if(armed) Gameplay::LogComponent(L"specialists-trial",Market::Install()?L"Offseason specialist reserve armed.":L"Offseason market signatures did not match; stock cleanup retained.");
    return armed;
}
}

