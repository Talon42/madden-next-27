// Opt-in desktop staffing fallback with offseason diagnostics.
#include "CoachVacancyFallback.inl"
namespace CoachHiringTrace {
namespace {
constexpr unsigned Kinds=7;
struct Entry {unsigned count[Kinds]{}, rejected[8]{}, merit{}, requested{}, offer{}, ceiling{}, sample[8]{};};
struct Context {
    bool active{},failed{};
    unsigned team{32},role{4},pass{};
    unsigned prior[4]{},created[4]{},candidate[32][4]{};
    Entry entries[32][4]{};
};
thread_local Context trace{};
std::uintptr_t originalRun,originalCheck,originalDraft,originalManual,repeatPass,finishPass;
int __cdecl Run(unsigned flag){
    Gameplay::LogComponent(L"offseason-stage",L"CPU coach hiring entered");
    trace={}; trace.active=true;
    const auto rc=reinterpret_cast<int(__cdecl*)(unsigned)>(originalRun)(flag);
    trace.active=false;
    auto& a=CoachVacancyFallback::api;
    for(unsigned role=0;role<4;++role)for(unsigned team=0;team<32;++team){
        if(!(trace.created[role]&(1u<<team)))continue;
        const auto id=trace.candidate[team][role];
        unsigned club=1023;
        const bool claimRead=a.Claim(id,club);
        Gameplay::LogFormat(L"coach-fallback","After native retry: candidate %u for team %u role %u, claim read=%u club=%u vacancy=%u.",
                             id,team,role,unsigned(claimRead),club,unsigned(a.Open(team,role)));
    }
    const auto result=rc ? rc : trace.failed ? 1 : 0;
    Gameplay::LogFormat(L"offseason-stage","CPU coach hiring returned rc=%d (native rc=%d)",result,rc);
    return result;
}
int __cdecl Draft(){
    Gameplay::LogComponent(L"offseason-stage",L"Draft generation entered");
    const auto rc=reinterpret_cast<int(__cdecl*)()>(originalDraft)();
    Gameplay::LogFormat(L"offseason-stage","Draft generation returned rc=%d",rc);
    return rc;
}
unsigned char __cdecl Check(unsigned team,unsigned role){
    const auto rc=reinterpret_cast<unsigned char(__cdecl*)(unsigned,unsigned)>(originalCheck)(team,role);
    if(trace.active){trace.team=team; trace.role=role;}
    return rc;
}
void __cdecl Record(unsigned kind,const unsigned* stack){
    if(!trace.active||trace.team>=32||trace.role>=4||kind>=Kinds)return;
    if(trace.pass>=8&&kind!=6)return;
    if(kind==0 && (stack[3] >> 24)!=0)return;
    auto& e=trace.entries[trace.team][trace.role];
    if(kind==0){
        // pushad record below the original stack: EDI, ESI, EBP, ESP, EBX, EDX, ECX, EAX.
        const auto dbResult=stack[-9], lookupTeam=stack[-8], hiringTeam=stack[-7], allowedOwner=stack[-3]&255u;
        const auto id=stack[0x24/4], listedTeam=stack[0x28/4], actualTeam=stack[0x14/4], actualRole=stack[0x18/4];
        const auto role=stack[0x2c/4];
        const unsigned reason=dbResult?0u:
            (lookupTeam!=1023u&&!allowedOwner)?1u:
            (!(stack[0x38/4]&255u)&&allowedOwner)?2u:
            (listedTeam==hiringTeam)?3u:
            (actualTeam!=1009u&&actualRole!=0u&&role!=0u)?4u:
            (((stack[0x10/4]>>16)&255u)&&((stack[0x10/4]>>24)&255u)&&actualTeam!=1009u)?5u:
            (stack[0x30/4]==0u&&role==3u&&!(stack[0x34/4]&255u))?6u:7u;
        if(++e.rejected[reason]==1)e.sample[reason]=id;
    }
    if(++e.count[kind]==1) {
        if(kind==1) e.merit=stack[0x1c/4];
        if(kind==2||kind==3) {
            e.requested=stack[0x28/4]; e.offer=stack[0x20/4]; e.ceiling=stack[0x2c/4];
        } else if(kind==4 && !e.requested){
            e.requested=stack[0x14/4]; e.offer=stack[0x20/4];
        }
    }
}
bool __cdecl Pass(){
    if(!trace.active)return true;
    ++trace.pass;
    unsigned unresolved[4]{};
    bool changed=trace.pass==1;
    for(unsigned team=0;team<32;++team)for(unsigned role=0;role<4;++role) {
        if(trace.entries[team][role].count[6])unresolved[role]|=1u<<team;
    }
    for(unsigned role=0;role<4;++role)changed=changed||unresolved[role]!=trace.prior[role];
    for(unsigned role=0;role<4;++role)trace.prior[role]=unresolved[role];
    if(trace.pass<=8)
    for(unsigned team=0;team<32;++team) for(unsigned role=0;role<4;++role){
        auto& e=trace.entries[team][role];
        if(!e.count[6])continue; // Only print team/roles native actually left unresolved.
        Gameplay::LogFormat(L"coach-hiring",
            "pass=%u team=%u role=%u eligibility=%u term=%u existing_ratio=%u salary_ceiling=%u free_ratio=%u owner=%u unresolved=%u raw_term=%u raw_demand=%u raw_compare=%u raw_ceiling=%u",
            trace.pass,team,role,e.count[0],e.count[1],e.count[2],e.count[3],e.count[4],e.count[5],e.count[6],
            e.merit,e.requested,e.offer,e.ceiling);
        Gameplay::LogFormat(L"coach-eligibility",
            "pass=%u team=%u role=%u db_lookup=%u owner_lookup_filter=%u owner_permission=%u already_here=%u employed_lateral=%u controlled_club=%u special_teams_only=%u other=%u sample_ids=%u,%u,%u,%u,%u,%u,%u,%u",
            trace.pass,team,role,e.rejected[0],e.rejected[1],e.rejected[2],e.rejected[3],
            e.rejected[4],e.rejected[5],e.rejected[6],e.rejected[7],
            e.sample[0],e.sample[1],e.sample[2],e.sample[3],e.sample[4],e.sample[5],e.sample[6],e.sample[7]);
    }
    for(auto& club:trace.entries) for(auto& e:club) e={};
    if(changed&&trace.pass<16)return true;
    auto& a=CoachVacancyFallback::api;
    for(unsigned role=0;role<4;++role)for(unsigned team=0;team<32;++team) {
        const auto bit=1u<<team;
        if(!(unresolved[role]&bit)||!a.Open(team,role))continue;
        unsigned char user=255,delegated=255;
        unsigned id=511;
        if((trace.created[role]&bit)||!a.Owner(team,user,delegated)||(user&&!delegated)||
           !a.Make(team,role,id)){
            Gameplay::LogFormat(L"coach-fallback","CPU vacancy still unresolved for team %u role %u; candidate supplied=%u.",
                                team,role,unsigned(bool(trace.created[role]&bit)));
            trace.failed=true;
            return false;
        }
        trace.candidate[team][role]=id;
        trace.created[role]|=bit;
        Gameplay::LogFormat(L"coach-fallback","Added candidate %u for CPU team %u role %u; retrying native hiring.",
                             id,team,role);
    }
    return true;
}
void __cdecl EnsureManual() {
    auto& a=CoachVacancyFallback::api;
    const auto team=*reinterpret_cast<const unsigned*>(a.image+0x4ad95c);
    unsigned char user=0,delegated=1;
    if(!a.Ready()||!a.Owner(team,user,delegated)||!user||delegated)return;
    unsigned free=0;
    if(!a.CountUnclaimed(free)||free)return;
    for(unsigned role=0;role<4;++role){
        if(!a.Open(team,role))continue;
        unsigned id=511;
        if(!a.Make(team,role,id)){
            Gameplay::LogFormat(L"coach-fallback","Could not list a generated manual candidate for team %u role %u id %u.",team,role,id);
            return;
        }
        Gameplay::LogFormat(L"coach-fallback","Listed generated candidate %u for manual team %u role %u; no offer or hire made.",id,team,role);
    }
}
__declspec(naked) void ManualList(){
    __asm {
        pushfd
        pushad
        call EnsureManual
        popad
        popfd
        jmp dword ptr [originalManual]
    }
}
__declspec(naked) void EndPass(){
    __asm {
        test al,al
        jz finished
        pushfd
        pushad
        call Pass
        test al,al
        jz stop_pass
        popad
        popfd
        jmp dword ptr [repeatPass]
    stop_pass:
        popad
        popfd
    finished:
        jmp dword ptr [finishPass]
    }
}
struct Site {unsigned rva,size,verify,copy,continuation; unsigned char bytes[12];};
constexpr Site probes[]{
    {0x33d6bf,6,6,6,0x33d6c5,{0x8b,0x44,0x24,0x3c,0x3b,0xc3}},
    {0x33e861,9,9,4,0x33e9bb,{0x88,0x5c,0x24,0x12,0xe9,0x51,1,0,0}},
    {0x33e8a3,9,9,4,0x33e9bb,{0x88,0x5c,0x24,0x12,0xe9,0x0f,1,0,0}},
    {0x33e8b4,9,9,4,0x33e9bb,{0x88,0x5c,0x24,0x12,0xe9,0xfe,0,0,0}},
    {0x33e967,6,6,4,0x33e9bb,{0x88,0x5c,0x24,0x12,0xeb,0x4e}},
    {0x33e995,6,6,4,0x33e9bb,{0x88,0x5c,0x24,0x12,0xeb,0x20}},
    {0x31273b,6,6,6,0x312741,{0x8a,0x44,0x24,0x18,0x84,0xc0}}
};
constexpr Site mainSites[]{
    {0x378b53,5,8,0,0,{0xe8,0x98,0x99,0xf9,0xff,0x8b,0xf0,0x83}},
    {0x31268d,5,10,0,0,{0xe8,0x4e,0xee,0xff,0xff,0x83,0xc4,8,0x84,0xc0}},
    {0x31279a,8,8,0,0,{0x84,0xc0,0x0f,0x85,0xbe,0xfe,0xff,0xff}},
    {0x3793d3,5,9,0,0,{0xe8,0x38,0x6b,0xfb,0xff,0x8b,0xf0,0xe8,0x01}},
    {0x14bba5,5,10,0,0,{0xe8,0x46,0xfa,0xff,0xff,0xa1,0xb8,0x1e,0x91,0}}
};
void Target(unsigned char* disp,std::uintptr_t addr){
    const auto delta=static_cast<std::uint32_t>(addr-reinterpret_cast<std::uintptr_t>(disp+4));
    std::memcpy(disp,&delta,4);
}
bool MatchSite(unsigned char* image,const Site& s){
    MEMORY_BASIC_INFORMATION m{}; auto* at=image+s.rva;
    return VirtualQuery(at,&m,sizeof m)&&m.AllocationBase==image&&m.State==MEM_COMMIT&&
           !(m.Protect&(PAGE_GUARD|PAGE_NOACCESS))&&at+s.verify<=static_cast<unsigned char*>(m.BaseAddress)+m.RegionSize&&
           !std::memcmp(at,s.bytes,s.verify);
}
}
bool Install(unsigned char* image){
    const auto base=reinterpret_cast<std::uintptr_t>(image);
    for(const auto& p:probes) if(!MatchSite(image,p))return false;
    for(const auto& p:mainSites) if(!MatchSite(image,p))return false;
    if(!CoachVacancyFallback::api.Bind(image))return false;
    constexpr unsigned stride=48,total=Kinds+5;
    auto* area=static_cast<unsigned char*>(VirtualAlloc(nullptr,stride*Kinds,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE));
    if(!area)return false;
    for(unsigned i=0;i<Kinds;++i){
        auto* stub=area+i*stride;const auto& p=probes[i];
        // Saved native ESP = current ESP + 36; preserve all integer registers and flags.
        const unsigned char code[]{0x9c,0x60,0x8d,0x44,0x24,0x24,0x50,0x6a,static_cast<unsigned char>(i),
            0xe8,0,0,0,0,0x83,0xc4,8,0x61,0x9d};
        std::memcpy(stub,code,sizeof code);Target(stub+10,reinterpret_cast<std::uintptr_t>(&Record));
        std::memcpy(stub+sizeof code,p.bytes,p.copy);
        auto* jump=stub+sizeof code+p.copy;*jump=0xe9;Target(jump+1,base+p.continuation);
    }
    DWORD tmp=0;
    if(!VirtualProtect(area,stride*Kinds,PAGE_EXECUTE_READ,&tmp)||!FlushInstructionCache(GetCurrentProcess(),area,stride*Kinds)){
        VirtualFree(area,0,MEM_RELEASE);return false;
    }
    originalRun=base+0x3124f0; originalCheck=base+0x3114e0; repeatPass=base+0x312660; finishPass=base+0x3127a2; originalDraft=base+0x32ff10; originalManual=base+0x14b5f0;
    const std::uintptr_t callbacks[]{reinterpret_cast<std::uintptr_t>(&Run),reinterpret_cast<std::uintptr_t>(&Check),reinterpret_cast<std::uintptr_t>(&EndPass),reinterpret_cast<std::uintptr_t>(&Draft),reinterpret_cast<std::uintptr_t>(&ManualList)};
    const auto site=[](unsigned i)->const Site&{return i<Kinds?probes[i]:mainSites[i-Kinds];};
    DWORD old[total]{}; unsigned applied=0; bool ok=true;
    for(unsigned i=0;i<total;++i){
        const auto& s=site(i);auto* at=image+s.rva;
        if(!VirtualProtect(at,s.size,PAGE_EXECUTE_READWRITE,&old[i])){ok=false;break;}
        unsigned char patch[12];std::memset(patch,0x90,sizeof patch);
        patch[0]=i==Kinds+2||i<Kinds?0xe9:0xe8;
        const auto target=i<Kinds?reinterpret_cast<std::uintptr_t>(area+i*stride):callbacks[i-Kinds];
        const auto delta=static_cast<std::uint32_t>(target-reinterpret_cast<std::uintptr_t>(at+5));
        std::memcpy(patch+1,&delta,4); std::memcpy(at,patch,s.size); ++applied;
        if(!FlushInstructionCache(GetCurrentProcess(),at,s.size)||!VirtualProtect(at,s.size,old[i],&tmp)||std::memcmp(at,patch,s.size)){
            ok=false;break;
        }
    }
    if(ok)return true;
    bool restored=true;
    for(unsigned i=0;i<applied;++i){
        const auto& s=site(i);auto* at=image+s.rva;
        if(!VirtualProtect(at,s.size,PAGE_EXECUTE_READWRITE,&tmp)){restored=false;continue;}
        std::memcpy(at,s.bytes,s.size); FlushInstructionCache(GetCurrentProcess(),at,s.size);
        if(!VirtualProtect(at,s.size,old[i],&tmp))restored=false;
    }
    if(restored)VirtualFree(area,0,MEM_RELEASE);
    return false;
}
}
