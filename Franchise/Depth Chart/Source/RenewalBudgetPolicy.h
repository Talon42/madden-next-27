
#pragma once
#include <cstdint>
namespace RenewalBudgetPolicy {
constexpr unsigned Groups=17,MaxRoster=55;
constexpr unsigned groupOf[]={0,1,2,3,4,5,6,7,6,5,8,8,9,10,11,10,12,13,14,15,16};
struct Bounds {std::uint64_t lower,upper;unsigned holes;};
inline Bounds Compute(const unsigned* counts,const unsigned* mins,unsigned picks,unsigned pickCost,unsigned floor) {
 unsigned holes=0;for(unsigned g=0;g<Groups;++g)if(counts[g]<mins[g])holes+=mins[g]-counts[g];
 return {std::uint64_t(pickCost)+std::uint64_t(holes>picks?holes-picks:0)*floor,
         std::uint64_t(pickCost)+std::uint64_t(holes)*floor,holes};
}
struct Context {unsigned club=999,cap=0,pay=0,picks=0,pickCost=0,floor=0;unsigned counts[Groups]{},mins[Groups]{};bool valid=false;};
// Only after native approval, normal non-holdout expired deals. A mandatory
// signing which improves/doesn't worsen projected feasibility is allowed.
// Optimistic coverage is intentional; uncertain lower/upper straddles pass.
inline bool Refuse(const Context& s,unsigned group,unsigned proposed,bool expired,bool normal,bool approved) {
 if(!s.valid||group>=Groups||!expired||!normal||!approved||proposed<s.pay||proposed>s.cap)return false;
 const auto before=Compute(s.counts,s.mins,s.picks,s.pickCost,s.floor);
 unsigned after[Groups]{};for(unsigned g=0;g<Groups;++g)after[g]=s.counts[g];++after[group];
 const auto next=Compute(after,s.mins,s.picks,s.pickCost,s.floor);
 const auto room=std::int64_t(s.cap)-s.pay,nextRoom=std::int64_t(s.cap)-proposed;
 const auto margin=room-static_cast<std::int64_t>(before.lower),nextMargin=nextRoom-static_cast<std::int64_t>(next.lower);
 return nextMargin<0&&nextMargin<margin;
}
}

