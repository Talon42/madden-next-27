// Disposable Patch 6 generator prototype; never ship or enable in the regular install.
// Later schedules use validated native division standings from the prior season.
using ScheduleWord = unsigned;
static unsigned ProtoCount(const char* sql, unsigned a, unsigned b, unsigned c,
                           bool& ok) {
    unsigned val=0;
    const auto rc=runQuery(nullptr,sql,&val,a,b,c);
    if(rc) ok=false;
    return val;
}

struct PreseasonGame {
    unsigned short home, homePad, away, awayPad;
    unsigned day, week;
};
struct PreseasonDescriptor {
    const void* input;
    PreseasonGame* solved;
    const unsigned char* weekly;
    const unsigned char* teamFlags;
    const void* group;
    unsigned short flags, games, weeks, teams, perWeek, reserved;
};
static_assert(sizeof(PreseasonGame)==16 && sizeof(PreseasonDescriptor)==32);

static void PrototypeLog(const char* step,unsigned value) {
    std::fprintf(queryLog,"calendar canary %s %u\n",step,value);
    std::fflush(queryLog);
}

#include "RolloverRanks.inl"
#include "BroadcastPrototype.inl"
#include "CalendarYearPrototype.inl"

using ProtoNoArgs = unsigned (__cdecl*)();
using ProtoOneArg = unsigned (__cdecl*)(unsigned);
using ProtoWriter = unsigned (__cdecl*)(PreseasonDescriptor*);
using ProtoImport = unsigned (__cdecl*)(unsigned,unsigned);

// Year-zero callers only. The native rollover catalog at index 7 is untouched.
// The index is restored before the native caller updates its schedule summaries.
template<unsigned Phase>
unsigned __cdecl ImportOpeningSchedule(unsigned a,unsigned b) {
    const auto native=reinterpret_cast<ProtoImport>(engine+0x344960);
    const auto* slot=engine+0x4d7ca8;
    MEMORY_BASIC_INFORMATION page{};
    if (!Readable(slot,sizeof(unsigned),engine) ||
        !VirtualQuery(slot,&page,sizeof page) ||
        (page.Protect&0xffu)!=PAGE_READWRITE) {
        PrototypeLog("opening source selector is not writable",1);
        return native(a,b);
    }
    auto& member=*reinterpret_cast<unsigned*>(const_cast<unsigned char*>(slot));
    if(member!=7) {
        PrototypeLog("opening unexpected source member",member);
        return native(a,b);
    }
    const unsigned stock=member;
    member=12;
    const unsigned rc=native(a,b);
    member=stock;
    PrototypeLog(Phase==0 ? "opening preseason import rc" : "opening regular import rc",rc);
    if constexpr (Phase==25) if(!rc) return ApplyBroadcast(0);
    return rc;
}

