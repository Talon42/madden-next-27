// Franchise depth chart module. Match data is written through the live engine; no save-file editing.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <detours.h>
#include <intrin.h>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <algorithm>
#include "ChartTransaction.h"
#include "WeekCache.h"
#include <cwchar>
#ifdef MADDEN_DEPTH_CHART_RELEASE
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../Gameplay/Runtime/InstalledFeatures.h"
#include "../../../Gameplay/Runtime/Diagnostics.h"
#endif

namespace {
using Advance = int (__cdecl*)(unsigned,unsigned,unsigned,unsigned,unsigned char*);
using Query = int (__cdecl*)(void*,const char*,...);
#ifndef MADDEN_DEPTH_CHART_RELEASE
using Tick = BOOL (WINAPI*)();
INIT_ONCE once=INIT_ONCE_STATIC_INIT;
Tick previous=nullptr;
wchar_t logPath[MAX_PATH]{};
#endif
Advance advance=nullptr;
Query query=nullptr;
const unsigned char* image=nullptr;
bool attempted=false, installed=false;
struct WeekState {unsigned year=0, phase=0, week=0; int rc=-1;};
bool Match(const unsigned char* addr,const unsigned char* bytes,size_t n) {
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(addr,&m,sizeof m)||m.State!=MEM_COMMIT ||
       m.AllocationBase!=image || (m.Protect&(PAGE_GUARD|PAGE_NOACCESS))) return false;
    auto delta=reinterpret_cast<std::uintptr_t>(addr)-reinterpret_cast<std::uintptr_t>(m.BaseAddress);
    return n<=m.RegionSize && delta<=m.RegionSize-n && std::memcmp(addr,bytes,n)==0;
}
FILE* Open() {
#ifdef MADDEN_DEPTH_CHART_RELEASE
    return nullptr;
#else
    FILE* f=nullptr;
    return logPath[0] && _wfopen_s(&f,logPath,L"a") == 0 ? f : nullptr;
#endif
}
WeekState Snapshot() {
    WeekState s{};
    constexpr char sql[]="select 'RYES' into \x85 and 'TWES' into \x85 and 'NWES' into \x85 from 'IAES'\n";
    __try {s.rc=query(nullptr,sql,&s.year,&s.phase,&s.week);}
    __except(EXCEPTION_EXECUTE_HANDLER) {s.rc=-2;}
    return s;
}
bool ReadTeams(unsigned* eligible,unsigned* human,unsigned* blocked,unsigned* delegated) {
    constexpr char sql[]="select 'CUFC' into \x82 and 'RRFC' into \x82 from 'HCOC' where ('DIGT' = \x85) and ('SPOC' = \x82)\n";
    constexpr char count[]="select count(*) into \x82 from 'HCOC' where ('DIGT' = \x85) and ('SPOC' = \x82)\n";
    __try {
        for(unsigned i=0;i<32;++i) {
            unsigned n=0,c=99,r=99;
            if(query(nullptr,count,&n,i,0) || n!=1 || query(nullptr,sql,&c,&r,i,0) || c>1 || r>1)
                return false;
            if(c) { *human|=1u<<i; if(r) *delegated|=1u<<i; }
            else if(r) *eligible|=1u<<i;
            else *blocked|=1u<<i;
        }
        return true;
    } __except(EXCEPTION_EXECUTE_HANDLER) {return false;}
}

