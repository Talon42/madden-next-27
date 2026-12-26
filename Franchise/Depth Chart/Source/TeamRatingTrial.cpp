// Display-side team overall recalibration.
// Only verified UI callback query outputs are adjusted; native TEAM records remain untouched.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include "TeamRatingScale.h"
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../../Gameplay/Runtime/Diagnostics.h"

namespace TeamRatingTrial {
namespace {
using Query=int(__cdecl*)(void*,const char*,...);
using Close=int(__cdecl*)(void*);
constexpr unsigned OverallTag=0x564f5254;
constexpr unsigned ChartTag=0x54484344, PlayersTag=0x59414c50;
unsigned char* image=nullptr;
Query query=nullptr;
Close closeCursor=nullptr;
volatile LONG reading=0, reports=0;
struct Cursor { unsigned handle,tag,record,flags; };
struct Player { unsigned id,grade; };
struct Entry { ULONGLONG when; unsigned result; bool valid,checked; };
Entry cache[33]{};

bool End(int rc) {return rc==0x14 || rc==0x15 || rc==0x17;}
bool Match(const void* address,const unsigned char* expected,size_t count) {
    MEMORY_BASIC_INFORMATION mbi{};
    if(!VirtualQuery(address,&mbi,sizeof mbi)||mbi.AllocationBase!=image||
       mbi.State!=MEM_COMMIT||(mbi.Protect&(PAGE_GUARD|PAGE_NOACCESS)))return false;
    const auto offset=reinterpret_cast<std::uintptr_t>(address)-reinterpret_cast<std::uintptr_t>(mbi.BaseAddress);
    return count<=mbi.RegionSize && offset<=mbi.RegionSize-count && !std::memcmp(address,expected,count);
}
bool Fresh(unsigned team,unsigned& rating) {
    constexpr char openChart[]="declare \x8a cursor for select * from \x8c where ('DIGT' = \x85)\n";
    constexpr char fetchChart[]="fetch from \x8a 'SOPP' into \x85 and 'pedd' into \x85 and 'DIGP' into \x85\n";
    constexpr char openPlayers[]="declare \x8a cursor for select * from \x8c where ('DIGT' = \x85) order by 'DIGP' asc\n";
    constexpr char fetchPlayers[]="fetch from \x8a 'DIGP' into \x85 and 'RVOP' into \x85\n";
    std::array<unsigned,TeamRating::Slots.size()> ids{},grades{};
    ids.fill(0xffffffffu); grades.fill(999);
    Cursor c{0,0,0xffffffffu,0};
    int rc=query(nullptr,openChart,&c,ChartTag,team);
    bool good=!rc;
    unsigned count=0;
    if(good) {
        while(true) {
            unsigned pos=999,depth=999,id=0xffffffffu;
            rc=query(nullptr,fetchChart,&c,&pos,&depth,&id);
            if(rc)break;
            if(++count>128 || pos>=26 || depth>=32 || id>=0x7fff) {good=false;break;}
            for(size_t i=0;i<TeamRating::Slots.size();++i) {
                auto s=TeamRating::Slots[i];
                if(s.position==pos && s.depth==depth) {
                    if(ids[i]!=0xffffffffu) good=false;
                    ids[i]=id;
                }
            }
            if(!good)break;
        }
    }
    if(c.handle&&closeCursor(&c))good=false;
    if(!good||!End(rc))return false;
    for(auto id:ids) if(id==0xffffffffu)return false;
    c={0,0,0xffffffffu,0};
    rc=query(nullptr,openPlayers,&c,PlayersTag,team);
    good=!rc; count=0;
    if(good) {
        while(true) {
            Player p{0xffffffffu,999};
            rc=query(nullptr,fetchPlayers,&c,&p.id,&p.grade);
            if(rc)break;
            if(++count>110 || p.id>=0x7fff || p.grade>99) {good=false;break;}
            for(size_t i=0;i<ids.size();++i)if(ids[i]==p.id) {
                if(grades[i]!=999)good=false;
                grades[i]=p.grade;
            }
            if(!good)break;
        }
    }
    if(c.handle&&closeCursor(&c))good=false;
    if(!good||!End(rc))return false;
    return TeamRating::Score(grades,rating);
}
bool SafeFresh(unsigned team,unsigned& result) {
    __try { return Fresh(team,result); }
    __except(EXCEPTION_EXECUTE_HANDLER) { return false; }
}
void Adjust(unsigned route,unsigned team,unsigned field,unsigned* output,int rc) {
    if(rc||field!=OverallTag||!output||team>32||*output>99)return;
    if(InterlockedCompareExchange(&reading,1,0)!=0)return;
    auto& e=cache[team];
    const auto now=GetTickCount64();
    if(!e.checked || now-e.when>=250) {
        unsigned rating=0;
        e.valid=SafeFresh(team,rating);
        e.result=rating;e.when=now;e.checked=true;
    }
    if(e.valid)*output=e.result;
    const LONG flag=1L<<(route+(e.valid?0:8));
    if(!(InterlockedOr(&reports,flag)&flag)) {
        wchar_t msg[160]{};
        swprintf_s(msg,L"team-rating: UI path %u %ls (TGID %u, rating %u)",route,
            e.valid?L"fresh depth-chart calculation":L"native fallback (no complete current lineup)",team,*output);
        Gameplay::Log(msg);
    }
    InterlockedExchange(&reading,0);
}
// 1648f6: team-selection UI callback passes field, output, scalar team id.
int __cdecl MatchupQuery(void* ctx,const char* sql,unsigned field,unsigned* output,unsigned team) {
    const int rc=query(ctx,sql,field,output,team);
    Adjust(0,team,field,output,rc);return rc;
}
// 187d6a and 22b779: presentation row cursor, field and output.
// Both stock callers put TGID (word) at cursor+4 immediately before the call.
int __cdecl RowQuery(void* ctx,const char* sql,const Cursor* row,unsigned field,unsigned* output) {
    const unsigned team=row?row->tag&0xffffu:0xffffffffu;
    const int rc=query(ctx,sql,row,field,output);
    Adjust(1,team,field,output,rc);return rc;
}
int __cdecl TextQuery(void* ctx,const char* sql,const Cursor* row,unsigned field,unsigned* output) {
    const unsigned team=row?row->tag&0xffffu:0xffffffffu;
    const int rc=query(ctx,sql,row,field,output);
    Adjust(2,team,field,output,rc);return rc;
}
// The four additional calls are reached exclusively through the UI scripting
// dispatcher installed at VA 575DE0 -> 67F7E0. Their SQL returns several
// display fields; pass the native query every argument in original order, then
// replace only its Overall output. The SQL literals are pinned at activation.
constexpr char teamVectorSql[]="select 'DIGT' into \x82 and 'VORT' into \x82 and 'FORT' into \x82 and 'EDRT' into \x82 and 'BQRT' into \x82 and 'RRWT' into \x82 and 'BRRT' into \x82 from 'MAET' where 'DIGT' = \x85\n";
constexpr char unitRbWrSql[]="select 'VORT' into \x82 and 'FORT' into \x82 and 'EDRT' into \x82 and 'BQRT' into \x82 and 'BRRT' into \x82 and 'RRWT' into \x82 from 'MAET' where 'DIGT' = \x82\n";
constexpr char unitWrRbSql[]="select 'VORT' into \x82 and 'FORT' into \x82 and 'EDRT' into \x82 and 'BQRT' into \x82 and 'RRWT' into \x82 and 'BRRT' into \x82 from 'MAET' where 'DIGT' = \x82\n";
template<unsigned Route>
int __cdecl TeamVectorQuery(void* ctx,const char* sql,unsigned* id,unsigned* overall,unsigned* offense,
    unsigned* defense,unsigned* qb,unsigned* wr,unsigned* rb,unsigned team) {
    const int rc=query(ctx,sql,id,overall,offense,defense,qb,wr,rb,team);
    if(!ctx && sql==reinterpret_cast<const char*>(image+0x434020) && !rc && id && *id==team)
        Adjust(Route,team,OverallTag,overall,rc);
    return rc;
}
template<unsigned Route,unsigned SqlRva>
int __cdecl UnitVectorQuery(void* ctx,const char* sql,unsigned* overall,unsigned* offense,
    unsigned* defense,unsigned* qb,unsigned* slot4,unsigned* slot5,unsigned team) {
    const int rc=query(ctx,sql,overall,offense,defense,qb,slot4,slot5,team);
    if(!ctx && sql==reinterpret_cast<const char*>(image+SqlRva))
        Adjust(Route,team,OverallTag,overall,rc);
    return rc;
}
struct Patch { unsigned rva; unsigned char before[5]; const void* target; DWORD protect; };
}
Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& context) {
    using S=Gameplay::ModuleStatus;
    static bool active=false;
    if(active)return {S::Active};
    if(context.version!=Gameplay::GameVersion::UsPatch6||
        reinterpret_cast<std::uintptr_t>(context.image)!=0x400000)return {S::Unsupported};
    image=context.image;
    constexpr unsigned char queryBytes[]={0xa1,0x00,0xa6,0xe1,0x00,0x8b,0x15,0x04,0xa6,0xe1,0x00,0x83,0xec,0x0c,0x53};
    constexpr unsigned char closeBytes[]={0x8b,0x54,0x24,0x04,0x8b,0x42,0x0c,0x85,0xc0,0x74,0x7a,0xc7};
    // Explicit surrounding bytes pin argument ordering and subsequent stack cleanup.
    constexpr unsigned char a[]={0x37,0x51,0x52,0x68,0xf4,0xf5,0x81,0x00,0x6a,0x00,0xe8,0xb5,0x15,0x15,0x00,0x83,0xc6,0x04,0x83,0xc4,0x14};
    constexpr unsigned char b[]={0x00,0x6a,0x00,0x66,0x89,0x0d,0x64,0x0e,0x8b,0x00,0xe8,0x41,0xe1,0x12,0x00,0x8b,0x44,0x24,0x14,0x83,0xc4,0x14};
    constexpr unsigned char c[]={0x81,0x00,0x52,0x66,0x89,0x35,0x7c,0x54,0x8c,0x00,0xe8,0x32,0xa7,0x08,0x00,0x8b,0x54,0x24,0x68,0x52,0x8d,0x44,0x24,0x28};
    constexpr unsigned char vector1[]={0x8b,0x54,0x24,0x04,0x52,0x8d,0x46,0x18,0x50,0x8d,0x4e,0x14,0x51,0x8d,0x56,0x10,0x52,0x8d,0x46,0x0c,0x50,0x8d,0x4e,0x08,0x51,0x8d,0x56,0x04,0x52,0x56,0x68,0x20,0x40,0x83,0x00,0x6a,0x00,0xe8,0x41,0x4c,0x08,0x00,0x8b,0x44,0x24,0x40};
    constexpr unsigned char vector2[]={0x52,0x8d,0x46,0x18,0x50,0x8d,0x4e,0x14,0x51,0x8d,0x56,0x10,0x52,0x8d,0x46,0x0c,0x50,0x8d,0x4e,0x08,0x51,0x8d,0x56,0x04,0x52,0x56,0x68,0x20,0x40,0x83,0x00,0x6a,0x00,0xe8,0xcb,0x4b,0x08,0x00,0x8b,0x44,0x24,0x34};
    constexpr unsigned char vector3[]={0x51,0x8d,0x44,0x90,0x04,0x8d,0x50,0x14,0x52,0x8d,0x48,0x10,0x51,0x8d,0x50,0x0c,0x52,0x8d,0x48,0x08,0x51,0x8d,0x50,0x04,0x52,0x50,0x68,0x58,0xa0,0x83,0x00,0x6a,0x00,0xe8,0xe0,0xc1,0x06,0x00,0x83,0xc4,0x24,0xb0,0x01,0xc3};
    constexpr unsigned char vector4[]={0x50,0x8d,0x46,0x14,0x50,0x8d,0x4e,0x10,0x51,0x8d,0x56,0x0c,0x52,0x8d,0x46,0x08,0x50,0x8d,0x4e,0x04,0x51,0x56,0x68,0xa8,0x6c,0x84,0x00,0x6a,0x00,0xe8,0x3a,0x76,0x03,0x00,0x83,0xc4,0x24,0x5e,0xc3};
    const auto sqlMatch=[&](unsigned rva,const char* value,size_t length) {
        return Match(image+rva,reinterpret_cast<const unsigned char*>(value),length);
    };
    if(!Match(image+0x231245,vector1,sizeof vector1)||!Match(image+0x2312bf,vector2,sizeof vector2)||
       !Match(image+0x249caa,vector3,sizeof vector3)||!Match(image+0x27e854,vector4,sizeof vector4)||
       !sqlMatch(0x434020,teamVectorSql,sizeof teamVectorSql)||!sqlMatch(0x43a058,unitRbWrSql,sizeof unitRbWrSql)||
       !sqlMatch(0x446ca8,unitWrRbSql,sizeof unitWrRbSql))
        return {context.startup?S::Pending:S::Failed,L"Team-rating multi-field UI signatures did not match"};
    if(!Match(image+0x2b5eb0,queryBytes,sizeof queryBytes)||!Match(image+0x2b3750,closeBytes,sizeof closeBytes)||
       !Match(image+0x1648f6-10,a,sizeof a)||!Match(image+0x187d6a-10,b,sizeof b)||
       !Match(image+0x22b779-10,c,sizeof c))
        return {context.startup?S::Pending:S::Failed,L"Team-rating UI or query signatures did not match"};
    query=reinterpret_cast<Query>(image+0x2b5eb0);
    closeCursor=reinterpret_cast<Close>(image+0x2b3750);
    Patch patches[]={
        {0x1648f6,{0xe8,0xb5,0x15,0x15,0x00},reinterpret_cast<const void*>(&MatchupQuery),0},
        {0x187d6a,{0xe8,0x41,0xe1,0x12,0x00},reinterpret_cast<const void*>(&RowQuery),0},
        {0x22b779,{0xe8,0x32,0xa7,0x08,0x00},reinterpret_cast<const void*>(&TextQuery),0},
        {0x23126a,{0xe8,0x41,0x4c,0x08,0x00},reinterpret_cast<const void*>(&TeamVectorQuery<3>),0},
        {0x2312e0,{0xe8,0xcb,0x4b,0x08,0x00},reinterpret_cast<const void*>(&TeamVectorQuery<4>),0},
        {0x249ccb,{0xe8,0xe0,0xc1,0x06,0x00},reinterpret_cast<const void*>(&UnitVectorQuery<5,0x43a058>),0},
        {0x27e871,{0xe8,0x3a,0x76,0x03,0x00},reinterpret_cast<const void*>(&UnitVectorQuery<6,0x446ca8>),0}
    };
    unsigned ready=0;
    for(auto& p:patches) {
        if(!Match(image+p.rva,p.before,5)||!VirtualProtect(image+p.rva,5,PAGE_EXECUTE_READWRITE,&p.protect))break;
        ++ready;
    }
    if(ready!=_countof(patches)) {
        for(unsigned i=0;i<ready;++i){DWORD old=0;VirtualProtect(image+patches[i].rva,5,patches[i].protect,&old);}
        return {S::Failed,L"Team-rating UI calls unchanged"};
    }
    bool verified=true;
    for(auto& p:patches) {
        unsigned char after[5]={0xe8,0,0,0,0};
        const auto delta=static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(p.target)-
            reinterpret_cast<std::uintptr_t>(image+p.rva+5));
        std::memcpy(after+1,&delta,4);
        std::memcpy(image+p.rva,after,5);
        verified=verified&&!std::memcmp(image+p.rva,after,5);
        verified=FlushInstructionCache(GetCurrentProcess(),image+p.rva,5)&&verified;
    }
    if(!verified)for(auto& p:patches) {
        std::memcpy(image+p.rva,p.before,5);
        FlushInstructionCache(GetCurrentProcess(),image+p.rva,5);
    }
    bool restored=true;
    for(auto& p:patches){DWORD old=0;restored=VirtualProtect(image+p.rva,5,p.protect,&old)&&restored;}
    active=verified;
    return {verified&&restored?S::Active:S::Failed,
        verified?L"Presentation-only team OVR; fresh weighted lineup, native fields unchanged":L"Team-rating UI calls rolled back"};
}
}