unsigned __cdecl ReplacePreseasonBuilder() {
    const auto native=reinterpret_cast<ProtoNoArgs>(engine+0x35fc80);
    const auto count=reinterpret_cast<ProtoNoArgs>(engine+0x3001c0);
    const auto teamAt=reinterpret_cast<ProtoOneArg>(engine+0x3001d0);
    unsigned year=0;
    RolloverRanks ranks{};
    if ((count()&0xffffu)!=32 || runQuery(nullptr,reinterpret_cast<const char*>(engine+0x41692c),&year) ||
        year==0 || !LoadRanks(year,ranks)) return native();
    // The writer indexes +0x0c by the home team's solver index, not by week.
    // Feed the same timezone categories as the stock descriptor constructor;
    // use the active stadium so relocation does not inherit the original zone.
    constexpr char stadiumSql[]="select 'DIGS' into \x85 from 'MAET' where ('DIGT' = \x85)\n";
    const auto* citySql=reinterpret_cast<const char*>(engine+0x470020);
    const auto* timezoneSql=reinterpret_cast<const char*>(engine+0x478d98);
    unsigned char venueTimezones[32]{};
    unsigned seen=0;
    for(unsigned i=0;i<32;++i) {
        const unsigned id=teamAt(i);
        if(id>=32 || (seen & (1u<<id))) return native();
        unsigned stadium=0,city=0;
        unsigned char zone=0xff;
        if(runQuery(nullptr,stadiumSql,&stadium,id) ||
           runQuery(nullptr,citySql,&city,stadium) ||
           runQuery(nullptr,timezoneSql,&zone,city) || zone>3u) {
            PrototypeLog("preseason stadium timezone rejected team",id);
            return native();
        }
        venueTimezones[i]=zone;
        seen|=1u<<id;
    }
    PrototypeLog("preseason stadium timezones resolved",32);
    PreseasonGame games[48]{};
    const unsigned char weekly[3] = {16,16,16};
    // Bipartite rotation: all teams play exactly once a week, no pair
    // repeats, and the two cohorts alternate 2H/1A vs 1H/2A.
    for(unsigned w=0;w<3;++w) {
        for(unsigned i=0;i<16;++i) {
            const auto a=static_cast<unsigned short>((i+3*year)%32);
            const auto b=static_cast<unsigned short>((16+(i+5*w)%16+3*year)%32);
            auto& g=games[w*16+i];
            g.home=(w%2)?b:a; g.away=(w%2)?a:b; g.week=w;
        }
    }
    PreseasonDescriptor desc{nullptr,games,weekly,venueTimezones,nullptr,0,48,3,32,16,0};
    const auto writer=reinterpret_cast<ProtoWriter>(engine+0x35fa10);
    const unsigned rc=writer(&desc);
    PrototypeLog("preseason writer rc",rc);
    return rc;
}

unsigned __cdecl ExpandNativeRegular(unsigned year) {
    RolloverRanks ranks{};
    const bool owned=year!=0 && LoadRanks(year,ranks);
    const auto native=reinterpret_cast<ProtoOneArg>(engine+0x374d50);
    const auto result=native(year);
    if(result || !owned) return result;
    constexpr char phaseCount[]="select count(*) into \x82 from 'DHCS' where ('TWES' = \x85)\n";
    constexpr char matchCount[]="select count(*) into \x82 from 'DHCS' where ('TWES' = \x85) and "
        "((('GTHG' = \x85) and ('GTAG' = \x85)) or (('GTHG' = \x85) and ('GTAG' = \x85)))\n";
    constexpr char movePhase[]="update 'DHCS' set 'NWES' = \x85 where ('TWES' = \x85) and ('NWES' = \x85)\n";
    constexpr char removeExtra[]="delete from 'DHCS' where ('TWES' = \x85) and ('NWES' = \x85)\n";
    bool ok=true;
    if(ProtoCount(phaseCount,25,0,0,ok)!=256 || !ok) return 0;
    constexpr unsigned phases[]={50,75,100,125,150};
    constexpr unsigned expected[]={4,4,2,1,1};
    for(unsigned p=0;p<5;++p) {
        if(ProtoCount(phaseCount,phases[p],0,0,ok)!=expected[p] || !ok) return 0;
    }
    bool compatible[4][4]{};
    for(unsigned a=0;a<4;++a) for(unsigned b=0;b<4;++b) {
        compatible[a][b]=true;
        for(unsigned idx=0;idx<4;++idx) {
            const unsigned h=ranks.clubs[a][idx], v=ranks.clubs[4+b][idx];
            unsigned n=0;
            if(runQuery(nullptr,matchCount,&n,25u,h,v,v,h)) {PrototypeLog("read prior-mismatch rc",1);return 0;}
            if(n) compatible[a][b]=false;
        }
    }
    // Four distinct division partners; all sixteen extra matches are disjoint
    // from the generated schedule and from each other.
    unsigned choice[4]={0,1,2,3};
    bool found=false;
    do {
        if(compatible[0][choice[0]] && compatible[1][choice[1]] &&
           compatible[2][choice[2]] && compatible[3][choice[3]]){found=true;break;}
    } while(std::next_permutation(choice,choice+4));
    if(!found){PrototypeLog("no extra opponent assignment",1);return 0;}
    unsigned moved=0, inserted=0, rc=0;
    for(unsigned i=5;i>0;--i) {
        const unsigned p=i-1;
        rc=runQuery(nullptr,movePhase,18u+p,phases[p],17u+p);
        if(rc) break;
        ++moved;
    }
    const char* insert=reinterpret_cast<const char*>(engine+0x47df98);
    if(!rc) for(unsigned i=0;i<16;++i) {
        const unsigned a=i/4,k=i%4,afc=ranks.clubs[a][k],nfc=ranks.clubs[4+choice[a]][k];
        const unsigned home=(year&1u)?afc:nfc,away=(year&1u)?nfc:afc;
        rc=runQuery(nullptr,insert,17u,25u,i,1u,home,away,0u,0u,
                    (i&1)?960u:780u,3u,0u);
        if(rc) break;
        ++inserted;
    }
    if(!rc) {
        PrototypeLog("regular games added",inserted);
        return ApplyBroadcast(year);
    }
    unsigned rollback=0;
    if(inserted) rollback=runQuery(nullptr,removeExtra,25u,17u);
    for(unsigned p=5-moved;p<5;++p)
        rollback|=runQuery(nullptr,movePhase,17u+p,phases[p],18u+p);
    PrototypeLog("regular generator rejected extra rows; rc",rc);
    PrototypeLog("regular rollback rc",rollback);
    return rollback ? rollback : 0;
}

