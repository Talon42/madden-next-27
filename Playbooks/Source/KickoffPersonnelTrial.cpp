#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <cstdint>
#include <cstring>
#include "KickoffPersonnel.h"
#include "../../Gameplay/Runtime/ModuleRegistry.h"
#include "../../Gameplay/Runtime/Diagnostics.h"

namespace KickoffPersonnelTrial {
namespace {
using namespace KickoffPersonnel;
struct Cursor { unsigned handle,tag,record,flags; };
struct Node { unsigned char rank,pos,slot,originalRank,natural,backup; unsigned short reserved,id,pad; Node* prior; Node* next; };
static_assert(sizeof(Node)==20 && offsetof(Node,id)==8 && offsetof(Node,next)==16,"Madden x86 working lineup layout");
using Native=int(__cdecl*)(unsigned,unsigned,unsigned,const unsigned char*,unsigned);
using Query=int(__cdecl*)(void*,const char*,...);
using Close=int(__cdecl*)(Cursor*);
using Reject=unsigned char(__cdecl*)(unsigned);
unsigned char* image=nullptr;
Native native=nullptr;
Query query=nullptr;
Close closeCursor=nullptr;
LONG noteCount=0;
constexpr auto Key=L"kickoff-personnel-test";

bool End(int rc) { return rc==14 || rc==15 || rc==17 || rc==20 || rc==21 || rc==23; }
bool CloseRead(Cursor& cursor,int rc) {
    if(!cursor.handle) return false;
    return closeCursor(&cursor)==0 && End(rc);
}

bool ReadRoster(unsigned team,std::vector<Player>& roster) {
    // Require membership in the active game's player table, not just PLAY.
    constexpr char active[]="declare \x8a cursor for select * from 'AGLP' where ('DIGT' = \x85)\n";
    constexpr char each[]="fetch from \x8a 'DIGP' into \x85\n";
    constexpr char stats[]="select 'SOPP' into \x85 and 'TRKP' into \x85 and 'KBRP' into \x85 from 'YALP' where ('DIGT' = \x85) and ('DIGP' = \x85)\n";
    // The same native injury/unavailability callbacks used by the stock
    // unit builder. Unknown callback ownership means no trial mutation.
    Reject excluded[2]{};
    for(unsigned i=0;i<2;++i) {
        const auto ptr=*reinterpret_cast<std::uintptr_t*>(image+0xa41f2cu+4*i);
        const auto expected=reinterpret_cast<std::uintptr_t>(image)+ (i==0 ? 0x12dfb0u:0x12dfc0u);
        if(ptr && ptr!=expected) return false;
        excluded[i]=reinterpret_cast<Reject>(ptr);
    }
    Cursor cursor{0,0,0xffffffffu,0};
    const int start=query(nullptr,active,&cursor,team);
    if(start) {
        if(cursor.handle) closeCursor(&cursor);
        return false;
    }
    std::vector<unsigned> activeIds;
    int rc=0;
    while(true) {
        unsigned id=0xffffffffu;
        rc=query(nullptr,each,&cursor,&id);
        if(rc) break;
        if(id>=0x7fffu || activeIds.size()==92 ||
           std::find(activeIds.begin(),activeIds.end(),id)!=activeIds.end()) {rc=-1;break;}
        activeIds.push_back(id);
    }
    if(!CloseRead(cursor,rc) || activeIds.size()<11) return false;
    // Restrict to franchise pre-existing PLAY identities, including a
    // natural RB/TE/LB/OL reserve who has no listed depth entry.
    for(unsigned id:activeIds) {
        unsigned p=99,kr=999,rb=999;
        if(query(nullptr,stats,&p,&kr,&rb,team,id) || p>20 || kr>99 || rb>99) return false;
        const bool injured=(excluded[0] && excluded[0](id)) || (excluded[1] && excluded[1](id));
        roster.push_back({static_cast<int>(id),static_cast<int>(p),static_cast<int>(kr),static_cast<int>(rb),!injured});
    }
    return true;
}

bool ReadDepth(unsigned team,std::vector<Depth>& depth) {
    constexpr char open[]="declare \x8a cursor for select * from 'THCD' where ('DIGT' = \x85)\n";
    constexpr char fetch[]="fetch from \x8a 'SOPP' into \x85 and 'pedd' into \x85 and 'DIGP' into \x85\n";
    Cursor cursor{0,0,0xffffffffu,0};
    const int start=query(nullptr,open,&cursor,team);
    if(start) {
        if(cursor.handle) closeCursor(&cursor);
        return false;
    }
    int rc=0;
    while(true) {
        unsigned p=0xffffffffu,r=0xffffffffu,id=0xffffffffu;
        rc=query(nullptr,fetch,&cursor,&p,&r,&id);
        if(rc) break;
        if(p>=26 || r>=32 || id>=0x7fffu || depth.size()==92) {rc=-1;break;}
        depth.push_back({static_cast<int>(p),static_cast<int>(r),static_cast<int>(id)});
    }
    return CloseRead(cursor,rc) && depth.size()>=11;
}

int Apply(unsigned team,const Formation& roles) {
    // Refuse ambiguous setup or reused working links. No database write,
    // and the node pool is verified before touching any of its 11 IDs.
    auto* pool=*reinterpret_cast<Node**>(image+0xa41f34u);
    auto* assigned=*reinterpret_cast<Node**>(image+0xa41f3cu);
    if(pool!=reinterpret_cast<Node*>(image+0xa41f50u) || !assigned) return 1;
    std::array<Node*,11> nodes{};
    for(auto* p=assigned;p;) {
        const auto start=reinterpret_cast<std::uintptr_t>(pool);
        const auto at=reinterpret_cast<std::uintptr_t>(p);
        if(at<start || at-start>=sizeof(Node)*11 || (at-start)%sizeof(Node) ||
           p->slot>=11 || nodes[p->slot] || p->pos!=roles[p->slot].position ||
           p->originalRank!=roles[p->slot].rank) return 2;
        nodes[p->slot]=p;
        p=p->next;
    }
    if(std::find(nodes.begin(),nodes.end(),nullptr)!=nodes.end()) return 3;
    std::vector<Player> roster;
    if(!ReadRoster(team,roster)) return 4;
    std::vector<Depth> depth;
    if(!ReadDepth(team,depth)) return 5;
    for(auto* node:nodes)
        if(std::none_of(roster.begin(),roster.end(),[&](Player p){return p.id==node->id;})) return 6;
    Unit proposed{};
    if(!Assign(roster,depth,roles,proposed)) return 7;
    if(*reinterpret_cast<Node**>(image+0xa41f3cu)!=assigned) return 8;
    unsigned changed=0;
    int returner=-1;
    for(std::size_t i=0;i<nodes.size();++i) {
        if(roles[i].position==Return && roles[i].rank==0) returner=proposed[i];
        if(nodes[i]->id!=proposed[i]) ++changed;
    }
    // Native linked list is a game-owned, fixed-size scratch pool. The
    // known consumer reads these IDs immediately after returning.
    for(std::size_t i=0;i<nodes.size();++i) nodes[i]->id=static_cast<unsigned short>(proposed[i]);
    if(InterlockedIncrement(&noteCount)<=24)
        Gameplay::LogFormat(Key,"team=%u selected 11 unique players, KR1=%d, changed=%u",team,returner,changed);
    return 0;
}

int Guard(unsigned team,const Formation& roles) {
    __try { return Apply(team,roles); }
    __except(EXCEPTION_EXECUTE_HANDLER) { return 9; }
}

int __cdecl BuildUnit(unsigned team,unsigned formation,unsigned package,
                      const unsigned char* pairs,unsigned mode) {
    const int result=native(team,formation,package,pairs,mode);
    if(team>=32 || mode!=1 || !pairs) return result;
    Formation roles{};
    for(std::size_t i=0;i<roles.size();++i)
        roles[i]={pairs[2*i],pairs[2*i+1]};
    if(!Supported(roles)) return result;
    const int code=Guard(team,roles);
    if(code && InterlockedIncrement(&noteCount)<=24)
        Gameplay::LogFormat(Key,"team=%u kept stock unit; safety check=%d",team,code);
    return result;
}

bool Match(const void* at,const void* pattern,std::size_t length) {
    MEMORY_BASIC_INFORMATION info{};
    return VirtualQuery(at,&info,sizeof(info)) && info.AllocationBase==image &&
        info.State==MEM_COMMIT && !(info.Protect&(PAGE_GUARD|PAGE_NOACCESS)) &&
        static_cast<const unsigned char*>(at)+length<=static_cast<unsigned char*>(info.BaseAddress)+info.RegionSize &&
        std::memcmp(at,pattern,length)==0;
}
}

Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& ctx) {
    using S=Gameplay::ModuleStatus;
    static bool active=false;
    if(ctx.version!=Gameplay::GameVersion::UsPatch6) return {S::Unsupported};
    if(active) return {S::Active};
    if(!ctx.startup) return {S::Failed,L"Kickoff personnel requires startup"};
    image=ctx.image;
    constexpr unsigned char entry[]{0x53,0x56,0x8b,0x74,0x24,0x18};
    constexpr unsigned char caller[]{0x6a,0x01,0x8d,0x44,0x24,0x20,0x50,0x51,0x52,0x55,0xe8,0xc6,0x77,0x1c,0x00};
    auto* site=image+0x12e0f5u;
    if(!Match(site-10,caller,sizeof(caller)) || !Match(image+0x2f58c0u,entry,sizeof(entry)))
        return {S::Pending,L"Waiting for exact native played lineup builder"};
    native=reinterpret_cast<Native>(image+0x2f58c0u);
    query=reinterpret_cast<Query>(image+0x2b5eb0u);
    closeCursor=reinterpret_cast<Close>(image+0x2b3750u);
    unsigned char redirect[5]{0xe8};
    auto rel=static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&BuildUnit)-
        reinterpret_cast<std::uintptr_t>(site+5));
    std::memcpy(redirect+1,&rel,4);
    DWORD protection=0,tmp=0;
    if(!VirtualProtect(site,sizeof(redirect),PAGE_EXECUTE_READWRITE,&protection))
        return {S::Failed,L"Played lineup site was not writable"};
    std::memcpy(site,redirect,sizeof(redirect));
    const bool ok=FlushInstructionCache(GetCurrentProcess(),site,sizeof(redirect)) &&
        std::memcmp(redirect,site,sizeof(redirect))==0;
    if(!ok || !VirtualProtect(site,sizeof(redirect),protection,&tmp)) {
        std::memcpy(site,caller+10,sizeof(redirect));
        FlushInstructionCache(GetCurrentProcess(),site,sizeof(redirect));
        VirtualProtect(site,sizeof(redirect),protection,&tmp);
        return {S::Failed,L"Played lineup patch was rolled back"};
    }
    active=true;
    return {S::Active,L"Three played kickoff return units; full-unit assignment, stock fallback"};
}
}