struct Row { unsigned pos,depth,player; };
struct Chart { Row rows[91]; unsigned size; };
struct Cursor { unsigned handle, tag, record, flags; };
using NewTableId=int(__cdecl*)(unsigned,unsigned*);
using DropTable=int(__cdecl*)(unsigned,unsigned);
using Rebuild=int(__cdecl*)(unsigned,unsigned,unsigned,unsigned);
using CloseCursor=int(__cdecl*)(Cursor*);
constexpr unsigned LiveChart=0x54484344, Players=0x59414c50;
#ifdef MADDEN_SPECIALIST_ROSTER_TRIAL
#include "SpecialistRosterTrial.inl"
#endif
#ifdef MADDEN_MARKET_PRIORITY_TRIAL
#include "MarketPriority.inl"
#include "RenewalBudgetTrial.inl"
#endif
bool ReadChart(unsigned table,unsigned team,Chart* chart) {
    constexpr char open[]="declare \x8a cursor for select * from \x8c where ('DIGT' = \x85)\n";
    constexpr char fetch[]="fetch from \x8a 'SOPP' into \x85 and 'pedd' into \x85 and 'DIGP' into \x85\n";
    Cursor c{0,0,0xffffffffu,0};
    chart->size=0;
    int rc=query(nullptr,open,&c,table,team);
    if(!rc) {
        while(1) {
            Row r{};
            rc=query(nullptr,fetch,&c,&r.pos,&r.depth,&r.player);
            if(rc) break;
            if(chart->size==91 || r.pos>=26 || r.depth>=32 || r.player>=0x7fff) {rc=-3;break;}
            chart->rows[chart->size++]=r;
        }
    }
    const auto close=reinterpret_cast<CloseCursor>(image+0x2b3750);
    const int closed=c.handle?close(&c):0;
    if(closed || (rc!=0x14 && rc!=0x15 && rc!=0x17)) return false;
    std::sort(chart->rows,chart->rows+chart->size,[](const Row& a,const Row& b){
        return a.pos!=b.pos ? a.pos<b.pos : a.depth<b.depth;
    });
    for(unsigned i=1;i<chart->size;++i) if(chart->rows[i].pos==chart->rows[i-1].pos &&
        chart->rows[i].depth==chart->rows[i-1].depth) return false;
    return chart->size!=0;
}

constexpr unsigned TeamTable=0x4d414554;
using Calculate=int(__cdecl*)(unsigned,unsigned,unsigned,unsigned*);
using CPUChart::State;
using CPUChart::Ratings;
constexpr char teamRead[]=
 "select 'BQRT' into \x85 and 'BRRT' into \x85 and 'RRWT' into \x85 and 'LORT' into \x85 and 'LDRT' into \x85 and 'BLRT' into \x85 and 'BDRT' into \x85 and 'FORT' into \x85 and 'EDRT' into \x85 and 'TSRT' into \x85 and 'VORT' into \x85 from \x8c where ('DIGT' = \x85)\n";
constexpr char teamWrite[]=
 "update \x8c set 'BQRT' = \x82 and 'BRRT' = \x82 and 'RRWT' = \x82 and 'LORT' = \x82 and 'LDRT' = \x82 and 'BLRT' = \x82 and 'BDRT' = \x82 and 'FORT' = \x82 and 'EDRT' = \x82 and 'TSRT' = \x82 and 'VORT' = \x82 where ('DIGT' = \x85)\n";
constexpr char slotWrite[]=
 "update \x8c set 'DIGP' = \x85 where ('DIGT' = \x85) and ('SOPP' = \x85) and ('pedd' = \x85) and ('DIGP' = \x85)\n";
bool TempId(unsigned n) {return n>=0x100 && n<0x10000;}
bool Calc(unsigned team,unsigned chart,Ratings& r) {
    constexpr unsigned char calcSig[]={0x81,0xec,0x4c,0x01,0,0,0x53,0x55,0x56,0x57,0x33,0xed};
    if(!Match(image+0x308c00,calcSig,sizeof calcSig)) return false;
    r.fill(999);
    const auto f=reinterpret_cast<Calculate>(image+0x308c00);
    if(f(team,Players,chart,r.data())) return false;
    return std::all_of(r.begin(),r.end(),[](unsigned v){return v<=99;});
}
bool ReadRatings(unsigned tab,unsigned team,Ratings& r) {
    constexpr char count[]="select count(*) into \x82 from \x8c where ('DIGT' = \x85)\n";
    unsigned n=0;
    if(query(nullptr,count,&n,tab,team) || n!=1) return false;
    r.fill(999);
    if(query(nullptr,teamRead,&r[0],&r[1],&r[2],&r[3],&r[4],&r[5],&r[6],&r[7],&r[8],&r[9],&r[10],tab,team))
        return false;
    return std::all_of(r.begin(),r.end(),[](unsigned v){return v<=99;});
}
bool GetState(unsigned slots,unsigned ratings,unsigned team,State& s) {
    Chart c{};
    if(!ReadChart(slots,team,&c)||!ReadRatings(ratings,team,s.ratings)) return false;
    s.chart.used=c.size;
    for(unsigned i=0;i<c.size;++i) s.chart.slots[i]={c.rows[i].pos,c.rows[i].depth,c.rows[i].player};
    return CPUChart::Valid(s);
}

