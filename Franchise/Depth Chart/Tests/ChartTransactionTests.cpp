#include "../Source/ChartTransaction.h"
#include "../Source/WeekCache.h"
#include <cstdio>
#include <cstdlib>
using namespace CPUChart;
void Need(bool x,const char* msg){if(!x){std::fprintf(stderr,"FAIL: %s\n",msg);std::exit(1);}}
enum Fault { None, Before, After, Partial, NoEffect };
struct Fake {
    State value;
    unsigned calls=0, writes=0, failAt=0;
    Fault fault=None;
    bool forbidRestore=false;
    bool Read(State& out) {out=value; return true;}
    bool WriteSlot(const Slot& a,const Slot& b) {
        ++calls;
        for(std::size_t i=0;i<value.chart.used;++i) {
            auto& x=value.chart.slots[i];
            if(!SameKey(a,x)||x.player!=a.player) continue;
            if(forbidRestore && calls>failAt) return false;
            if(calls==failAt && fault==Before) return false;
            if(calls==failAt && fault==NoEffect) return true;
            x=b; ++writes;
            return !(calls==failAt && (fault==After || fault==Partial));
        }
        return false;
    }
    bool WriteRatings(const Ratings& a,const Ratings& b) {
        ++calls;
        if(value.ratings!=a || (forbidRestore && calls>failAt)) return false;
        if(calls==failAt && fault==Before) return false;
        if(calls==failAt && fault==NoEffect) return true;
        if(calls==failAt && fault==Partial) {value.ratings[0]=b[0];++writes;return false;}
        value.ratings=b;++writes;
        return !(calls==failAt && fault==After);
    }
};
int main(){
    WeekCache week;
    const ScheduleStamp opening{123,0xF,0,true}, later{123,0xA,0x5,true};
    Need(week.Observe(0,25,0,opening)==Pass::NewWeek,"first matchup refreshes the league");
    Need(week.Observe(0,25,0,later)==Pass::Targeted,"ordinary Sim progress does not restart the week");
    Need(week.Observe(0,25,0,{})==Pass::Targeted,"failed read does not erase rewind evidence");
    Need(week.Observe(0,25,0,opening)==Pass::Reload,"same-week reload restores completed matchups to pending");
    Need(week.Observe(0,25,0,opening)==Pass::Targeted,"identical schedule does not restart the week again");
    Need(week.Observe(0,25,0,{456,0xF,0,true})==Pass::Reload,"different same-week matchups reset the cache");
    Need(week.Observe(0,25,1,opening)==Pass::NewWeek,"week advance resets the cache");
    Need(week.Observe(0,0,1,opening)==Pass::NewWeek,"phase advance resets the cache");
    Need(week.Observe(1,0,1,opening)==Pass::NewWeek,"season advance resets the cache");
    State before,desired;
    before.chart.used=3;
    before.chart.slots[0]={0,0,21};before.chart.slots[1]={0,1,22};before.chart.slots[2]={3,0,23};
    before.ratings.fill(70);
    desired=before;desired.chart.slots[0].player=22;desired.chart.slots[1].player=21;desired.chart.slots[2].player=24;desired.ratings.fill(89);
    Fake pass{before};
    Need(Apply(pass,true,before,desired)==Result::Applied && Equal(pass.value,desired),"valid publish");
    Need(pass.writes==4,"only changed slots plus team rating row");
    Fake human{before}; Need(Apply(human,false,before,desired)==Result::Rejected && !human.writes,"human guard");
    Fake stale{before}; stale.value.ratings[3]=71; Need(Apply(stale,true,before,desired)==Result::Rejected && !stale.writes,"stale guard");
    auto duplicate=desired;duplicate.chart.slots[1].depth=0;
    Fake mal{before};Need(Apply(mal,true,before,duplicate)==Result::Rejected && !mal.writes,"duplicate slot guard");
    auto missing=desired;missing.chart.used=2;
    Need(Apply(mal,true,before,missing)==Result::Rejected && !mal.writes,"missing slot guard");
    Need(Apply(mal,true,before,before)==Result::Unchanged && !mal.writes,"zero diff");
    unsigned trials=0;
    for(auto fault:{Before,After,Partial,NoEffect}) for(unsigned at=1;at<=4;++at) {
        Fake fail{before,0,0,at,fault};
        Need(Apply(fail,true,before,desired)==Result::RolledBack && Equal(fail.value,before),"restore both chart and ratings");
        ++trials;
    }
    Fake broken{before,0,0,2,After,true};
    Need(Apply(broken,true,before,desired)==Result::RollbackUnverified,"report recovery failure instead of claiming rollback");
    State ratingsOnly=before;ratingsOnly.ratings.fill(89);
    Fake cache{before}; Need(Apply(cache,true,before,ratingsOnly)==Result::Applied && cache.writes==1,"ratings-only refresh");
    std::printf("PASS: %u fault positions/modes plus guard, success and unverified-rollback cases\n",trials);
}
