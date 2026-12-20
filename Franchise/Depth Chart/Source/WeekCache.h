#pragma once
#include <cstdint>
namespace CPUChart {
struct ScheduleStamp {
    std::uint64_t matchups=0;
    std::uint32_t pending=0, completed=0;
    bool valid=false;
};
enum class Pass { Targeted, NewWeek, Reload };
class WeekCache {
    bool initialized=false;
    unsigned year=0, phase=0, week=0;
    ScheduleStamp schedule{};
public:
    Pass Observe(unsigned y,unsigned p,unsigned w,ScheduleStamp next) {
        const bool fresh=!initialized || year!=y || phase!=p || week!=w;
        const bool reloaded=!fresh && schedule.valid && next.valid &&
            (schedule.matchups!=next.matchups || (schedule.completed&next.pending)!=0);
        if(fresh || reloaded) schedule=next;
        else if(next.valid) {
            next.completed|=schedule.completed;
            schedule=next;
        }
        initialized=true;year=y;phase=p;week=w;
        return fresh?Pass::NewWeek:(reloaded?Pass::Reload:Pass::Targeted);
    }
};
}