struct LiveBackend {
    unsigned team;
    bool Read(State& s) {return GetState(LiveChart,TeamTable,team,s);}
    bool WriteSlot(const CPUChart::Slot& a,const CPUChart::Slot& b) {
        if(team>=32 || !CPUChart::SameKey(a,b)) return false;
        return !query(nullptr,slotWrite,LiveChart,b.player,team,a.pos,a.depth,a.player);
    }
    bool WriteRatings(const Ratings& old,const Ratings& r) {
        Ratings now{};
        if(team>=32 || !ReadRatings(TeamTable,team,now)||now!=old) return false;
        return !query(nullptr,teamWrite,TeamTable,r[0],r[1],r[2],r[3],r[4],r[5],r[6],r[7],r[8],r[9],r[10],team);
    }
};
bool EligibleNow(unsigned team,bool delegated) {
    constexpr char row[]="select 'CUFC' into \x82 and 'RRFC' into \x82 from 'HCOC' where ('DIGT' = \x85) and ('SPOC' = \x82)\n";
    unsigned human=99, permits=99;
    return team<32 && !query(nullptr,row,&human,&permits,team,0) && human==static_cast<unsigned>(delegated) && permits==1;
}

bool FitExistingSlots(const Chart& current,const Chart& reordered,Chart& result) {
    result=current;
    const auto already=[&](unsigned at,unsigned player) {
        for(unsigned j=0;j<at;++j)
            if(result.rows[j].pos==current.rows[at].pos && result.rows[j].player==player) return true;
        return false;
    };
    for(unsigned i=0;i<current.size;++i) {
        const auto& slot=current.rows[i];
        unsigned chosen=0x7fff;
        // Retain the engine's preferred order per position, up to the existing slot count.
        for(unsigned k=0;k<reordered.size;++k) {
            const auto& r=reordered.rows[k];
            if(r.pos==slot.pos && !already(i,r.player)) {chosen=r.player; break;}
        }
        // If the engine provided fewer backups, retain a nonduplicate incumbent.
        if(chosen==0x7fff && !already(i,slot.player)) chosen=slot.player;
        if(chosen==0x7fff) for(unsigned k=0;k<current.size;++k) {
            const auto& r=current.rows[k];
            if(r.pos==slot.pos && !already(i,r.player)) {chosen=r.player;break;}
        }
        if(chosen==0x7fff) return false;
        result.rows[i].player=chosen;
    }
    return true;
}

void CopyChart(const Chart& in,CPUChart::Chart& out) {
    out.used=in.size;
    for(unsigned i=0;i<in.size;++i) out.slots[i]={in.rows[i].pos,in.rows[i].depth,in.rows[i].player};
}