bool InstallSchedulePrototype(const unsigned char* base) {
#if defined(MADDEN_FRANCHISE_CANDIDATE)
#else
    const auto marker=GetFileAttributesW((root+L"FranchiseCalendarCanary.flag").c_str());
    if(marker==INVALID_FILE_ATTRIBUTES || (marker&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT)))
        return false;
#endif
    const auto valid=[&](unsigned p,const unsigned char* bytes,size_t len) {
        return Readable(base+p,len,base) && std::memcmp(base+p,bytes,len)==0;
    };
    constexpr unsigned char pre[]={0xe8,0x2f,0xfe,0xff,0xff,0x85,0xc0,0x75,0x13};
    constexpr unsigned char reg[]={0xe8,0x8e,0x26,0,0,0x83,0xc4,4,0x85,0xc0};
    constexpr unsigned char openingPre[]={0xe8,0x19,0x4b,0xfe,0xff,0x83,0xc4,8,0xeb,5};
    constexpr unsigned char openingReg[]={0xe8,0xa9,0x22,0xfd,0xff,0x83,0xc4,8,0xeb,9};
    constexpr unsigned char rankCapture[]={0xe8,0x9a,0xda,0xf3,0xff,0x83,0xc4,0x10};
    constexpr unsigned char writer[]={0x83,0xec,0x1c,0x53,0x55,0x56,0x57,0x68,0x04,0xcb,0x84,0};
    if(!valid(0x35fe4c,pre,sizeof pre)||!valid(0x3726bd,reg,sizeof reg)||
       !valid(0x378411,rankCapture,sizeof rankCapture)||
       !valid(0x35fe42,openingPre,sizeof openingPre)||
       !valid(0x3726b2,openingReg,sizeof openingReg)||
       !valid(0x35fa10,writer,sizeof writer)) {
        PrototypeLog("signature mismatch",1);return false;
    }
    const bool rp=RedirectObserver(base,0x35fe4c,reinterpret_cast<void*>(ReplacePreseasonBuilder),0x35fc80);
    const bool rr=RedirectObserver(base,0x3726bd,reinterpret_cast<void*>(ExpandNativeRegular),0x374d50);
    const bool op=RedirectObserver(base,0x35fe42,reinterpret_cast<void*>(ImportOpeningSchedule<0>),0x344960);
    const bool orr=RedirectObserver(base,0x3726b2,reinterpret_cast<void*>(ImportOpeningSchedule<25>),0x344960);
    const bool rankHook=RedirectObserver(base,0x378411,reinterpret_cast<void*>(CaptureBeforeSeasonIncrement));
    PrototypeLog("rank capture hook installed",rankHook);
    PrototypeLog("opening preseason hook installed",op);
    PrototypeLog("opening regular hook installed",orr);
    PrototypeLog("preseason hook installed",rp);
    PrototypeLog("regular hook installed",rr);
    return InstallCalendarYearPrototype(base) && rp && rr && op && orr && rankHook;
}
