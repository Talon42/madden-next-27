#include "OpeningCalendar.inl"

using RolloverRanks=ScheduleRanks::Ranks;

static bool FranchiseSeasonKey(unsigned finishedYear,std::uint64_t& key) {
    constexpr char total[]="select count(*) into \x82 from 'HHCS' where ('RYES' = \x85) and ('TWES' = \x85) and ('ATSG' > \x85)\n";
    constexpr char verify[]="select 'CSAG' into \x85 and 'CSHG' into \x85 from 'HHCS' where ('RYES' = \x85) and ('TWES' = \x85) and ('NWES' = \x85) and ('GTAG' = \x85) and ('GTHG' = \x85) and ('ATSG' > \x85)\n";
    constexpr char finale[]="select 'GTAG' into \x85 and 'GTHG' into \x85 and 'CSAG' into \x85 and 'CSHG' into \x85 from 'HHCS' where ('RYES' = \x85) and ('TWES' = \x85) and ('NWES' = \x85) and ('MNGS' = \x85) and ('ATSG' > \x85)\n";
    unsigned totalOpening=0;
    if(runQuery(nullptr,total,&totalOpening,0u,25u,1u) || totalOpening!=272) return false;
    key=14695981039346656037ull;
    const auto mix=[&](unsigned n) { key=(key ^ n)*1099511628211ull; };
    for(const auto& match:openingGames) {
        unsigned awayScore=0,homeScore=0;
        if(runQuery(nullptr,verify,&awayScore,&homeScore,0u,25u,match[0],match[1],match[2],1u))
            return false;
        mix(awayScore);mix(homeScore);
    }
    mix(finishedYear);
    if(finishedYear) {
        unsigned games=0;
        if(runQuery(nullptr,total,&games,finishedYear,25u,1u) || games!=272) return false;
        unsigned seen=0;
        for(unsigned s=0;s<16;++s) {
            unsigned a=0,h=0,as=0,hs=0;
            if(runQuery(nullptr,finale,&a,&h,&as,&hs,finishedYear,25u,17u,s,1u) ||
               a>=32 || h>=32 || a==h || (seen&((1u<<a)|(1u<<h)))) return false;
            seen|=(1u<<a)|(1u<<h); mix(a);mix(h);mix(as);mix(hs);
        }
    }
    return true;
}

static bool LoadRanks(unsigned year,RolloverRanks& ranks) {
    std::uint64_t key=0;
    if(year==0 || !FranchiseSeasonKey(year-1,key)) {
        PrototypeLog("rollover history guard rejected year",year);
        return false;
    }
    const bool ok=ScheduleRanks::Lookup(root,key,ranks);
    PrototypeLog("rollover ranks verified",ok);
    if(ok) for(const auto& division:ranks.clubs)
        Gameplay::LogFormat(L"Schedule","calendar rollover ranks %u %u %u %u\n",division[0],division[1],division[2],division[3]);
    return ok;
}

static void CaptureRanks(unsigned finishedYear) {
    std::uint64_t key=0;
    if(!FranchiseSeasonKey(finishedYear,key)) {
        PrototypeLog("rank capture history guard rejected season",finishedYear);
        return;
    }
    constexpr char select[]="select 'DIGD' into \x85 and 'SDST' into \x85 and 'IWST' into \x85 and 'OLST' into \x85 and 'ITST' into \x85 from 'MAET' where ('DIGT' = \x85)\n";
    RolloverRanks ranks{};
    std::memset(&ranks,0xff,sizeof ranks);
    for(unsigned id=0;id<32;++id) {
        unsigned div=0,rank=0,w=0,l=0,t=0;
        if(runQuery(nullptr,select,&div,&rank,&w,&l,&t,id) ||
           div>=8 || rank>=4 || w+l+t!=17 || ranks.clubs[div][rank]!=0xffffffffu) {
            PrototypeLog("rank capture invalid standing for team",id);
            return;
        }
        ranks.clubs[div][rank]=id;
    }
    if(!ScheduleRanks::Valid(ranks))return;
    PrototypeLog("rank snapshot persisted",ScheduleRanks::Capture(root,key,ranks));
}

static int __cdecl CaptureBeforeSeasonIncrement(void* db,const char* sql,unsigned nextYear,unsigned nextScheduleYear) {
    unsigned current=0;
    if(!db && !runQuery(nullptr,reinterpret_cast<const char*>(engine+0x41692c),&current) &&
       current<30 && nextYear==current+1u) CaptureRanks(current);
    return runQuery(db,sql,nextYear,nextScheduleYear);
}