CPUChart::Result ScratchProbe(unsigned team,bool delegated) {
    constexpr unsigned char native[]={0x55,0x8b,0xec,0x83,0xe4,0xf8,0x81,0xec,0xe4,0x02,0,0,0xa1,0,0x61,0x8e,0};
    constexpr unsigned char alloc[]={0x57,0x8b,0x7c,0x24,0x0c,0x85,0xff,0x75,0x07,0xb8,0x03,0,0,0,0x5f,0xc3};
    constexpr unsigned char drop[]={0x8b,0x4c,0x24,0x04,0x85,0xc9,0x75,0x22,0xa1,0xf8,0x3b,0x8d,0};
    constexpr char clone[]="declare \x8a cursor for select into \x8c * from \x8c where ('DIGT' >= \x85) and ('DIGT' <= \x85)\n";
    constexpr char clear[]="delete from \x8c\n";
    constexpr char count[]="select count(*) into \x85 from \x8c\n";
    constexpr char member[]="select count(*) into \x82 from 'YALP' where ('DIGT' = \x85) and ('DIGP' = \x85)\n";
    int originalOk=0, allocated=-1, cloned=-1, closed=-1, removed=-1, rebuilt=-1, dropped=-1;
    unsigned temp=0, n=0, capacityWitness=0, partial=0, changed=0, invalid=0;
    bool proposalRead=false, liveSame=false, shape=false, fitted=false;
    Chart before{},proposal{},after{};
    State baseline{},proposed{};
    bool plansValid=false;
    if(Match(image+0x2eda00,native,sizeof native) && Match(image+0x2b6ea0,alloc,sizeof alloc) &&
       Match(image+0x2b68f0,drop,sizeof drop)) {
        originalOk=ReadChart(LiveChart,team,&before);
        if(originalOk) {
            const auto newId=reinterpret_cast<NewTableId>(image+0x2b6ea0);
            const auto destroy=reinterpret_cast<DropTable>(image+0x2b68f0);
            const auto rebuild=reinterpret_cast<Rebuild>(image+0x2eda00);
            const auto close=reinterpret_cast<CloseCursor>(image+0x2b3750);
            allocated=newId(0,&temp);
            // Never pass a four-character game table ID to clear, rebuild or drop.
            if(!allocated && temp>=0x100 && temp<0x10000 && temp!=LiveChart && temp!=Players) {
                Cursor c{0,0,0xffffffffu,0};
                cloned=query(nullptr,clone,&c,temp,LiveChart,0u,1u);
                closed=c.handle?close(&c):0;
                if(!cloned && !closed && !query(nullptr,count,&capacityWitness,temp) && capacityWitness>=96 && capacityWitness<=182) {
                    removed=query(nullptr,clear,temp);
                    n=0;
                    if(!removed && !query(nullptr,count,&n,temp) && !n) {
                        rebuilt=rebuild(team,Players,temp,0);
                        (void)query(nullptr,count,&partial,temp);
                        proposalRead=!rebuilt && ReadChart(temp,team,&proposal);
                    }
                }
                if(proposalRead) {
                    shape=proposal.size==before.size;
                    for(unsigned i=0;i<proposal.size && i<before.size;++i)
                        if(proposal.rows[i].pos!=before.rows[i].pos || proposal.rows[i].depth!=before.rows[i].depth) shape=false;
                    if(!shape) {
                        Chart fit{};
                        fitted=FitExistingSlots(before,proposal,fit);
                        if(fitted) proposal=fit;
                    }
                    for(unsigned i=0;i<proposal.size;++i) {
                        unsigned found=0;
                        if(query(nullptr,member,&found,team,proposal.rows[i].player) || found!=1) ++invalid;
                        if(i<before.size) {
                            if(proposal.rows[i].pos!=before.rows[i].pos || proposal.rows[i].depth!=before.rows[i].depth) shape=false;
                            if(proposal.rows[i].player!=before.rows[i].player) ++changed;
                        }
                    }
                }
                if(proposalRead && (shape || fitted) && !invalid) {
                    bool rebuiltExactly=true;
                    if(fitted) {
                        constexpr char insert[]="insert into \x8c set 'DIGT' = \x85 and 'SOPP' = \x81 and 'DIGP' = \x85 and 'pedd' = \x84\n";
                        rebuiltExactly=!query(nullptr,clear,temp);
                        for(unsigned i=0;rebuiltExactly && i<proposal.size;++i) {
                            const auto& row=proposal.rows[i];
                            rebuiltExactly=!query(nullptr,insert,temp,team,row.pos,row.player,row.depth);
                        }
                        Chart check{};
                        rebuiltExactly=rebuiltExactly && ReadChart(temp,team,&check) && check.size==proposal.size &&
                            !std::memcmp(check.rows,proposal.rows,proposal.size*sizeof(Row));
                    }
                    CopyChart(before,baseline.chart);
                    CopyChart(proposal,proposed.chart);
                    plansValid=rebuiltExactly && ReadRatings(TeamTable,team,baseline.ratings) && Calc(team,temp,proposed.ratings);
                }
                dropped=destroy(0,temp);
            }
            liveSame=ReadChart(LiveChart,team,&after) && before.size==after.size &&
                !std::memcmp(before.rows,after.rows,before.size*sizeof(Row));
        }
    }
    auto result=CPUChart::Result::Rejected;
    if(plansValid && liveSame && !dropped && EligibleNow(team,delegated)) {
        LiveBackend backend{team};
        result=CPUChart::Apply(backend,true,baseline,proposed);
    }
    if(auto* f=Open()) {
        std::fprintf(f,"scratch team=%u snapshot=%d id=%u alloc=%d cloned=%d close=%d temp_seed=%u count=%u clear=%d rebuild=%d rows_written=%u temp_read=%d before=%u proposed=%u same_slots=%d fitted=%d changed=%u invalid_members=%u drop=%d live_unchanged=%d\n",
            team,originalOk,temp,allocated,cloned,closed,capacityWitness,n,removed,rebuilt,partial,proposalRead,before.size,proposal.size,shape,fitted,changed,invalid,dropped,liveSame);
        std::fprintf(f,"publish team=%u status=%d ovr_before=%u ovr_proposed=%u\n",
            team,static_cast<int>(result),baseline.ratings[10],proposed.ratings[10]);
        std::fclose(f);
    }
    return result;
}


