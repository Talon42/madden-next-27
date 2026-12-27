#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <detours.h>
#include <array>
#include <map>
#include <set>
#include <vector>
#include <string>
#include <fstream>
#include <filesystem>
#include <mutex>
#include <cstring>
#include <cstdint>
#include <cstdio>
#include <cctype>
#include <utility>
#include <intrin.h>
#include <exception>
#include "ReplacementModel.h"
#include "RetirementLongevity.h"
#include "ProductionCDF.h"
#include "ReplacementSavePair.h"
#include "CampDisplay.h"
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../Gameplay/Runtime/Diagnostics.h"
namespace ReplacementProgression {
using namespace NewProgression;
namespace {
using Query=int(__cdecl*)(void*,const char*,...);
using Close=int(__cdecl*)(void*);
using Overall=int(__cdecl*)(int,const int*,int);
using Tendency=int(__cdecl*)(int,int,const int*);
using Save=int(__cdecl*)(unsigned,const char*,unsigned,unsigned);
using Annual=int(__cdecl*)(unsigned);
using Retirement=int(__cdecl*)();
using Callback=void(__cdecl*)(void*,void*,unsigned char*);
Query query{};Close closeCursor{};Overall overall{};Tendency tendency{};
Save nativeSave{},nativeLoad{};Annual nativeAnnual{};Callback oldGame{};
Retirement nativeRetirement{};
std::uintptr_t retirementContinue{},retirementSkip{};
std::map<int,Player> retirementPlayers;
std::set<int> retirementInjured;
DWORD retirementThread{};
unsigned retirementDeferrals{};
unsigned char* image{};std::uintptr_t originalAge{},afterAge{};
std::filesystem::path saveDir,activeSlot;
std::recursive_mutex storageLock;
bool enabled=false, installed=false, agedReady=false, poison=false;
int yearState=-1, lastAged=-1, globalStage=-1;
std::uint64_t seed{};
std::map<std::uint64_t,State> states;
CampDisplay::Tape displayTape{};
bool displayHooksReady=false;
int displayOpeningAttempt=-1;
bool displayExactRebind=false;
void DisplayBindFresh() noexcept;
std::map<int,Player> agingPlayers;
// The native annual row cannot carry these technical fields.
constexpr std::array<int,6> TechnicalAgeFields={5,8,11,12,13,14};
using TechnicalValues=std::array<int,TechnicalAgeFields.size()>;
TechnicalValues TechnicalRatings(const Player& p){
    TechnicalValues a{};
    for(size_t i=0;i<a.size();++i)a[i]=p.traits[TechnicalAgeFields[i]];
    return a;
}
struct TechnicalAgeChange {int poid,pos,team,age,exp;TechnicalValues before,after;};
std::map<int,TechnicalAgeChange> pendingTechnical;
struct Team {int def{},off{},ol{},qb{},db{},dl{};};
std::array<Team,32> teamRef{};
constexpr int Failure=1;
void Err(const wchar_t* why){Gameplay::LogFormat(L"replacement-progression","BLOCKED: %ls",why);}
struct Cursor {unsigned handle,tag,record,flags;};
template<std::size_t N,std::size_t... I>
int Fetch(Cursor& c,const std::string& sql,std::array<int,N>& row,std::index_sequence<I...>) {
    return query(nullptr,sql.c_str(),&c,&row[I]...);
}
template<std::size_t N,class... Args>
bool ReadRows(const char* tab,const std::array<const char*,N>& fields,std::vector<std::array<int,N>>& out,const char* where,Args... arg) {
    const std::string open=std::string("declare \x8a cursor for select * from '")+tab+"' "+where+"\n";
    std::string fetch="fetch from \x8a ";
    for(size_t i=0;i<N;++i){if(i)fetch+=" and ";fetch+="'";fetch+=fields[i];fetch+="' into \x85";}fetch+="\n";
    Cursor c{0,0,0xffffffffu,0};int rc=query(nullptr,open.c_str(),&c,arg...);
    if(!rc)for(;;) {std::array<int,N> a{};rc=Fetch(c,fetch,a,std::make_index_sequence<N>{});if(rc)break;
        if(out.size()>=100000){rc=-1;break;}out.push_back(a);}
    const auto end=c.handle?closeCursor(&c):0;
    if(end||(rc!=20&&rc!=21&&rc!=23)){Gameplay::LogFormat(L"replacement-progression","cursor %.4s rc=%d close=%d",tab,rc,end);return false;}
    return true;
}
struct Calendar{int year{},phase{},week{},kind{},oplp{},mode{};};
bool CalendarRead(Calendar& c) {
    return !query(nullptr,"select 'RYES' into \x85 and 'TSES' into \x85 and 'NWES' into \x85 and 'TWES' into \x85 from 'IAES'\n",&c.year,&c.phase,&c.week,&c.kind)
        && !query(nullptr,"select 'PLPO' into \x85 from 'TPOM'\n",&c.oplp)
        && !query(nullptr,"select 'PYTM' into \x85 from 'NIOM'\n",&c.mode)
        && c.year>=0&&c.year<30&&c.week>=0&&c.week<32;
}
bool Fresh(const Calendar& c){return c.year==0&&c.mode==2&&((c.phase==9&&c.week<=2)||(c.phase==10&&c.kind==200))&&c.oplp==1;}
void Reset(){enabled=false;poison=false;agedReady=false;yearState=lastAged=globalStage=-1;seed=0;states.clear();agingPlayers.clear();pendingTechnical.clear();teamRef={};activeSlot.clear();}
void Initialize(){Reset();enabled=true;LARGE_INTEGER q{};QueryPerformanceCounter(&q);seed=Mix(static_cast<std::uint64_t>(q.QuadPart)^GetTickCount64());if(!seed)seed=503;DisplayBindFresh();Gameplay::LogComponent(L"replacement-progression",L"New test franchise initialized.");}
constexpr std::array<const char*,26> PF={"DIGP","DIOP","DIGT","SOPP","EGAP","PRYP","RVOP",
 "RTSP","IGAP","DPSP","CCAP","RWAP","HTCP","RACP","PHTP","AHTP","RPKP","CAKP","KTBP","KATP","KBPP","KBRP","PMJP","TRKP","ATSP","JNIP"};
bool ReadPlayers(std::map<int,Player>& result,bool fa) {
    std::vector<std::array<int,26>> rows;
    if(!(fa?ReadRows("YALP",PF,rows,"where (('DIGT' < \x85) or ('DIGT' = \x85))",32,1009):ReadRows("YALP",PF,rows,"where ('DIGT' < \x85)",32))){
        // separate query form to avoid extra argument ambiguity below
        return false;
    }
    for(const auto& r:rows){
        Player p{};p.id=r[0];p.poid=r[1];p.team=r[2];p.pos=r[3];p.age=r[4];p.exp=r[5];p.ovr=r[6];
        if(p.id<0||p.id>=32768||p.pos<0||p.pos>20||p.age<18||p.age>60||p.exp<0||p.exp>31||p.ovr<12||p.ovr>99)return false;
        for(int i=0;i<19;++i){p.traits[i]=r[7+i];if(p.traits[i]<0||p.traits[i]>99)return false;}
        if(!result.emplace(p.id,p).second)return false;
    }
    if(result.size()<1200||result.size()>4096)return false;
    if(!fa){
        constexpr std::array<const char*,4> df={"DIGP","DIGT","SOPP","pedd"};
        std::vector<std::array<int,4>> chart;
        if(!ReadRows("THCD",df,chart,"where ('DIGT' < \x85)",32))return false;
        for(const auto& a:chart){auto i=result.find(a[0]);if(i!=result.end()&&i->second.team==a[1]&&i->second.pos==a[2])i->second.depth=std::min(i->second.depth,a[3]);}
    }
    return true;
}
bool TeamRead(std::array<Team,32>& t) {
    constexpr std::array<const char*,7> tf={"DIGT","EDRT","FORT","LORT","BQRT","BDRT","LDRT"};
    std::vector<std::array<int,7>> rows;
    if(!ReadRows("MAET",tf,rows,"where ('DIGT' < \x85)",32)||rows.size()!=32)return false;
    unsigned seen=0;for(auto&r:rows){if(r[0]<0||r[0]>=32||(seen&(1u<<r[0])))return false;seen|=1u<<r[0];
        for(int i=1;i<7;++i)if(r[i]<0||r[i]>99)return false;
        t[r[0]]={r[1],r[2],r[3],r[4],r[5],r[6]};}
    return seen==0xffffffffu;
}
using MatchKey=std::pair<int,int>; // SEWN, SGNM. Phase supplied separately.
struct Game {int home{},away{};};
struct Vol {int pa{},ru{};};
using SideKey=std::array<int,3>; // SEWN, SGNM, team
bool Games(int phase,int lo,int hi,std::map<MatchKey,Game>& games,std::array<int,32>& schedule) {
    constexpr std::array<const char*,6> sf={"NWES","MNGS","GTHG","GTAG","ATSG","TWES"};
    std::vector<std::array<int,6>> r;
    if(!ReadRows("DHCS",sf,r,"where ('TWES' = \x85) and ('NWES' >= \x85) and ('NWES' <= \x85)",phase,lo,hi))return false;
    for(auto&a:r){if(a[4]!=2&&a[4]!=3&&a[4]!=4)continue;
        if(a[2]<0||a[2]>=32||a[3]<0||a[3]>=32||a[2]==a[3]||!games.emplace(MatchKey{a[0],a[1]},Game{a[2],a[3]}).second)return false;
        ++schedule[a[2]];++schedule[a[3]];}
    return !games.empty();
}
int Signed(int n,int bits){if(n<0)return n;return n&(1<<(bits-1)) ? n-(1<<bits):n;}
bool Collect(int year,int phase,int lo,int hi,const std::map<int,Player>& players,std::map<int,Evidence>& ev) {
    std::map<MatchKey,Game> games;std::array<int,32> sched{};
    if(!Games(phase,lo,hi,games,sched))return false;
    constexpr std::array<const char*,5> vf={"NWES","MNGS","DIGT","apst","arst"};
    std::vector<std::array<int,5>> vr;
    const char* filter="where ('RYES' = \x85) and ('TWES' = \x85) and ('NWES' >= \x85) and ('NWES' <= \x85)";
    if(!ReadRows("SETB",vf,vr,filter,year,phase,lo,hi))return false;
    std::map<SideKey,Vol> vol;
    for(auto& r:vr){if(!vol.emplace(SideKey{r[0],r[1],r[2]},Vol{r[3],r[4]}).second)return false;}
    // One stat row per player/game, appropriate natural position family.
    std::set<std::array<int,4>> seen;
    auto common=[&](int id,int w,int slot,int tg,int family,const auto& a)->bool{
        const auto it=players.find(id);if(it==players.end())return true;
        const auto& p=it->second;const int g=Group[p.pos];
        if((family==0&&g>4)||(family==1&&(g<5||g>7))||(family==2&&(g<8||g>14))||(family==3&&g<15))return true;
        if(tg<0||tg>=32)return true;
        auto match=games.find({w,slot});if(match==games.end())return true;
        int opp=match->second.home==tg?match->second.away:match->second.away==tg?match->second.home:-1;
        if(opp<0||opp>=32)return false;
        if(!seen.insert({id,w,slot,tg}).second)return false;
        bool own=g<=7||g>=15;
        auto vv=vol.find({w,slot,own?tg:opp});if(vv==vol.end())return false;
        int pa=std::max(1,vv->second.pa),ru=std::max(1,vv->second.ru);
        const auto& t=teamRef[tg];const auto& o=teamRef[opp];
        double oppUnit=own?o.def:o.off, ownUnit=g<2?t.ol:g<=7?t.qb:g<=11?t.db:t.dl;
        double m=0,cap=1;std::array<double,3> q{};
        if(family==0){
            if(g==0){m=a[4];cap=25;q={a[5]/std::max(1.,m),Signed(a[6],12)/std::max(1.,m),-a[7]/std::max(1.,m)};}
            else if(g==1){m=a[8];cap=12;q={Signed(a[9],11)/std::max(1.,m),-a[10]/std::max(1.,m+a[11]),0};}
            else if(g==3||g==4){m=a[11]+a[13];cap=4;q={Signed(a[12],11)/static_cast<double>(std::max(1,a[11])),-a[13]/std::max(1.,m),0};}
            else return true;
        }else if(family==1){m=pa;cap=25;q={-a[4]/static_cast<double>(pa),0,0};}
        else if(family==2){m=pa+ru;cap=30;q={(g<=10?a[4]:a[5])/static_cast<double>(pa),g!=12?a[6]/static_cast<double>(ru):0.,0.};}
        else if(g==15){m=a[4];cap=2;/* specialists receive no box-score award */}
        else {m=a[5];cap=4;}
        if(m<0||m>200||pa>150||ru>150)return false;
        ev[id].add(p.pos,m,cap,q,oppUnit,ownUnit);return true;
    };
    constexpr std::array<const char*,14> of={"DIGP","NWES","MNGS","DIGT","taag","mcag","ayag","niag","taug","ayug","ufug","accg","aycg","rdcg"};
    std::vector<std::array<int,14>> o;
    if(!ReadRows("FFOB",of,o,filter,year,phase,lo,hi))return false;
    for(auto&r:o)if(!common(r[0],r[1],r[2],r[3],0,r))return false;
    constexpr std::array<const char*,5> ol={"DIGP","NWES","MNGS","DIGT","asog"};
    std::vector<std::array<int,5>> l;
    if(!ReadRows("NLOB",ol,l,filter,year,phase,lo,hi))return false;
    for(auto&r:l)if(!common(r[0],r[1],r[2],r[3],1,r))return false;
    constexpr std::array<const char*,7> df={"DIGP","NWES","MNGS","DIGT","kslg","dpdg","ltdg"};
    std::vector<std::array<int,7>> d;
    if(!ReadRows("FEDB",df,d,filter,year,phase,lo,hi))return false;
    for(auto&r:d)if(!common(r[0],r[1],r[2],r[3],2,r))return false;
    constexpr std::array<const char*,6> ki={"DIGP","NWES","MNGS","DIGT","afkg","tapg"};
    std::vector<std::array<int,6>> k;
    if(!ReadRows("CIKB",ki,k,filter,year,phase,lo,hi))return false;
    for(auto&r:k)if(!common(r[0],r[1],r[2],r[3],3,r))return false;
    for(auto& p:players) {auto& e=ev[p.first];e.scheduled=std::max(e.games,static_cast<double>(sched[p.second.team]));}
    Gameplay::LogFormat(L"replacement-progression","Evidence games=%u stat rows=%u phase=%d week=%d-%d",static_cast<unsigned>(games.size()),static_cast<unsigned>(seen.size()),phase,lo,hi);
    return true;
}
// Regular-season cumulative production is independent of credited depth/grade.
bool ReadProductionQuality(int year,int stage,const std::map<int,Player>& players,std::map<int,double>& quality){
    if(stage==0){for(const auto& p:players)quality.emplace(p.first,-1.);return true;}
    constexpr std::array<const char*,8> of={"DIGP","ayas","dtas","ayus","dtus","accs","aycs","dtcs"};
    constexpr std::array<const char*,8> df={"DIGP","atds","asls","ksls","ltds","dpds","niss","ffls"};
    std::vector<std::array<int,8>> o,d;
    if(!ReadRows("FOSP",of,o,"where ('RYES' = \x85)",year)||o.empty()||
       !ReadRows("EDSP",df,d,"where ('RYES' = \x85)",year)||d.empty())return false;
    std::map<int,std::array<int,8>> om,dm;
    for(const auto& r:o)if(r[0]<0||r[0]>=32768||!om.emplace(r[0],r).second)return false;
    for(const auto& r:d)if(r[0]<0||r[0]>=32768||!dm.emplace(r[0],r).second)return false;
    for(const auto& p:players){
        const int id=p.first,pos=p.second.pos;
        std::array<int,5> v{};const auto a=om.find(id);const auto b=dm.find(id);
        if(a!=om.end()){
            const auto& x=a->second;
            const int py=ProductionCDF::SignedYards(x[1],15),ry=ProductionCDF::SignedYards(x[3],14),cy=ProductionCDF::SignedYards(x[6],14);
            if(pos==0)v={py,x[2]};else if(pos==1)v={ry+cy,x[4]+x[7]};else if(pos==3||pos==4)v={x[5],cy,x[7]};
        }
        if(b!=dm.end()){
            const auto& x=b->second;const int tackles=x[1]+x[2];
            if(pos>=10&&pos<=12)v={x[3],x[4],tackles};
            else if(pos>=13&&pos<=15)v={tackles,x[4],x[3],x[5],x[6]};
            else if(pos>=16&&pos<=18)v={tackles,x[5],x[6],x[7]};
        }
        quality.emplace(id,ProductionCDF::Quality(pos,v));
    }
    return true;
}
// Recompute actual regular usage from the save's existing cumulative statistics.
// Current window grade/credit remains separate. Regular box stats are retained
// through the playoff checkpoint; only regular box-stat load is used. The
// year-scoped PSNG field uses the same native cumulative counts as archived replay.
bool ReadObservedUse(int year,int stage,int phase,int high,const std::map<int,Player>& players,
                     const std::map<int,Evidence>& current,std::map<int,double>& observed) {
    if(stage==0){for(const auto& p:players)observed.emplace(p.first,0.);return true;}
    if(stage<1||stage>4||(stage<4&&(phase!=25||high!=(stage==1?4:stage==2?10:17))))return false;
    std::map<int,Evidence> cumulative;
    const auto* source=&current;
    if(stage>=2){
        if(!Collect(year,25,0,stage==4?17:high,players,cumulative))return false;
        source=&cumulative;
    }
    constexpr std::array<const char*,2> df={"DIGP","pdgs"};
    std::vector<std::array<int,2>> downs;
    if(!ReadRows("GNSP",df,downs,"where ('RYES' = \x85)",year)||downs.empty())return false;
    std::map<int,int> counts;
    for(const auto& x:downs){
        if(x[0]<0||x[0]>=32768||x[1]<0||x[1]>511||!counts.emplace(x[0],x[1]).second)return false;
    }
    for(const auto& p:players){
        auto c=counts.find(p.first); auto e=source->find(p.first);
        if(e==source->end())return false;
        const double u=ObservedPracticeUse(c==counts.end()?0:c->second,e->second.load);
        if(u<0.||!observed.emplace(p.first,u).second)return false;
    }
    return observed.size()==players.size();
}
// Every attribute that BookGrade can change is stored and independently
// verified. Native gameplay injury changes are not overwritten.
constexpr std::array<int,11> DevelopmentWriteFields={4,5,6,8,9,10,11,12,13,14,17};
constexpr char WriteSql[]="update 'YALP' set 'RWAP' = \x85 and 'HTCP' = \x85 and 'RACP' = \x85 and 'AHTP' = \x85 and 'RPKP' = \x85 and 'CAKP' = \x85 and 'KTBP' = \x85 and 'KATP' = \x85 and 'KBPP' = \x85 and 'KBRP' = \x85 and 'ATSP' = \x85 and 'RVOP' = \x85 and 'NETP' = \x85 where ('DIGP' = \x85) and ('DIOP' = \x85)\n";
bool Write(Player p) {
    int o=overall(p.pos,p.traits.data(),1),t=tendency(p.pos,p.exp==0,p.traits.data());
    if(o<12||o>99||t<0||t>3)return false;
    const auto&a=p.traits;
    if(query(nullptr,WriteSql,a[4],a[5],a[6],a[8],a[9],a[10],a[11],a[12],a[13],a[14],a[17],o,t,p.id,p.poid))return false;
    std::array<int,DevelopmentWriteFields.size()> result{};int v=-1,te=-1;
    if(query(nullptr,"select 'RWAP' into \x85 and 'HTCP' into \x85 and 'RACP' into \x85 and 'AHTP' into \x85 and 'RPKP' into \x85 and 'CAKP' into \x85 and 'KTBP' into \x85 and 'KATP' into \x85 and 'KBPP' into \x85 and 'KBRP' into \x85 and 'ATSP' into \x85 and 'RVOP' into \x85 and 'NETP' into \x85 from 'YALP' where ('DIGP' = \x85) and ('DIOP' = \x85)\n",
        &result[0],&result[1],&result[2],&result[3],&result[4],&result[5],&result[6],&result[7],&result[8],&result[9],&result[10],&v,&te,p.id,p.poid)||v!=o||te!=t)return false;
    for(size_t i=0;i<result.size();++i)if(result[i]!=a[DevelopmentWriteFields[i]])return false;
    return true;
}

constexpr char TechnicalAgeSql[]="update 'YALP' set 'HTCP' = \x85 and 'AHTP' = \x85 and 'KTBP' = \x85 and 'KATP' = \x85 and 'KBPP' = \x85 and 'KBRP' = \x85 and 'RVOP' = \x85 and 'NETP' = \x85 where ('DIGP' = \x85) and ('DIOP' = \x85)\n";
bool WriteAgeTechnical(const Player& p){
    const auto a=TechnicalRatings(p);
    if(query(nullptr,TechnicalAgeSql,a[0],a[1],a[2],a[3],a[4],a[5],p.ovr,p.tendency,p.id,p.poid))return false;
    TechnicalValues result{};int o=-1,t=-1;
    return !query(nullptr,"select 'HTCP' into \x85 and 'AHTP' into \x85 and 'KTBP' into \x85 and 'KATP' into \x85 and 'KBPP' into \x85 and 'KBRP' into \x85 and 'RVOP' into \x85 and 'NETP' into \x85 from 'YALP' where ('DIGP' = \x85) and ('DIOP' = \x85)\n",
        &result[0],&result[1],&result[2],&result[3],&result[4],&result[5],&o,&t,p.id,p.poid)&&result==a&&o==p.ovr&&t==p.tendency;
}
// Persist all non-native technical declines after native annual processing,
// before retirement, with the same verified identity and rollback as OL aging.
bool ApplyAnnualTechnical(){
    if(pendingTechnical.empty())return true;
    std::map<int,Player> aged;if(!ReadPlayers(aged,true))return false;
    std::vector<std::pair<Player,Player>> edits;
    for(const auto& entry:pendingTechnical){
        auto it=aged.find(entry.first);if(it==aged.end())return false;
        const auto& expected=entry.second;Player old=it->second;
        if(old.poid!=expected.poid||old.pos!=expected.pos||old.team!=expected.team||
           old.age!=expected.age||old.exp!=expected.exp||
           TechnicalRatings(old)!=expected.before)return false;
        for(size_t i=0;i<expected.after.size();++i)
            if(expected.after[i]<0||expected.after[i]>expected.before[i])return false;
        if(query(nullptr,"select 'NETP' into \x85 from 'YALP' where ('DIGP' = \x85) and ('DIOP' = \x85)\n",&old.tendency,old.id,old.poid)||
           old.tendency<0||old.tendency>3)return false;
        Player next=old;
        for(size_t i=0;i<expected.after.size();++i)next.traits[TechnicalAgeFields[i]]=expected.after[i];
        next.ovr=overall(next.pos,next.traits.data(),1);next.tendency=tendency(next.pos,next.exp==0,next.traits.data());
        if(next.ovr<12||next.ovr>99||next.tendency<0||next.tendency>3)return false;
        edits.emplace_back(old,next);
    }
    unsigned written=0;
    for(const auto& edit:edits){
        if(!WriteAgeTechnical(edit.second)){
            bool restore=WriteAgeTechnical(edit.first);
            for(unsigned j=0;j<written;++j)restore=WriteAgeTechnical(edits[j].first)&&restore;
            Gameplay::LogFormat(L"replacement-progression","ANNUAL technical write failure rollback=%d",restore?1:0);
            return false;
        }
        ++written;
    }
    Gameplay::LogFormat(L"replacement-progression","ANNUAL technical aging changed=%u",written);
    return true;
}

// Apply an all-player checkpoint after verified schedule completion. On a failed
// native SQL write, restore prior attributes before reporting a blocked week.
bool Commit(int yr,int stage,int phase,int low,int high) {
    std::map<int,Player> p;if(!ReadPlayers(p,false)){Err(L"player snapshot");return false;}
    if(yr!=yearState) {
        if(stage!=0){Err(L"year has no preseason reference");return false;}
        if(!TeamRead(teamRef)){Err(L"team reference");return false;}
        states.clear();yearState=yr;globalStage=-1;
    }
    if(stage<4&&stage<=globalStage)return true;
    if(stage!=4&&stage!=globalStage+1){Err(L"missed checkpoint");return false;}
    std::map<int,Evidence> ev;
    if(stage>0&&!Collect(yr,phase,low,high,p,ev)){Err(L"stat extraction");return false;}
    std::map<int,double> observed;
    if(!ReadObservedUse(yr,stage,phase,high,p,ev,observed)){Err(L"cumulative positional usage extraction");return false;}
    std::map<int,double> production;
    if(!ReadProductionQuality(yr,stage,p,production)){Err(L"cumulative production extraction");return false;}
    auto pending=states;
    std::vector<std::pair<Player,Player>> edits;
    for(auto& pair:p) {
        Player old=pair.second,next=old;if(old.pos==2)continue;
        auto key=Key(old,yr);auto i=pending.find(key);
        if(stage==4&&(ev[pair.first].scheduled<=0||(i!=pending.end()&&i->second.stage>=4)))continue;
        if(i==pending.end()){
            if(stage!=0){ // newly signed FA did not receive earlier club practice: start at current boundary
                auto s=Start(next,yr,seed);next.traits=old.traits;s.base=old.traits;s.stage=stage-1;s.work=0; i=pending.emplace(key,s).first;
            }else i=pending.emplace(key,Start(next,yr,seed)).first;
        }
        if(i->second.pos!=next.pos){if(stage==4)continue;auto s=Start(next,yr,seed);next.traits=old.traits;s.base=old.traits;s.stage=stage-1;s.work=0;i->second=s;}
        if(!Book(next,i->second,stage,ev[pair.first],seed,TrialCalibration,observed.at(pair.first),production.at(pair.first))){Err(L"development ledger");return false;}
        if(next.traits!=old.traits){
            for(int j=0;j<19;++j)if(next.traits[j]!=old.traits[j]&&
                std::find(DevelopmentWriteFields.begin(),DevelopmentWriteFields.end(),j)==DevelopmentWriteFields.end()){
                Err(L"development changed an unsupported attribute");return false;
            }
            edits.push_back({old,next});
          }
    }
    unsigned written=0;
    for(const auto& edit:edits)if(!Write(edit.second)){
        bool restore=Write(edit.first);for(unsigned j=0;j<written;++j)restore=Write(edits[j].first)&&restore;
        poison=!restore;Err(L"checkpoint write failed");return false;
    }else ++written;
    states=std::move(pending);globalStage=stage;
    Gameplay::LogFormat(L"replacement-progression","COMMIT year=%d stage=%d players=%u changed=%u",yr,stage,static_cast<unsigned>(p.size()),written);return true;
}
// Private temporary per-save test ledger. Checksum both files, exact basename,
// reject legacy/resumed saves without companion in this experimental build.
std::uint64_t FileHash(const std::filesystem::path& p) {
    std::ifstream f(p,std::ios::binary);if(!f)return 0;std::uint64_t h=1469598103934665603ull;char b[65536];unsigned long long size=0;
    do{f.read(b,sizeof b);auto n=f.gcount();size+=static_cast<unsigned long long>(n);if(size>100ull*1024*1024)return 0;
        for(std::streamsize j=0;j<n;++j){h^=static_cast<unsigned char>(b[j]);h*=1099511628211ull;}}while(f);
    return size&&f.eof()?Mix(h^size):0;
}
struct Header {char magic[8];std::uint64_t saveHash,seed;int year,aged,stage;unsigned n;Team teams[32];};
static_assert(sizeof(Header)==808&&sizeof(State)==216,"Progression companion wire format changed");
std::filesystem::path Slot(const char* name) {
    if(!name)return {};
    std::string s;
    // Native save name is a short user-provided ASCII string, never a path.
    for(size_t i=0;i<64;++i){const char c=name[i];if(!c)break;
        if(i==63||!(std::isalnum(static_cast<unsigned char>(c))||c==' '||c=='_'||c=='-'||c=='.'))return {};
        s+=c;}
    if(s.empty()||s=="."||s==".."||s.find("..")!=std::string::npos)return {};
    if(s.size()<4||_stricmp(s.c_str()+s.size()-4,".fra"))s+=".fra";
    // A repeated .fra stem would collide with a predecessor's long ledger
    // filename; do not assign or delete another generation's metadata.
    if(Ends(Lower(Path(s).stem().wstring()),L".fra"))return {};
    return saveDir/s;
}
std::uint64_t Check(const void* data,size_t n,std::uint64_t h=1469598103934665603ull){auto* b=static_cast<const unsigned char*>(data);for(size_t i=0;i<n;++i){h^=b[i];h*=1099511628211ull;}return h;}
// NPRT003 keeps the mechanical header/layout and 216-byte State records,
// followed by their original checksum and an explicit embedded display section.
// NPRT002 remains a strict historical format with no display inference.
bool KnownLedgerMagic(const Header& h){return !std::memcmp(h.magic,"NPRT002",8)||!std::memcmp(h.magic,"NPRT003",8);}
bool SaveState(const std::filesystem::path& slot){
    const auto hash=FileHash(slot);if(!hash||states.size()>4096)return false;
    Header h{};std::memcpy(h.magic,"NPRT003",8);h.saveHash=hash;h.seed=seed;h.year=yearState;h.aged=lastAged;h.stage=globalStage;h.n=static_cast<unsigned>(states.size());
    std::copy(teamRef.begin(),teamRef.end(),h.teams);
    auto dst=Ledger(slot);auto temp=Suffix(dst,L".tmp");
    auto sum=Check(&h,sizeof h);
    {std::ofstream f(temp,std::ios::binary|std::ios::trunc);if(!f)return false;f.write(reinterpret_cast<const char*>(&h),sizeof h);
     for(auto&e:states){f.write(reinterpret_cast<const char*>(&e.second),sizeof(State));sum=Check(&e.second,sizeof(State),sum);}
     f.write(reinterpret_cast<const char*>(&sum),sizeof sum);
     if(!CampDisplay::EncodeSection(f,displayHooksReady?&displayTape:nullptr,hash,h.seed))return false;
     f.flush();if(!f)return false;}
    HANDLE f=CreateFileW(temp.c_str(),GENERIC_WRITE,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(f==INVALID_HANDLE_VALUE)return false;
    const bool flushed=FlushFileBuffers(f)!=0;CloseHandle(f);
    return flushed&&MoveFileExW(temp.c_str(),dst.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)!=0;
}
bool LoadState(const std::filesystem::path& slot,const std::filesystem::path& src,Header& h,std::map<std::uint64_t,State>& map,CampDisplay::Tape* display=nullptr){
    std::ifstream f(src,std::ios::binary);if(!f)return false;
    f.read(reinterpret_cast<char*>(&h),sizeof h);
    if(!f||!KnownLedgerMagic(h)||!h.seed||h.n>4096||h.year< -1||h.year>=30||h.stage< -1||h.stage>4||h.aged< -1||h.aged>h.year||!h.saveHash||h.saveHash!=FileHash(slot))return false;
    if(h.year<0&&(h.n||h.stage!=-1))return false;
    auto sum=Check(&h,sizeof h);for(unsigned i=0;i<h.n;++i){State s{};f.read(reinterpret_cast<char*>(&s),sizeof s);
        if(!f||s.year!=h.year||s.pos<0||s.pos>20||s.stage<0||s.stage>h.stage||!std::isfinite(s.work)||s.work<0||s.work>1.201||!std::isfinite(s.rate)||!std::isfinite(s.score)||!map.emplace(s.key,s).second)return false;
        for(int j=0;j<19;++j)if(s.base[j]<0||s.base[j]>99||s.last[j]<-99||s.last[j]>99)return false;
        sum=Check(&s,sizeof s,sum);}
    std::uint64_t got=0;f.read(reinterpret_cast<char*>(&got),sizeof got);if(!f||got!=sum)return false;
    CampDisplay::Tape t{};
    if(!std::memcmp(h.magic,"NPRT003",8)){
        if(!CampDisplay::DecodeSection(f,h.saveHash,h.seed,t))return false;
    }else{char extra{};if(f.get(extra)||!f.eof())return false;}
    if(display)*display=std::move(t);
    return true;
}
bool ValidPair(const Path& slot,const Path& ledger){Header h{};std::map<std::uint64_t,State> m;return LoadState(slot,ledger,h,m);}
#include "CampDisplayRuntime.inl"
ReconcileResult Reconcile(bool cleanup){
    auto r=ReconcileStorage(saveDir,cleanup,ValidPair);
    if(r.renamed||r.removed||r.migrated||r.ambiguous||!r.ok)
        Gameplay::LogFormat(L"replacement-progression","Save storage reconciliation: renamed=%d removed=%d migrated=%d ambiguous=%d ok=%d",r.renamed,r.removed,r.migrated,r.ambiguous,r.ok?1:0);
    return r;
}
DWORD WINAPI WatchSaves(void*){
    HANDLE h=CreateFileW(saveDir.c_str(),FILE_LIST_DIRECTORY,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,nullptr,OPEN_EXISTING,FILE_FLAG_BACKUP_SEMANTICS,nullptr);
    if(h==INVALID_HANDLE_VALUE){Err(L"save-folder notifications unavailable; launch/save/load reconciliation remains active");return 0;}
    Gameplay::LogComponent(L"replacement-progression",L"Save-folder lifecycle watcher active.");
    alignas(DWORD) unsigned char buffer[16384]{};DWORD size=0;
    std::wstring pendingOld;
    while(ReadDirectoryChangesW(h,buffer,sizeof buffer,FALSE,FILE_NOTIFY_CHANGE_FILE_NAME,&size,nullptr,nullptr)){
        std::vector<std::pair<std::wstring,std::wstring>> renames;
        for(DWORD off=0;off+offsetof(FILE_NOTIFY_INFORMATION,FileName)<=size;){
            const auto* f=reinterpret_cast<const FILE_NOTIFY_INFORMATION*>(buffer+off);
            if(f->FileNameLength%sizeof(wchar_t)||off+offsetof(FILE_NOTIFY_INFORMATION,FileName)+f->FileNameLength>size)break;
            std::wstring name(f->FileName,f->FileNameLength/sizeof(wchar_t));
            if(f->Action==FILE_ACTION_RENAMED_OLD_NAME)pendingOld=name;
            else if(f->Action==FILE_ACTION_RENAMED_NEW_NAME&&!pendingOld.empty()){
                renames.emplace_back(pendingOld,name);pendingOld.clear();
            }else if(f->Action!=FILE_ACTION_REMOVED)pendingOld.clear();
            if(!f->NextEntryOffset||f->NextEntryOffset>size-off)break;
            off+=f->NextEntryOffset;
        }
        // Process explicit rename pairs before general orphan cleanup. Native
        // Save As writes are handled directly by SaveHook, including overwrite.
        {std::lock_guard<std::recursive_mutex> lock(storageLock);
        for(const auto& e:renames)if(RenameStorage(saveDir,e.first,e.second,ValidPair))
            Gameplay::LogComponent(L"replacement-progression",L"Existing progression history followed a verified native rename.");
        // A save may be transiently absent during an external rename. Only
        // remove unresolved names after another stable directory observation.
        Reconcile(false);}
        Sleep(500);
        {std::lock_guard<std::recursive_mutex> lock(storageLock);if(pendingOld.empty())Reconcile(true);}
    }
    CloseHandle(h);return 0;
}

// After a successful Save As over another franchise, the recovery pair
// must be the active source's last saved generation, not the overwritten
// destination's unrelated career. Previous destination is still available
// for rollback during the save transaction, until publication succeeds.
bool FixBackupLineage(const Path& slot){
    Header h{};std::map<std::uint64_t,State> m;
    const auto nb=NativeBackup(slot),nl=Backup(Ledger(slot));
    if(!activeSlot.empty()&&Lower(activeSlot.wstring())!=Lower(slot.wstring())&&LoadState(activeSlot,Ledger(activeSlot),h,m)&&h.seed==seed){
        if(AtomicCopy(activeSlot,nb)&&AtomicCopy(Ledger(activeSlot),nl)&&ValidPair(nb,nl))return true;
    }
    m.clear();h={};if(LoadState(nb,nl,h,m)&&h.seed==seed)return true;
    // No proven prior generation for this career; remove only generated
    // backup files. Never recover an unrelated career.
    const bool a=!Exists(nb)||DeleteFileW(nb.c_str())!=0,b=!Exists(nl)||DeleteFileW(nl.c_str())!=0;
    return a&&b;
}

int __cdecl SaveHook(unsigned type,const char* name,unsigned a,unsigned b){
    if((type&0xffffu)!=12)return nativeSave(type,name,a,b);
    std::lock_guard<std::recursive_mutex> lock(storageLock);Reconcile(false);
    Calendar c{};
    if(CalendarRead(c)&&Fresh(c)&&(!enabled||(c.phase==10&&yearState>=0)))Initialize();
    if(poison||!enabled){Err(L"franchise save requires initialized replacement state; start fresh or restore predecessor");return Failure;}
    auto slot=Slot(name);if(slot.empty()){Err(L"unrecognized save slot");return Failure;}
    if(!PrepareOverwrite(slot,ValidPair)){Err(L"cannot safely preserve previous save pair; use a different save name");return Failure;}
    DisplayLateFirstSeen();
    const bool wasLegacy=Exists(slot)&&!Exists(Ledger(slot))&&!ValidPair(NativeBackup(slot),Backup(Ledger(slot)));
    const int rc=nativeSave(type,name,a,b);
    if(!rc&&SaveState(slot)&&ValidPair(slot,Ledger(slot))){
        const bool lineage=FixBackupLineage(slot);activeSlot=slot;if(!lineage){Err(L"valid new save published, but unrelated backup cleanup failed");return Failure;}
        Gameplay::LogComponent(L"replacement-progression",L"Save ledger committed.");return 0;
    }
    if(RestorePair(slot,ValidPair))Err(L"save publication failed; previous valid pair restored");
    else if(wasLegacy&&AtomicCopy(LegacyBackup(slot),slot)){
        const auto ledger=Ledger(slot);if(Exists(ledger))MoveFileExW(ledger.c_str(),Suffix(ledger,L".failed").c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH);
        Err(L"save publication failed; previous legacy save preserved for predecessor runtime");
    }
    else Err(L"save publication failed; no verified preceding pair, use another slot");
    return rc?rc:Failure;
}
int __cdecl LoadHook(unsigned type,const char* name,unsigned a,unsigned b){
    if((type&0xffffu)!=12)return nativeLoad(type,name,a,b);
    std::lock_guard<std::recursive_mutex> lock(storageLock);const auto reconciliation=Reconcile(false);
    const auto slot=Slot(name);Header h{};std::map<std::uint64_t,State> map;CampDisplay::Tape display{};
    if(slot.empty()){Err(L"unrecognized load slot");return Failure;}
    if(!reconciliation.ok){Err(L"progression storage unavailable; no recovery attempted");return Failure;}
    const auto key=Lower(slot.filename().wstring());if(std::find(reconciliation.unresolved.begin(),reconciliation.unresolved.end(),key)!=reconciliation.unresolved.end()){Err(L"unresolved rename association; no other franchise backup will be loaded");return Failure;}
    if(!LoadState(slot,Ledger(slot),h,map,&display)){
        Header backupHeader{};std::map<std::uint64_t,State> backupMap;
        const bool expectedLineage=KnownLedgerMagic(h)&&h.seed!=0;
        if(expectedLineage&&LoadState(NativeBackup(slot),Backup(Ledger(slot)),backupHeader,backupMap)&&backupHeader.seed!=h.seed){Err(L"recovery backup belongs to a different franchise; no recovery attempted");return Failure;}
        if(!RestorePair(slot,ValidPair)){Err(L"no matching progression pair or recovery; start fresh or restore predecessor");return Failure;}
        map.clear();h={};
        if(!LoadState(slot,Ledger(slot),h,map,&display)){Err(L"recovery validation failed");return Failure;}
        Gameplay::LogComponent(L"replacement-progression",L"Recovered previous valid save pair.");
    }
    const int rc=nativeLoad(type,name,a,b);if(rc)return rc;
    Reset();enabled=true;seed=h.seed;yearState=h.year;lastAged=h.aged;globalStage=h.stage;states=std::move(map);
    std::copy(std::begin(h.teams),std::end(h.teams),teamRef.begin());activeSlot=slot;DisplayRestore(std::move(display),h);return 0;
}

void __cdecl GameCallback(void* row,void* ctx,unsigned char* dirty){
    if(!enabled){oldGame(row,ctx,dirty);return;}
    if(dirty)*dirty=0;
}
extern "C" void __cdecl ReplaceAge(void* row){
    if(!agedReady||!row)return;
    auto r=[&](int i)->int&{return *reinterpret_cast<int*>(static_cast<unsigned char*>(row)+16*i);};
    auto it=agingPlayers.find(r(0));if(it==agingPlayers.end()){poison=true;return;}
    Player p=it->second;p.age=r(3);p.exp=r(4);
    const int ix[]={0,1,2,3,7,9,15,17,18};
    for(int i=0;i<9;++i)p.traits[ix[i]]=r(7+i);
    // Combined Trial77: use only a matching completed current-season ledger.
    // Key after native PAGE/PYRP increment is invariant against prior season.
    const auto state=states.find(Key(p,yearState+1));
    const State* performance=state==states.end()?nullptr:&state->second;
    Age(p,yearState,seed,true,TrialCalibration,performance);
    const auto before=TechnicalRatings(it->second),after=TechnicalRatings(p);
    if(before!=after){
        if(p.pos<0||p.pos>=19||p.age!=it->second.age+1||p.exp!=it->second.exp+1||
           !pendingTechnical.emplace(p.id,TechnicalAgeChange{p.poid,p.pos,p.team,p.age,p.exp,before,after}).second){poison=true;return;}
    }
    for(int i=0;i<9;++i)r(7+i)=p.traits[ix[i]];
}
__declspec(naked) void AgeBridge(){
    __asm {
        cmp byte ptr [agedReady],0
        je native
        pushfd
        pushad
        push esi
        call ReplaceAge
        add esp,4
        popad
        popfd
        jmp dword ptr [afterAge]
    native:
        movzx ecx,byte ptr [ebx]
        imul ecx,[edi]
        jmp dword ptr [originalAge]
    }
}
int __cdecl AnnualHook(unsigned arg){
    if(!enabled)return nativeAnnual(arg);
    int phase=-1,option=0;
    bool valid=!query(nullptr,"select 'TSES' into \x85 from 'IAES'\n",&phase);
    if(valid&&phase!=9)valid=!query(nullptr,"select 'PLPO' into \x85 from 'TPOM'\n",&option);
    const auto action=AnnualPlan(enabled,valid,phase,option,poison,yearState,lastAged,globalStage);
    if(action==AnnualAction::Native){
        Gameplay::LogFormat(L"replacement-progression","Native non-aging transition phase=%d option=%d",phase,option);
        return nativeAnnual(arg);
    }
    if(action==AnnualAction::Duplicate)return 0;
    if(action==AnnualAction::Block){Err(valid?L"annual before all regular checkpoints or invalid state":L"annual native gate unavailable");return Failure;}
    agingPlayers.clear();pendingTechnical.clear();if(!ReadPlayers(agingPlayers,true)){Err(L"annual player roster");return Failure;}
    agedReady=true;const int rc=nativeAnnual(arg);agedReady=false;agingPlayers.clear();
    if(rc||poison){pendingTechnical.clear();poison=true;return Failure;}
    const bool technicalOK=ApplyAnnualTechnical();pendingTechnical.clear();
    if(!technicalOK){poison=true;Err(L"annual technical aging failed; reload the last saved checkpoint");return Failure;}
    lastAged=yearState;Gameplay::LogFormat(L"replacement-progression","ANNUAL completed year=%d",yearState);return 0;
}
// Retirement is the later native MCSA14 function, not the annual rating callback.
int __cdecl RetirementHook(){
    // Exact sole direct caller; all private query cursors close before native opens its own.
    if(_ReturnAddress()!=image+0x3794b8)return nativeRetirement();
    std::lock_guard<std::recursive_mutex> lock(storageLock);
    if(retirementThread){
        const DWORD prior=retirementThread;retirementThread=0;
        int rc=nativeRetirement();retirementThread=prior;return rc;
    }
    if(!enabled||poison||!seed||lastAged!=yearState||globalStage<3){
        Gameplay::LogFormat(L"retirement-longevity","Stock fallback: progression checkpoint ready=%d aged=%d year=%d stage=%d",enabled&&!poison&&seed?1:0,lastAged,yearState,globalStage);
        return nativeRetirement();
    }
    Calendar c{};int stage=-1;
    if(!CalendarRead(c)||c.mode!=2||c.year!=yearState||query(nullptr,"select 'ASCM' into \x85 from 'NIOM'\n",&stage)||stage!=14){
        Gameplay::LogFormat(L"retirement-longevity","Stock fallback: calendar year=%d expected=%d mode=%d stage=%d",c.year,yearState,c.mode,stage);
        return nativeRetirement();
    }
    retirementPlayers.clear();retirementInjured.clear();
    bool ok=false;
    try {
        if(ReadPlayers(retirementPlayers,true)){
            constexpr std::array<const char*,1> inf={"DIGP"};
            std::vector<std::array<int,1>> inj;
            if(ReadRows("YJNI",inf,inj,"")){
                ok=true;
                for(const auto& a:inj){
                    if(a[0]<0||a[0]>=32768){ok=false;break;}
                    retirementInjured.insert(a[0]);
                }
            }
        }
    } catch (const std::exception&) { ok=false; }
    if(!ok){
        retirementPlayers.clear();retirementInjured.clear();
        Gameplay::LogComponent(L"retirement-longevity",L"Stock fallback: native player or injury census unavailable.");
        return nativeRetirement();
    }
    retirementThread=GetCurrentThreadId();retirementDeferrals=0;
    const int rc=nativeRetirement();
    retirementThread=0;retirementPlayers.clear();retirementInjured.clear();
    Gameplay::LogFormat(L"retirement-longevity","Native ordinary retirement year=%d deferred=%u result=%d",yearState,retirementDeferrals,rc);
    return rc;
}
extern "C" int __cdecl AdjustNativeRetirement(const void* frame,int score){
    if(!frame||score>45||score<0||!retirementThread||retirementThread!=GetCurrentThreadId())return score;
    const auto* f=static_cast<const unsigned char*>(frame);
    const auto read=[&](unsigned off){int v{};std::memcpy(&v,f+off,sizeof v);return v;};
    const int id=read(0x14),team=read(0x18),ovr=read(0x20),phase=read(0x24),eff=read(0x2c),pos=read(0x30),age=read(0x34),plpl=read(0x3c);
    const auto it=retirementPlayers.find(id);
    if(it==retirementPlayers.end()||retirementInjured.count(id))return score;
    const Player& p=it->second;
    if(p.team!=team||p.ovr!=ovr||p.pos!=pos||p.age!=age||p.pos<0||p.pos>20)return score;
    // Native PLRP packed PAGE/RERA tables are the exact source just used by native.
    const auto* rules=image+0xa50904+2*p.pos;
    const int adjusted=Longevity::AdjustScore(p,yearState,seed,score,eff,phase,plpl,true,rules[0],rules[1]);
    if(adjusted!=score)++retirementDeferrals;
    return adjusted;
}
__declspec(naked) void RetirementBridge(){
    __asm {
        pushfd
        pushad
        lea eax,[esp+36]
        push edx
        push eax
        call AdjustNativeRetirement
        add esp,8
        mov [esp+20],eax
        popad
        popfd
        cmp edx,45
        jg deferred
        jmp dword ptr [retirementContinue]
    deferred:
        jmp dword ptr [retirementSkip]
    }
}
template<std::size_t N> bool Match(unsigned rva,const unsigned char(&sig)[N]) {
    MEMORY_BASIC_INFORMATION m{};auto* p=image+rva;
    return VirtualQuery(p,&m,sizeof m)&&m.AllocationBase==image&&m.State==MEM_COMMIT&&!(m.Protect&(PAGE_NOACCESS|PAGE_GUARD))&&
      p+N<=static_cast<unsigned char*>(m.BaseAddress)+m.RegionSize&&!std::memcmp(p,sig,N);
}
bool InstallDisplayHooks(){
    constexpr unsigned char oldSig[]={0xe8,0xd8,0x8b,0x7,0x0,0x8b,0x4c,0x24,0x14,0x83,0xc4,0x14};
    constexpr unsigned char deltaSig[]={0xe8,0xe5,0x8a,0x7,0x0,0x8b,0x4c,0x24,0x1c,0x83,0xc4,0x14};
    constexpr unsigned char campSig[]={0x51,0x68,0xf0,0x97,0x8d,0x0,0xe8,0x85,0x78,0xf7,0xff,0x6a};
    constexpr unsigned char outerSig[]={0x51,0x6a,0x1f,0x6a,0x17,0x68,0xfc,0xe5,0x87,0x0,0x6a,0x0};
    constexpr unsigned char campCall[]={0xe8,0x77,0xfc,0xff,0xff,0x85,0xc0,0x75,0x18,0xe8,0x9e,0xd9};
    constexpr unsigned char secondCall[]={0xe8,0xf7,0xfb,0xff,0xff,0x59,0xc3,0xcc,0xcc,0xcc,0xcc,0xcc};
    constexpr unsigned char tailSig[]={0xe9,0xe2,0xfb,0xff,0xff,0xc3,0xcc,0x83,0xec,0x14,0x56,0x57};
    constexpr unsigned char campState[]={0xe8,0xa0,0x59,0xfc,0xff,0x83,0xc4,0x3c,0xc3,0xcc,0xcc,0xcc};
    constexpr unsigned char stageSig[]={0xe8,0x6b,0xc5,0xf3,0xff,0x83,0xc4,0x10,0x59,0xc3,0xe8,0xa1};
    constexpr unsigned char noCampSig[]={0xe8,0xa1,0xf7,0xff,0xff,0x59,0xc3,0xcc,0xcc,0xcc,0xcc,0xcc};
    if(reinterpret_cast<std::uintptr_t>(image)!=0x400000||
      !Match(0x23d2d3,oldSig)||!Match(0x23d3c6,deltaSig)||!Match(0x3798e0,campSig)||!Match(0x379be0,outerSig)||
      !Match(0x379c64,campCall)||!Match(0x379ce4,secondCall)||!Match(0x379cf9,tailSig)||
      !Match(0x2f050b,campState)||!Match(0x379940,stageSig)||!Match(0x37994a,noCampSig))return false;
    displayOldQueryStock=image+0x23d2d3;displayDeltaQueryStock=image+0x23d3c6;
    displayCampStock=image+0x3798e0;displayCampOuterStock=image+0x379be0;
    if(DetourTransactionBegin()!=NO_ERROR)return false;
    if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR||
      DetourAttach(&displayOldQueryStock,DisplayOldBridge)!=NO_ERROR||
      DetourAttach(&displayDeltaQueryStock,DisplayDeltaBridge)!=NO_ERROR||
      DetourAttach(&displayCampStock,DisplayCampBridge)!=NO_ERROR||
      DetourAttach(&displayCampOuterStock,DisplayCampOuterBridge)!=NO_ERROR){
        DetourTransactionAbort();return false;
    }
    return DetourTransactionCommit()==NO_ERROR;
}
bool Patch(void* addr,const void* bytes,size_t n){
    DWORD old{},unused{};if(!VirtualProtect(addr,n,PAGE_EXECUTE_READWRITE,&old))return false;
    std::memcpy(addr,bytes,n);const bool ok=FlushInstructionCache(GetCurrentProcess(),addr,n)!=0;
    return VirtualProtect(addr,n,old,&unused)&&ok&&!std::memcmp(addr,bytes,n);
}
}
int Finish(unsigned week,unsigned /*phase*/){
    if(!installed)return 0;
    Calendar c{};if(!CalendarRead(c))return enabled?Failure:0;
    if(!enabled&&Fresh(c))Initialize();
    if(c.mode==2&&c.oplp==1&&!enabled){Err(L"replacement test franchise was not initialized");return Failure;}
    if(!enabled||c.oplp!=1||c.mode!=2)return 0;
    if(poison)return Failure;
    if(c.year<0||c.year>29)return Failure;
    int stage=-1,lo=0,hi=0;
    // SEST 9 preseason; WeekStateRecovery observes completion before advance.
    if(c.phase==9&&week==2){stage=0;}
    else if(c.phase==0&&c.kind==25){if(week==4){stage=1;lo=0;hi=4;}else if(week==10){stage=2;lo=5;hi=10;}else if(week==17){stage=3;lo=11;hi=17;}}
    else if(c.phase==0&&c.kind>=50&&c.kind<=125&&week>=18&&week<=21&&globalStage>=3){stage=4;lo=static_cast<int>(week);hi=lo;}
    if(stage<0)return 0;
    DisplayLateFirstSeen();
    if(!Commit(c.year,stage,c.kind,lo,hi)){poison=true;return Failure;}return 0;
}
void Begin(){if(!installed)return;Calendar c{};if(!enabled&&CalendarRead(c)&&Fresh(c))Initialize();DisplayLateFirstSeen();}
Gameplay::ModuleResult Install(const Gameplay::ModuleContext& ctx) {
    using S=Gameplay::ModuleStatus;if(installed)return {S::Active};image=ctx.image;
    constexpr unsigned char regSig[]={0x68,0x20,0x9d,0x76,0x00,0xe8};
    constexpr unsigned char ageSig[]={0x0f,0xb6,0x0b,0x0f,0xaf,0x0f};
    constexpr unsigned char saveSig[]={0x81,0xec,0x84,0x01,0x00,0x00,0x56,0x57,0x6a,0x40,0x68,0x47,0xaa,0x80,0x00};
    constexpr unsigned char loadSig[]={0x81,0xec,0x84,0x01,0x00,0x00,0x53,0x56,0x57,0x6a,0x40,0x68,0x47,0xaa,0x80,0x00};
    constexpr unsigned char annualSig[]={0x83,0xec,0x08,0x8d,0x44,0x24,0x04,0x50};
    constexpr unsigned char retirementSig[]={0x83,0xec,0x5c,0x53,0x55,0x8d,0x44,0x24,0x24};
    constexpr unsigned char retirementCallerSig[]={0xe8,0x88,0xd5,0x08,0x00,0x8b,0xf0};
    constexpr unsigned char retirementScoreSig[]={0x83,0xfa,0x2d,0x0f,0x8f,0x5e,0x01,0x00,0x00};
    constexpr unsigned char querySig[]={0xa1,0x00,0xa6,0xe1,0x00,0x8b,0x15,0x04,0xa6,0xe1,0x00};
    if(reinterpret_cast<std::uintptr_t>(image)!=0x400000||!Match(0x36c9c7,regSig)||!Match(0x36be70,ageSig)||!Match(0x1e6f80,saveSig)||!Match(0x1e7090,loadSig)||!Match(0x36c6a0,annualSig)||!Match(0x2b5eb0,querySig)||!Match(0x406a40,retirementSig)||!Match(0x3794b3,retirementCallerSig)||!Match(0x406ddb,retirementScoreSig))
        return {ctx.startup?S::Pending:S::Failed,L"Replacement progression signature mismatch"};
    query=reinterpret_cast<Query>(image+0x2b5eb0);closeCursor=reinterpret_cast<Close>(image+0x2b3750);
    overall=reinterpret_cast<Overall>(image+0x30a750);tendency=reinterpret_cast<Tendency>(image+0x305c90);
    oldGame=reinterpret_cast<Callback>(image+0x369d20);
    originalAge=reinterpret_cast<std::uintptr_t>(image+0x36be76);afterAge=reinterpret_cast<std::uintptr_t>(image+0x36bead);
    wchar_t path[MAX_PATH]{};if(!GetModuleFileNameW(nullptr,path,MAX_PATH))return {S::Failed};
    saveDir=std::filesystem::path(path).parent_path()/L"Saves"/L"Saved";
    if(!EnsureStorage(saveDir))return {S::Failed,L"Cannot create or validate Saves/Progression"};
    Reconcile(true);
    nativeSave=reinterpret_cast<Save>(image+0x1e6f80);nativeLoad=reinterpret_cast<Save>(image+0x1e7090);nativeAnnual=reinterpret_cast<Annual>(image+0x36c6a0);
    nativeRetirement=reinterpret_cast<Retirement>(image+0x406a40);
    retirementContinue=reinterpret_cast<std::uintptr_t>(image+0x406de4);retirementSkip=reinterpret_cast<std::uintptr_t>(image+0x406f42);
    if(DetourTransactionBegin()!=NO_ERROR)return {S::Failed};
    if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR||DetourAttach(reinterpret_cast<PVOID*>(&nativeSave),SaveHook)!=NO_ERROR||
       DetourAttach(reinterpret_cast<PVOID*>(&nativeLoad),LoadHook)!=NO_ERROR||
       DetourAttach(reinterpret_cast<PVOID*>(&nativeAnnual),AnnualHook)!=NO_ERROR||
       DetourAttach(reinterpret_cast<PVOID*>(&nativeRetirement),RetirementHook)!=NO_ERROR){DetourTransactionAbort();return {S::Failed};}
    unsigned char j[6]={0xe9,0,0,0,0,0x90};auto off=static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&AgeBridge)-reinterpret_cast<std::uintptr_t>(image+0x36be75));
    std::memcpy(j+1,&off,4);auto cb=reinterpret_cast<std::uint32_t>(&GameCallback);
    unsigned char rj[9]={0xe9,0,0,0,0,0x90,0x90,0x90,0x90};
    auto roff=static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&RetirementBridge)-reinterpret_cast<std::uintptr_t>(image+0x406de0));std::memcpy(rj+1,&roff,4);
    if(!Patch(image+0x36be70,j,6)||!Patch(image+0x36c9c8,&cb,4)||!Patch(image+0x406ddb,rj,9)){
        Patch(image+0x36be70,ageSig,6);Patch(image+0x36c9c8,regSig+1,4);Patch(image+0x406ddb,retirementScoreSig,9);DetourTransactionAbort();return {S::Failed};}
    if(DetourTransactionCommit()!=NO_ERROR){Patch(image+0x36be70,ageSig,6);Patch(image+0x36c9c8,regSig+1,4);Patch(image+0x406ddb,retirementScoreSig,9);return {S::Failed};}
    installed=true;
    Gameplay::LogComponent(L"retirement-longevity",L"Native ordinary retirement and rare durable QB aging exploratory hooks armed.");
    displayHooksReady=ctx.startup&&InstallDisplayHooks();
    Gameplay::LogFormat(L"camp-display","optional cumulative display hooks=%u",displayHooksReady?1u:0u);
    HMODULE held=nullptr;
    if(GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&WatchSaves),&held)){
        HANDLE watcher=CreateThread(nullptr,0,WatchSaves,nullptr,0,nullptr);
        if(watcher)CloseHandle(watcher);else Err(L"could not start save-folder watcher; launch/save/load reconciliation remains active");
    }else Err(L"could not pin save-folder watcher; launch/save/load reconciliation remains active");
    return {S::Active,L"Replacement progression Trial 50: paired position and career-stage balance; paired ledger, native writers bypassed only when active"};
}
}
