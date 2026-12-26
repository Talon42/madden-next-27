// Native candidate fallback for the opt-in desktop trial. Candidate creation
// only: Madden's normal staffing pass makes and verifies its own offers.
namespace CoachVacancyFallback {
namespace {
using SQL=int(__cdecl*)(unsigned,const char*,...);
using Number=int(__cdecl*)(unsigned,unsigned,unsigned);
using Name=int(__cdecl*)(unsigned,unsigned,const char*);
using Create=int(__cdecl*)(unsigned*);
using Vacancy=unsigned char(__cdecl*)(unsigned,unsigned);
constexpr unsigned Tag(const char (&v)[5]) {
    return static_cast<unsigned>(v[0])|(static_cast<unsigned>(v[1])<<8)|
        (static_cast<unsigned>(v[2])<<16)|(static_cast<unsigned>(v[3])<<24);
}
static_assert(Tag("TGID")==0x44494754u);
struct Api {
    unsigned char* image=nullptr;
    template<class T> T Fn(unsigned rva) const{return reinterpret_cast<T>(image+rva);}
    const char* Query(unsigned rva) const{return reinterpret_cast<const char*>(image+rva);}
    template<std::size_t N> bool Same(unsigned rva,const unsigned char (&sig)[N]) const {
        MEMORY_BASIC_INFORMATION m{}; auto* p=image+rva;
        return VirtualQuery(p,&m,sizeof m)&&m.AllocationBase==image&&m.State==MEM_COMMIT&&
            !(m.Protect&(PAGE_GUARD|PAGE_NOACCESS))&&p+N<=static_cast<unsigned char*>(m.BaseAddress)+m.RegionSize&&
            std::memcmp(p,sig,N)==0;
    }
    bool Bind(unsigned char* base){
        image=base;
        constexpr unsigned char create[]{0x81,0xec,0xb4,0,0,0,0x53,0x8b,0x9c,0x24,0xbc,0};
        constexpr unsigned char scalar[]{0x8b,0x44,0x24,4,0x8b,0x4c,0x24,0x0c,0x8b,0x54,0x24,8};
        constexpr unsigned char vacancy[]{0x83,0xec,0x0c,0x53,0x56,0x8b,0x74,0x24,0x1c,0x57,0x8b,0x7c};
        return Same(0x3214c0,create)&&Same(0x31f060,scalar)&&Same(0x31f080,scalar)&&
            Same(0x3114e0,vacancy);
    }
    bool Owner(unsigned team,unsigned char& user,unsigned char& cpu) const {
        user=cpu=255;
        return team<32&&!Fn<SQL>(0x2b5eb0)(0,Query(0x41dc38),&user,&cpu,team)&&user<2&&cpu<2;
    }
    bool Open(unsigned team,unsigned role) const {
        return team<32&&role<4&&Fn<Vacancy>(0x3114e0)(team,role)!=0;
    }
    bool Ready() const {
        // Stock free-coach INSERT/UPDATE callbacks populate OWSC and OSCE during staffing.
        return *reinterpret_cast<const unsigned char*>(image+0xa435c4)==1;
    }
    bool Make(unsigned team,unsigned role,unsigned& id) const {
        if(!Ready()||team>=32||role>=4||!Open(team,role))return false;
        id=511;
        const auto create=Fn<Create>(0x3214c0);
        const auto set=Fn<Number>(0x31f060);
        if(create(&id)||id>=511)return false;
        unsigned actualTeam=0,actualRole=255;
        const auto sql=Fn<SQL>(0x2b5eb0);
        if(sql(0,Query(0x464830),&actualTeam,&actualRole,id)||actualTeam!=1023)return false;
        constexpr const char* last[]{"Mercer","Bennett","Foster","Hayes","Reed","Warren","Brooks","Ellis",
            "Caldwell","Mitchell","Perry","Sutton","Landry","Walton","Barrett","Grant","Miles","Rhodes","Curtis"};
        const auto h=CoachPersonality::Mix(id^(team*0x9e3779b9u)^(role*0x85ebca6bu));
        char name[18]{};
        sprintf_s(name,"%c.%s",'A'+static_cast<int>((h>>8)%26),last[h%_countof(last)]);
        if(Fn<Name>(0x31f080)(id,Tag("CLNA"),name))return false; // CLNA
        const unsigned fields[][2]{
            {Tag("COTY"),0},{Tag("COPS"),role},{Tag("CAGE"),38u+(h%15)},{Tag("CMOT"),58u+((h>>4)%15)},
            {Tag("CKNW"),53u+((h>>12)%16)},{Tag("CETH"),59u+((h>>18)%16)},{Tag("CCHM"),56u+((h>>20)%14)},
            {Tag("COFF"),role==1?66u:51u},{Tag("CDEF"),role==2?66u:51u},
            {Tag("CRDB"),role==2?62u:50u},{Tag("CRWR"),role==1?62u:50u},
            {Tag("CRKS"),role==3?65u:50u},{Tag("CRPS"),role==3?65u:50u},
            {Tag("TGID"),1009u}
        };
        for(const auto& f:fields) {
            const int rc=set(id,f[0],f[1]);
            if(rc){
                Gameplay::LogFormat(L"coach-fallback","Candidate %u team %u role %u field %08x failed rc=%d.",
                                     id,team,role,f[0],rc);
                return false;
            }
        }
        unsigned offer=0,demandSalary=0,demandTerm=0;
        const int identityRc=sql(0,Query(0x464830),&actualTeam,&actualRole,id);
        const int ownerRc=sql(0,Query(0x416950),&offer,id);
        const int marketRc=sql(0,Query(0x46e560),&demandSalary,&demandTerm,id,role);
        Gameplay::LogFormat(L"coach-fallback",
            "Candidate %u for team %u role %u: identity rc=%d actual=%u/%u; owner rc=%d claim=%u; market rc=%d demand=%u/%u.",
            id,team,role,identityRc,actualTeam,actualRole,ownerRc,offer,marketRc,demandSalary,demandTerm);
        // A candidate must be unclaimed and have a valid native market row.
        // CECL/CCLN are three bits; Madden will choose the actual offer.
        if(identityRc||actualTeam!=1009||actualRole!=role||ownerRc||offer!=1023||
           marketRc||!demandSalary||demandTerm<1||demandTerm>7)return false;
        return true;
    }
    bool CountUnclaimed(unsigned& count) const {
        constexpr char query[]="select count(*) into \x85 from 'HCOC' inner join 'CSWO' on 'HCOC'.'DICC' = 'CSWO'.'DICC' where 'HCOC'.'DIGT' = \x85 and 'CSWO'.'TOCS' = \x85\n";
        count=0; return !Fn<SQL>(0x2b5eb0)(0,query,&count,1009u,1023u);
    }
    bool Claim(unsigned id,unsigned& club) const {
        club=1023;
        return id<511&&!Fn<SQL>(0x2b5eb0)(0,Query(0x416950),&club,id);
    }
};
Api api{};
}
}