bool FindMatch(WeekState week,unsigned slot,unsigned& away,unsigned& home,unsigned& state) {
    if(week.rc || (week.phase!=0&&week.phase!=25) || week.week>=18 || slot>=32) return false;
    constexpr char franchise[]="select 'PYTM' into \x85 from 'NIOM'\n";
    constexpr char game[]="select 'GTAG' into \x85 and 'GTHG' into \x85 and 'ATSG' into \x85 from 'DHCS' where ('TWES' = \x85) and ('NWES' = \x85) and ('MNGS' = \x85)\n";
    unsigned type=0;
    if(query(nullptr,franchise,&type) || type!=2) return false;
    return !query(nullptr,game,&away,&home,&state,week.phase,week.week,slot) &&
        away<32 && home<32 && away!=home;
}
CPUChart::ScheduleStamp ReadSchedule(WeekState week) {
    constexpr char open[]="declare \x8a cursor for select * from 'DHCS' where ('TWES' = \x85) and ('NWES' = \x85) order by 'MNGS' asc\n";
    constexpr char fetch[]="fetch from \x8a 'MNGS' into \x85 and 'GTAG' into \x85 and 'GTHG' into \x85 and 'ATSG' into \x85\n";
    Cursor c{0,0,0xffffffffu,0};
    int rc=query(nullptr,open,&c,week.phase,week.week);
    if(rc) return {};
    CPUChart::ScheduleStamp stamp{};
    stamp.matchups=14695981039346656037ull;
    const auto mix=[&](unsigned v){stamp.matchups^=v;stamp.matchups*=1099511628211ull;};
    unsigned seen=0;
    for(;;) {
        unsigned slot=0,away=0,home=0,state=0;
        rc=query(nullptr,fetch,&c,&slot,&away,&home,&state);
        if(rc) break;
        if(slot>=32 || away>=32 || home>=32 || away==home || (seen&(1u<<slot))) {rc=-1;break;}
        const auto bit=1u<<slot;
        seen|=bit;mix(slot);mix(away);mix(home);
        if(state==1) stamp.pending|=bit;
        else if(state>1) stamp.completed|=bit;
    }
    const auto close=reinterpret_cast<CloseCursor>(image+0x2b3750);
    if(close(&c) || !seen || (rc!=20 && rc!=21 && rc!=23)) return {};
    stamp.valid=true;
    return stamp;
}
bool Scan(unsigned team,bool injuries,std::uint64_t& signature) {
    constexpr char roster[]="declare \x8a cursor for select * from 'YALP' where ('DIGT' = \x85) order by 'DIGP' asc\n";
    constexpr char inj[]="declare \x8a cursor for select * from 'YJNI' where ('DIGT' = \x85) order by 'DIGP' asc\n";
    constexpr char rfetch[]="fetch from \x8a 'DIGP' into \x85 and 'SOPP' into \x85 and 'RVOP' into \x85\n";
    constexpr char ifetch[]="fetch from \x8a 'DIGP' into \x85 and 'LJNI' into \x85 and 'RINI' into \x85 and 'TJNI' into \x85\n";
    Cursor c{0,0,0xffffffffu,0};
    auto mix=[&](unsigned v){signature^=v;signature*=1099511628211ull;};
    mix(injuries ? 0x494e4a59u : 0x504c4159u);
    int rc=query(nullptr,injuries?inj:roster,&c,team);
    unsigned n=0;
    if(!rc) for(;;) {
        unsigned a=0,b=0,d=0,e=0;
        rc=injuries?query(nullptr,ifetch,&c,&a,&b,&d,&e):query(nullptr,rfetch,&c,&a,&b,&d);
        if(rc) break;
        if(++n>91) {rc=-5;break;}
        mix(a);mix(b);mix(d);mix(e);
    }
    const auto close=reinterpret_cast<CloseCursor>(image+0x2b3750);
    const auto ec=c.handle?close(&c):0;
    mix(n);
    return !ec && (rc==20 || rc==21 || rc==23) && (injuries || n>0);
}
bool Fingerprint(unsigned team,std::uint64_t& hash) {
    hash=14695981039346656037ull;
    State current{};
    if(!Scan(team,false,hash)||!Scan(team,true,hash)||!GetState(LiveChart,TeamTable,team,current)) return false;
    const auto mix=[&](unsigned v){hash^=v;hash*=1099511628211ull;};
    for(auto r:current.ratings) mix(r);
    for(std::size_t i=0;i<current.chart.used;++i) {
        const auto s=current.chart.slots[i];mix(s.pos);mix(s.depth);mix(s.player);
    }
    return true;
}
void BeforeMatch(unsigned site,unsigned weekArg,unsigned slot,unsigned mode,unsigned extra) {
    if((site!=0x25fb42 && site!=0x26329a && site!=0x3454fe) || mode!=0) return;
    auto now=Snapshot();
    static bool stopped=false;
    static CPUChart::WeekCache cache{};
    static std::array<std::uint64_t,32> signatures{};
    static unsigned known=0;
    unsigned away=99,home=99,state=99;
    const bool valid=!stopped && now.week==weekArg && FindMatch(now,slot,away,home,state);
    if(!valid || state!=1) {
        if(auto* f=Open()) {
            std::fprintf(f,"prematch skipped site=%06X args=%u/%u/%u/%u season=%u/%u/%u query=%d state=%u\n",
                site,weekArg,slot,mode,extra,now.year,now.phase,now.week,now.rc,state);
            std::fclose(f);
        }
        return;
    }
    unsigned cpu=0,human=0,blocked=0,delegated=0;
    if(!ReadTeams(&cpu,&human,&blocked,&delegated)||!human) return;
    const unsigned eligible=cpu|delegated;
    const auto schedule=ReadSchedule(now);
    const auto pass=cache.Observe(now.year,now.phase,now.week,schedule);
    const bool fresh=pass!=CPUChart::Pass::Targeted;
    const unsigned matchup=(1u<<home)|(1u<<away);
    if(fresh) known=0;
    else known&=eligible;
    unsigned targets=fresh?eligible:(eligible&matchup);
    if(!fresh) for(unsigned i=0;i<32;++i) if(targets&(1u<<i)) {
        std::uint64_t hash=0;
        if(Fingerprint(i,hash) && (known&(1u<<i)) && signatures[i]==hash) targets&=~(1u<<i);
    }
    if(!targets) {
        if(auto* f=Open()) {std::fprintf(f,"prematch already ready site=%06X season=%u/%u/%u slot=%u\n",
            site,now.year,now.phase,now.week,slot);std::fclose(f);}
        return;
    }
    const unsigned protectedMask=human&~delegated;
    State manual[32]{};
    for(unsigned i=0;i<32;++i)
        if((protectedMask&(1u<<i)) && !GetState(LiveChart,TeamTable,i,manual[i])) return;
    unsigned counts[5]{};
    for(unsigned i=0;i<32;++i) if(targets&(1u<<i)) {
        const auto result=ScratchProbe(i,(delegated&(1u<<i))!=0);
        ++counts[static_cast<unsigned>(result)];
        if(result==CPUChart::Result::RollbackUnverified) {stopped=true;break;}
        std::uint64_t post=0;
        if(Fingerprint(i,post)) {known|=1u<<i;signatures[i]=post;}
        else known&=~(1u<<i);
    }
    bool intact=true;
    for(unsigned i=0;i<32;++i) if(protectedMask&(1u<<i)) {
        State actual{};
        intact=intact && GetState(LiveChart,TeamTable,i,actual) && CPUChart::Equal(manual[i],actual);
    }
    if(!intact) stopped=true;
#ifdef MADDEN_DEPTH_CHART_RELEASE
    if(stopped) Gameplay::Log(L"Franchise depth charts suspended: could not verify lineup protection or rollback.");
#endif
    if(auto* f=Open()) {
        std::fprintf(f,"prematch %s site=%06X season=%u/%u/%u slot=%u away=%u home=%u targets=%08X delegated=%08X rejected=%u unchanged=%u applied=%u rollback=%u unsafe=%u manual_exact=%d before_native=1 schedule=%d pending=%08X completed=%08X\n",
            (pass==CPUChart::Pass::Reload?"reload":fresh?"weekly":"targeted"),site,now.year,now.phase,now.week,slot,away,home,targets,delegated,
            counts[0],counts[1],counts[2],counts[3],counts[4],intact,schedule.valid,schedule.pending,schedule.completed);
        std::fclose(f);
    }
}
int __cdecl Observe(unsigned week,unsigned slot,unsigned mode,unsigned extra,unsigned char* result) {
    const auto site=static_cast<unsigned>(reinterpret_cast<std::uintptr_t>(_ReturnAddress())-
        reinterpret_cast<std::uintptr_t>(image)-5);
#ifndef MADDEN_DEPTH_CHART_RELEASE
    static LONG observations=0;
    if(InterlockedIncrement(&observations)<=48) {
        if(auto* f=Open()) {
            std::fprintf(f,"matchup entry site=%06X args=%u/%u/%u/%u\n",site,week,slot,mode,extra);
            std::fclose(f);
        }
    }
#endif
#ifdef MADDEN_SPECIALIST_ROSTER_TRIAL
    if(mode==0&&(site==0x25fb42||site==0x26329a||site==0x3454fe))
        SpecialistTrial::Sweep("matchup fallback",false);
#endif
    BeforeMatch(site,week,slot,mode,extra);
    return advance(week,slot,mode,extra,result);
}

