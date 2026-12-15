// Patch 6 scratch integration. Plan first, then replace only newly generated regular slots.


static bool BroadcastEnabled() {
#if defined(MADDEN_FRANCHISE_CANDIDATE)
    return true;
#else
    const auto flags=GetFileAttributesW((root+L"FranchiseBroadcastCanary.flag").c_str());
    return flags!=INVALID_FILE_ATTRIBUTES && !(flags&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT));
#endif
}

static unsigned ApplyPostseasonSlots(unsigned year) {
    struct GameTime { unsigned phase,week,slot,day,minute; };
    // Conference slots 0=AFC and 1=NFC were confirmed from completed saves.
    const bool afcEarly=((2026u+year)&1u)!=0;
    const GameTime target[]={
        {50,18,0,2,990},{50,18,1,2,1200},{50,18,2,3,780},{50,18,3,3,990},
        {75,19,0,2,990},{75,19,1,2,1200},{75,19,2,3,900},{75,19,3,3,1110},
        {100,20,0,3,afcEarly?900u:1110u},{100,20,1,3,afcEarly?1110u:900u},
        {125,21,0,3,1110}
    };
    constexpr char read[]="select 'TADG' into \x85 and 'DOTG' into \x85 and 'ATSG' into \x85 from 'DHCS' where ('TWES' = \x85) and ('NWES' = \x85) and ('MNGS' = \x85)\n";
    constexpr char write[]="update 'DHCS' set 'TADG' = \x85 and 'DOTG' = \x85 where ('TWES' = \x85) and ('NWES' = \x85) and ('MNGS' = \x85)\n";
    GameTime original[_countof(target)]{};
    for(unsigned i=0;i<_countof(target);++i) {
        auto& g=original[i];
        g=target[i];
        unsigned state=0;
        if(runQuery(nullptr,read,&g.day,&g.minute,&state,g.phase,g.week,g.slot) || state!=0) {
            PrototypeLog("postseason timing skipped at native phase",g.phase);
            return 0;
        }
    }
    const auto store=[&](const GameTime& g) {
        return runQuery(nullptr,write,g.day,g.minute,g.phase,g.week,g.slot);
    };
    bool good=true;
    for(const auto& g:target) {
        unsigned day=0,minute=0,state=0;
        if(store(g) || runQuery(nullptr,read,&day,&minute,&state,g.phase,g.week,g.slot) ||
           state!=0 || day!=g.day || minute!=g.minute) {good=false;break;}
    }
    if(good) {PrototypeLog("postseason kickoff slots applied",_countof(target));return 0;}
    bool rolledBack=true;
    for(const auto& g:original) if(store(g)) rolledBack=false;
    PrototypeLog("postseason timing rejected; rolled back",rolledBack);
    return rolledBack ? 0u : 19u;
}
static unsigned ApplyBroadcast(unsigned year) {
    using namespace BroadcastPlan;
    if(!BroadcastEnabled()) return 0;
    constexpr char count[]="select count(*) into \x82 from 'DHCS' where ('TWES' = \x85) and ('NWES' = \x85)\n";
    constexpr char read[]="select 'GTAG' into \x85 and 'GTHG' into \x85 and 'TADG' into \x85 and 'DOTG' into \x85 and 'GTFG' into \x83 and 'UHFG' into \x83 and 'ATSG' into \x85 from 'DHCS' where ('TWES' = \x85) and ('NWES' = \x85) and ('MNGS' = \x85)\n";
    constexpr char write[]="update 'DHCS' set 'GTAG' = \x85 and 'GTHG' = \x85 and 'TADG' = \x85 and 'DOTG' = \x85 and 'GTFG' = \x83 and 'UHFG' = \x83 where ('TWES' = \x85) and ('NWES' = \x85) and ('MNGS' = \x85)\n";
    constexpr char move[]="update 'DHCS' set 'NWES' = \x85 where ('TWES' = \x85) and ('NWES' = \x85)\n";
    Calendar original{};
    const auto load=[&](unsigned week,unsigned slot,Game& game) {
        unsigned status=0;
        unsigned char holiday=0,special=0;
        const int rc=runQuery(nullptr,read,&game.away,&game.home,&game.day,&game.minute,
                              &holiday,&special,&status,25u,week,slot);
        game.holiday=holiday;
        game.special=special;
        return rc==0 && status==1 && game.away<32 && game.home<32 &&
               holiday<=1 && special<=1;
    };
    for(unsigned w=0;w<18;++w) {
        unsigned n=0;
        if(runQuery(nullptr,count,&n,25u,w) || n<8 || n>16) {
            PrototypeLog("broadcast unexpected week count",w+1);return 0;
        }
        original[w].resize(n);
        for(unsigned i=0;i<n;++i)
            if(!load(w,i,original[w][i])) {
                PrototypeLog("broadcast unexpected regular slot",100u*(w+1u)+i);
                return 0;
            }
    }
    Calendar target=original;
    unsigned swapWeek=11;
    if(!MakePlan(year,target,swapWeek)) {
        PrototypeLog("broadcast no validated rest-safe plan for season",year);
        return 0;
    }
    // Move only whole regular rounds; no temporary slot exists before the move.
    const auto moveRound=[&](unsigned a,unsigned b) {return runQuery(nullptr,move,b,25u,a);};
    if(swapWeek!=11) {
        unsigned busy=0;
        if(runQuery(nullptr,count,&busy,25u,31u) || busy) return 0;
        if(moveRound(11,31)) return 0;
        if(moveRound(swapWeek,11)) {
            return moveRound(31,11) ? 19u : 0u;
        }
        if(moveRound(31,swapWeek)) {
            const bool failed=(moveRound(11,swapWeek)!=0) || (moveRound(31,11)!=0);
            return failed ? 19u : 0u;
        }
        std::swap(original[11],original[swapWeek]);
    }
    const auto store=[&](unsigned week,unsigned slot,const Game& g) {
        return runQuery(nullptr,write,g.away,g.home,g.day,g.minute,g.holiday,
                        g.special,25u,week,slot);
    };
    bool ok=true;
    for(unsigned w=0;w<18 && ok;++w)
        for(unsigned i=0;i<target[w].size();++i)
            if(store(w,i,target[w][i])) {ok=false;break;}
    for(unsigned w=0;w<18 && ok;++w)
        for(unsigned i=0;i<target[w].size();++i) {
            Game check{};
            if(!load(w,i,check) || !(check==target[w][i])) {ok=false;break;}
        }
    if(ok) {
        PrototypeLog("broadcast validated and applied 272 games for season",year);
        return ApplyPostseasonSlots(year);
    }
    bool rollback=true;
    for(unsigned w=0;w<18;++w)
        for(unsigned i=0;i<original[w].size();++i)
            if(store(w,i,original[w][i])) rollback=false;
    if(swapWeek!=11)
        rollback=(moveRound(11,31)==0 && moveRound(swapWeek,11)==0 &&
                  moveRound(31,swapWeek)==0) && rollback;
    PrototypeLog("broadcast write rejected; rolled back",rollback);
    return rollback ? 0u : 19u;
}
