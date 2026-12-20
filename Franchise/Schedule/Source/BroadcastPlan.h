#ifndef MADDEN_BROADCAST_PLAN_H
#define MADDEN_BROADCAST_PLAN_H
#include <algorithm>
#include <array>
#include <random>
#include <vector>
#include <utility>

namespace BroadcastPlan {
struct Game {
    unsigned away,home,day,minute,holiday,special;
    bool operator==(const Game& r) const {
        return away==r.away && home==r.home && day==r.day && minute==r.minute &&
               holiday==r.holiday && special==r.special;
    }
};
struct Slot { unsigned day,minute,holiday; };
using Calendar=std::array<std::vector<Game>,18>;
constexpr unsigned rest=5760;

constexpr bool Leap(unsigned y){return y%4==0 && (y%100!=0 || y%400==0);}
constexpr unsigned Ordinal(unsigned y,unsigned m,unsigned d) {
    constexpr unsigned prior[]={0,31,59,90,120,151,181,212,243,273,304,334};
    const unsigned p=y-1u;
    return 365u*p+p/4u-p/100u+p/400u+prior[m-1u]+d+((m>2 && Leap(y))?1u:0u);
}
constexpr unsigned Weekday(unsigned ordinal){return ordinal%7u;} // Sunday=0
constexpr unsigned OnOrAfter(unsigned ord,unsigned weekday) {
    return ord+(weekday+7u-Weekday(ord))%7u;
}

inline bool MakePlan(unsigned season,Calendar& cal,unsigned& swapWeek) {
    if(season>=30) return false;
    const unsigned year=2026u+season;
    const unsigned openingDay=OnOrAfter(Ordinal(year,9,1),1)+3;
    const unsigned turkey=OnOrAfter(Ordinal(year,11,1),4)+21;
    const unsigned christmas=Ordinal(year,12,25);
    const unsigned tw=(turkey-openingDay)/7u,cw=(christmas-openingDay)/7u;
    const unsigned christmasDay=(christmas-openingDay)%7u;
    if(tw>=18 || cw>=18) return false;
    const auto find=[](const std::vector<Game>& games,unsigned host) {
        for(unsigned i=0;i<games.size();++i) if(games[i].home==host) return i;
        return 16u;
    };
    unsigned appearances[32]{};
    for(const auto& week:cal) {
        unsigned seen=0;
        if(week.size()<8 || week.size()>16) return false;
        for(const auto& g:week) {
            if(g.away>=32 || g.home>=32 || g.away==g.home) return false;
            const unsigned pair=(1u<<g.away)|(1u<<g.home);
            if(seen&pair) return false;
            seen|=pair; ++appearances[g.away]; ++appearances[g.home];
        }
    }
    for(unsigned n:appearances) if(n!=17) return false;
    auto schedule=cal;
    swapWeek=11;
    if(find(schedule[tw],18)==16u || find(schedule[tw],10)==16u) {
        if(!season || find(schedule[11],18)==16u || find(schedule[11],10)==16u) return false;
        std::swap(schedule[11],schedule[tw]); swapWeek=tw;
    }
    std::array<std::array<Slot,16>,18> pins{};
    pins[tw][find(schedule[tw],18)]={0,780,1};
    pins[tw][find(schedule[tw],10)]={0,990,1};
    constexpr unsigned holidays[3]={780,990,1215};
    if(!season) {
        constexpr unsigned pairing[3][2]={{19,0},{2,3},{23,27}};
        for(unsigned k=0;k<3;++k) {
            const auto& week=schedule[cw];
            auto it=std::find_if(week.begin(),week.end(),[&](const Game& g) {
                return g.away==pairing[k][0] && g.home==pairing[k][1];
            });
            if(it==week.end()) return false;
            pins[cw][static_cast<unsigned>(it-week.begin())]={christmasDay,holidays[k],0};
        }
    } else {
        std::array<unsigned,16> candidate{};
        for(unsigned i=0;i<16;++i)candidate[i]=i;
        const auto& week=schedule[cw];
        std::sort(candidate.begin(),candidate.begin()+week.size(),[&](unsigned a,unsigned b) {
            return std::pair<unsigned,unsigned>{week[a].away,week[a].home} <
                   std::pair<unsigned,unsigned>{week[b].away,week[b].home};
        });
        std::mt19937 chooser(8210u+year);
        std::shuffle(candidate.begin(),candidate.begin()+week.size(),chooser);
        for(unsigned k=0;k<3;++k)
            pins[cw][candidate[k]]={christmasDay,holidays[k],0};
    }
    const unsigned ends=OnOrAfter(Ordinal(year,11,1),0);
    const auto utc=[&](unsigned w,const Slot& s) {
        const unsigned date=openingDay+7u*w+s.day;
        return 1440u*date+s.minute+(date>=ends?300u:240u);
    };
    unsigned nextPins[18][32]{};
    for(unsigned w=1;w<18;++w) for(unsigned g=0;g<schedule[w].size();++g) {
        if(!pins[w][g].minute) continue;
        const auto& game=schedule[w][g];
        nextPins[w-1][game.away]=nextPins[w-1][game.home]=utc(w,pins[w][g]);
    }

    for(unsigned attempt=0;attempt<96;++attempt) {
        auto plan=schedule;
        unsigned last[32]{};
        std::mt19937 pick(40u+season*199u+attempt);
        bool good=true;
        for(unsigned w=0;w<18 && good;++w) {
            auto& week=plan[w];
            const unsigned n=static_cast<unsigned>(week.size());
            std::array<Slot,16> assigned=pins[w];
            std::vector<Slot> events;
            const auto add=[&](unsigned d,unsigned m) {
                if(w!=cw || d!=christmasDay) events.push_back({d,m,0});
            };
            if(w<17) {add(0,w==tw?1220u:1215u);add(4,1215);}
            add(3,1220);
            if(w>=15) {add(2,990);add(2,1200);}
            std::vector<unsigned> free;
            const auto fits=[&](unsigned g,const Slot& s) {
                const unsigned kickoff=utc(w,s);
                for(unsigned t:{week[g].away,week[g].home})
                    if(kickoff<last[t]+rest ||
                      (nextPins[w][t] && nextPins[w][t]<kickoff+rest)) return false;
                return true;
            };
            for(unsigned g=0;g<n;++g) {
                if(!assigned[g].minute) free.push_back(g);
                else if(!fits(g,assigned[g])) {good=false;break;}
            }
            if(!good || free.size()<events.size()) {good=false;break;}
            std::sort(free.begin(),free.end(),[&](unsigned a,unsigned b) {
                return std::pair<unsigned,unsigned>{week[a].away,week[a].home} <
                       std::pair<unsigned,unsigned>{week[b].away,week[b].home};
            });
            const auto filler=static_cast<unsigned>(free.size()-events.size());
            const unsigned normal=(w==cw && christmasDay==3)?2u:3u;
            bool matched=false;
            for(unsigned late=(std::min)(4u,filler);late<=filler && !matched;++late) {
                auto slots=events;
                slots.insert(slots.end(),filler-late,Slot{normal,780,0});
                // Wed Christmas 16:30 to Sun 16:25 falls five minutes short.
                // Allow 16:30 on that Sunday only if the normal windows fail.
                const unsigned lateTime=normal==2 ? 900u :
                    (christmasDay==6 && w==cw+1u && attempt>=16 ? 990u : 985u);
                slots.insert(slots.end(),late,Slot{normal,lateTime,0});
                if(normal==3 && late>=3 && (attempt%4u)!=3u)
                    slots.back().minute=965;
                std::array<std::vector<unsigned>,16> options;
                for(unsigned g:free) {
                    for(unsigned j=0;j<slots.size();++j) if(fits(g,slots[j])) options[g].push_back(j);
                    std::shuffle(options[g].begin(),options[g].end(),pick);
                }
                auto byNeed=free;
                std::stable_sort(byNeed.begin(),byNeed.end(),[&](unsigned a,unsigned b) {
                    return options[a].size()<options[b].size();
                });
                std::array<unsigned,16> owner;
                owner.fill(16);
                const auto match=[&](auto&& self,unsigned g,unsigned& visits)->bool {
                    for(unsigned pos:options[g]) {
                        if(visits&(1u<<pos)) continue;
                        visits|=1u<<pos;
                        if(owner[pos]==16 || self(self,owner[pos],visits)) {owner[pos]=g;return true;}
                    }
                    return false;
                };
                matched=true;
                for(unsigned g:byNeed) {
                    unsigned visits=0;
                    if(!match(match,g,visits)) {matched=false;break;}
                }
                if(matched) for(unsigned j=0;j<slots.size();++j) assigned[owner[j]]=slots[j];
            }
            if(!matched) {good=false;break;}
            for(unsigned g=0;g<n;++g) {
                auto& game=week[g];
                const auto slot=assigned[g];
                if(!fits(g,slot) || !slot.minute) {good=false;break;}
                game.day=slot.day; game.minute=slot.minute; game.holiday=slot.holiday;
                last[game.away]=last[game.home]=utc(w,slot);
            }
            std::stable_sort(week.begin(),week.end(),[](const Game& a,const Game& b) {
                return std::pair<unsigned,unsigned>{a.day,a.minute}<std::pair<unsigned,unsigned>{b.day,b.minute};
            });
        }
        if(good) {cal.swap(plan);return true;}
    }
    return false;
}
}
#endif