#ifndef MADDEN_DEPTH_CHART_RELEASE
BOOL CALLBACK Init(PINIT_ONCE,void*,void**) {
    wchar_t path[MAX_PATH]{};
    const auto len=GetModuleFileNameW(nullptr,path,_countof(path));
    if(!len || len>=_countof(path)) return TRUE;
    auto* name=std::wcsrchr(path,L'\\');
    if(!name || _wcsicmp(name+1,L"mainapp.exe")) return TRUE;
    const auto cap=_countof(path)-static_cast<size_t>(++name-path);
    if(wcscpy_s(name,cap,L"Gameplay.roster-trace-original.dll")) return TRUE;
    const HMODULE original=LoadLibraryExW(path,nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
    if(!original) return TRUE;
    const FARPROC f=GetProcAddress(original,"MaddenGameplayTickV1");
    static_assert(sizeof(previous)==sizeof(f));
    std::memcpy(&previous,&f,sizeof f);
    if(!wcscpy_s(name,cap,L"RosterWeekTrace.log")) wcscpy_s(logPath,path);
    image=reinterpret_cast<const unsigned char*>(GetModuleHandleW(nullptr));
    return TRUE;
}
#endif
void TryInstall() {
    constexpr unsigned matchupEntryRva=0x3450c0;
    constexpr unsigned char entry[]={0x83,0xec,0x14,0x53,0x8b,0x5c,0x24,0x24,0x84,0xdb,0x56,0x8b,0x74,0x24,0x2c,0xb8};
    constexpr unsigned char queryBytes[]={0xa1,0x00,0xa6,0xe1,0x00,0x8b,0x15,0x04,0xa6,0xe1,0x00,0x83,0xec,0x0c,0x53,0x8b,0x5c,0x24,0x14,0x55,0x56,0x8b,0xf0,0x0f};
    if(!image||!Match(image+matchupEntryRva,entry,sizeof entry)||
       !Match(image+0x2b5eb0,queryBytes,sizeof queryBytes)) return;
    attempted=true;
    advance=reinterpret_cast<Advance>(const_cast<unsigned char*>(image+matchupEntryRva));
    query=reinterpret_cast<Query>(image+0x2b5eb0);
    LONG rc=DetourTransactionBegin();
    if(rc==NO_ERROR) {
        rc=DetourUpdateThread(GetCurrentThread());
        if(rc==NO_ERROR) rc=DetourAttach(reinterpret_cast<PVOID*>(&advance),reinterpret_cast<PVOID>(&Observe));
        if(rc==NO_ERROR) rc=DetourTransactionCommit();
        else DetourTransactionAbort();
    }
    installed=rc==NO_ERROR;
#ifdef MADDEN_SPECIALIST_ROSTER_TRIAL
    if(installed) Gameplay::LogComponent(L"specialists-trial",SpecialistTrial::Install()?L"CPU specialist maintenance and cut priority armed.":L"Signature or attachment failed; stock specialist policy retained.");
#endif
#ifdef MADDEN_MARKET_PRIORITY_TRIAL
    if(installed) Gameplay::LogComponent(L"market-priority",MarketPriority::Install()?L"Automated UFA resolution guard armed.":L"Signature or attachment failed. Stock UFA retained.");
    if(installed) Gameplay::LogComponent(L"renewal-budget-trial",RenewalBudgetTrial::Install()?L"Expired-renewal dynamic budget trial armed.":L"Signature or attachment failed; stock renewals retained.");
#endif
    if(auto* f=Open()) {
        std::fprintf(f,"=== Pregame CPU depth-chart development canary: hook %s (%ld); target RVA 3450C0; candidates precede native matchup prep ===\n",rc==NO_ERROR?"armed":"failed",rc);
        std::fclose(f);
    }
}
}
#ifdef MADDEN_SPECIALIST_ROSTER_TRIAL
void BeforeFranchiseRosterWeek() {SpecialistTrial::Sweep("start-of-week",true);}
#endif
#ifdef MADDEN_DEPTH_CHART_RELEASE
Gameplay::ModuleResult FranchiseDepthChartTick(const Gameplay::ModuleContext& ctx) {
    using Gameplay::ModuleStatus;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6) return {ModuleStatus::Unsupported};
    if(installed) return {ModuleStatus::Active};
    if(!Gameplay::FeatureInstalled(Gameplay::InstalledFeature::Franchise,L"Franchise2026.enabled"))
        return {ModuleStatus::Stock};
    image=ctx.image;
    if(!attempted) TryInstall();
    if(installed) return {ModuleStatus::Active,L"Pregame refresh enabled in preseason and regular season"};
    if(!attempted && ctx.startup) return {ModuleStatus::Pending,L"Waiting for native matchup code"};
    return {ModuleStatus::Failed,L"Native matchup signature or attachment failed"};
}
#else
extern "C" BOOL WINAPI MaddenGameplayTickV1() {
    InitOnceExecuteOnce(&once,Init,nullptr,nullptr);
    if(!previous) return FALSE;
    const BOOL keepPrevious=previous();
    if(!attempted) {
        TryInstall();
        if(!attempted && !keepPrevious) {
            attempted=true;
            if(auto* f=Open()) {std::fputs("Observer skipped: unexpected Patch 6 code; base gameplay unchanged.\n",f); std::fclose(f);}
        }
    }
    return keepPrevious;
}

#endif
