#include "../Source/BroadcastPlan.h"
#include <cstdlib>
#include <iostream>
#include <map>

int main() {
    using namespace BroadcastPlan;
    unsigned season=0;
    while(std::cin>>season) {
        Calendar out;
        std::map<std::pair<unsigned,unsigned>,unsigned> before,after;
        for(unsigned i=0;i<272;++i) {
            unsigned w=0,a=0,h=0;
            if(!(std::cin>>w>>a>>h) || w>=18 || a>=32 || h>=32)return 2;
            out[w].push_back({a,h,0,0,0,0});++before[{a,h}];
        }
        unsigned swap=11;
        if(!MakePlan(season,out,swap)) return 3;
        const unsigned year=2026+season,d=OnOrAfter(Ordinal(year,9,1),1)+3;
        const unsigned xmas=Ordinal(year,12,25),ends=OnOrAfter(Ordinal(year,11,1),0);
        const unsigned turkey=OnOrAfter(Ordinal(year,11,1),4)+21;
        unsigned last[32]{},gap=20000,christmas=0,early=0,late=0;
        for(unsigned w=0;w<18;++w) for(const auto& g:out[w]) {
            const unsigned date=d+7*w+g.day;
            const unsigned stamp=1440*date+g.minute+(date>=ends?300u:240u);
            ++after[{g.away,g.home}];
            for(unsigned team:{g.away,g.home}) {
                if(last[team]) {
                    if(stamp<last[team]+rest) return 4;
                    gap=(std::min)(gap,stamp-last[team]);
                }
                last[team]=stamp;
            }
            if(date==xmas) {
                if(g.minute==780) christmas|=1;
                else if(g.minute==990) christmas|=2;
                else if(g.minute==1215) christmas|=4;
                else return 5;
            }
            if(g.holiday && date==turkey && g.home==18 && g.minute==780)++early;
            if(g.holiday && date==turkey && g.home==10 && g.minute==990)++late;
        }
        if(before!=after || christmas!=7 || early!=1 || late!=1) return 6;
        std::cout<<year<<" 272 games, "<<gap/60.0<<" hours minimum, holidays valid\n";
    }
}
