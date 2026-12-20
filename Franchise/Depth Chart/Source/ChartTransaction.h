#pragma once
#include <array>
#include <cstddef>
namespace CPUChart {
struct Slot { unsigned pos, depth, player; };
constexpr std::size_t Limit=91;
using Ratings=std::array<unsigned,11>;
struct Chart {std::array<Slot,Limit> slots{}; std::size_t used=0;};
struct State {Chart chart; Ratings ratings{};};
enum class Result { Rejected, Unchanged, Applied, RolledBack, RollbackUnverified };
inline bool SameKey(const Slot& a,const Slot& b) {
    return a.pos==b.pos && a.depth==b.depth;
}
inline bool Valid(const State& s) {
    if(!s.chart.used || s.chart.used>Limit) return false;
    for(std::size_t i=0;i<s.chart.used;++i) {
        const auto& r=s.chart.slots[i];
        if(r.pos>=26 || r.depth>=32 || r.player>=32767) return false;
        if(i) {const auto& p=s.chart.slots[i-1];
            if(r.pos<p.pos || (r.pos==p.pos && r.depth<=p.depth)) return false;}
    }
    for(auto r:s.ratings) if(r>99) return false;
    return true;
}
inline bool Shape(const Chart& a,const Chart& b) {
    if(a.used!=b.used || a.used>Limit) return false;
    for(std::size_t i=0;i<a.used;++i) if(!SameKey(a.slots[i],b.slots[i])) return false;
    return true;
}
inline bool Equal(const State& a,const State& b) {
    if(a.ratings!=b.ratings || !Shape(a.chart,b.chart)) return false;
    for(std::size_t i=0;i<a.chart.used;++i) if(a.chart.slots[i].player!=b.chart.slots[i].player) return false;
    return true;
}
// Backend uses the game thread, a specific team, and guarded per-key writes.
// Read must validate uniqueness; WriteSlot/WriteRatings validate their previous values.
template<class Backend>
Result Apply(Backend& db,bool allowed,const State& before,const State& desired) {
    if(!allowed || !Valid(before) || !Valid(desired) || !Shape(before.chart,desired.chart))
        return Result::Rejected;
    State actual{};
    if(!db.Read(actual) || !Equal(before,actual)) return Result::Rejected;
    if(Equal(before,desired)) return Result::Unchanged;
    // A failed call can still have written; add each attempted operation to the journal first.
    std::array<std::size_t,Limit> touched{};
    std::size_t n=0;
    bool writeOk=true, ratingAttempted=false;
    for(std::size_t i=0;i<before.chart.used;++i) {
        const auto& a=before.chart.slots[i];const auto& b=desired.chart.slots[i];
        if(a.player==b.player) continue;
        touched[n++]=i;
        if(!db.WriteSlot(a,b)) {writeOk=false; break;}
    }
    if(writeOk && before.ratings!=desired.ratings) {
        ratingAttempted=true;
        writeOk=db.WriteRatings(before.ratings,desired.ratings);
    }
    if(writeOk && db.Read(actual) && Equal(actual,desired)) return Result::Applied;
    // Match either original or proposed values so an unrelated mutation is never overwritten.
    for(;n;--n) {
        const auto i=touched[n-1];
        (void)db.WriteSlot(desired.chart.slots[i],before.chart.slots[i]);
    }
    if(ratingAttempted && db.Read(actual)) {
        bool ours=true;
        for(std::size_t i=0;i<actual.ratings.size();++i)
            ours=ours && (actual.ratings[i]==before.ratings[i] || actual.ratings[i]==desired.ratings[i]);
        if(ours && actual.ratings!=before.ratings) (void)db.WriteRatings(actual.ratings,before.ratings);
    }
    return db.Read(actual) && Equal(actual,before) ? Result::RolledBack : Result::RollbackUnverified;
}
}
