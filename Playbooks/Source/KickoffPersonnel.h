#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <tuple>
#include <vector>

namespace KickoffPersonnel {
struct Player { int id, position, kickReturn, runBlock; bool available; };
struct Depth { int position, rank, id; };  // zero-based rank
struct Role { int position, rank; };
using Formation = std::array<Role, 11>;
using Unit = std::array<int, 11>;
constexpr int Return=21, FormerFullback=2;

inline int Group(int pos) {
    if(pos==4) return 0;
    if(pos==1) return 1;
    if(pos>=13 && pos<=15) return 2;
    if(pos>=5 && pos<=9) return 3;
    return 4;
}

inline bool Supported(Formation roles) {
    // Multiset check: a different ordering preserves field slots; no fake,
    // punt, ordinary offensive set, or uncovered package can opt in.
    constexpr std::array<std::array<int,11>,3> known{{
        {{32,33,65,66,209,225,241,258,289,336,337}},
        {{33,65,81,97,113,129,145,161,177,336,337}},
        {{17,32,48,49,50,51,52,64,65,336,337}},
    }};
    std::array<int,11> key{};
    for(std::size_t i=0;i<roles.size();++i) {
        if(roles[i].position<0 || roles[i].position>23 || roles[i].rank<0 || roles[i].rank>15)
            return false;
        key[i]=16*roles[i].position+roles[i].rank;
    }
    std::sort(key.begin(),key.end());
    return std::find(known.begin(),known.end(),key)!=known.end();
}

inline bool Assign(const std::vector<Player>& roster, std::vector<Depth> depth,
                   const Formation& roles, Unit& output) {
    if(!Supported(roles) || roster.size()>92 || depth.size()>92) return false;
    std::sort(depth.begin(),depth.end(),[](Depth a,Depth b){
        return std::tie(a.position,a.rank)<std::tie(b.position,b.rank);
    });
    for(std::size_t i=1;i<depth.size();++i)
        if(depth[i].position==depth[i-1].position && depth[i].rank==depth[i-1].rank) return false;
    const auto index=[&](int id) {
        for(std::size_t i=0;i<roster.size();++i)
            if(roster[i].id==id) return static_cast<int>(i);
        return -1;
    };
    std::vector<int> ret, listed, extra;
    std::array<bool,92> protectedPlayer{}, realStarter{};
    std::array<bool,92> listedNaturally{};
    for(auto row:depth) {
        const auto p=index(row.id);
        if(p<0) continue;
        if(row.position==roster[p].position) listedNaturally[p]=true;
        if(row.position>=0 && row.position<=20 && (row.rank==0 || (row.position==14 && row.rank==1))) {
            protectedPlayer[p]=true;
            if(row.position!=FormerFullback) realStarter[p]=true;
        }
    }
    for(std::size_t i=0;i<roster.size();++i) {
        const auto& p=roster[i];
        if(p.id<0 || p.id>=0x7fff || index(p.id)!=static_cast<int>(i) || p.position<0 || p.position>20 ||
           p.kickReturn<0 || p.kickReturn>99 || p.runBlock<0 || p.runBlock>99) return false;
        if(!p.available) continue;
        ret.push_back(static_cast<int>(i));
        if(Group(p.position)<4 && !realStarter[i] && !listedNaturally[i]) extra.push_back(static_cast<int>(i));
    }
    if(ret.size()<11) return false;
    std::sort(ret.begin(),ret.end(),[&](int a,int b){
        return std::make_pair(-roster[a].kickReturn,roster[a].id)<
               std::make_pair(-roster[b].kickReturn,roster[b].id);
    });
    std::array<int,92> deepest{};
    deepest.fill(0);
    for(auto row:depth) {
        const auto p=index(row.id);
        if(p<0 || row.rank<=0 || !roster[p].available || row.position!=roster[p].position ||
           Group(row.position)==4 || protectedPlayer[p]) continue;
        if(!deepest[p]) listed.push_back(p);
        deepest[p]=std::max(deepest[p],row.rank);
    }
    auto blockerOrder=[&](int a,int b){
        return std::make_tuple(Group(roster[a].position),-deepest[a],-roster[a].runBlock,roster[a].id)<
               std::make_tuple(Group(roster[b].position),-deepest[b],-roster[b].runBlock,roster[b].id);
    };
    std::sort(listed.begin(),listed.end(),blockerOrder);
    for(int p:extra) {
        deepest[p]=1;
        for(auto row:depth)
            if(row.position==roster[p].position) deepest[p]=std::max(deepest[p],row.rank+1);
    }
    std::sort(extra.begin(),extra.end(),blockerOrder);
    auto fallback=listed;
    fallback.insert(fallback.end(),extra.begin(),extra.end());
    std::stable_sort(fallback.begin(),fallback.end(),[&](int a,int b){
        return Group(roster[a].position)<Group(roster[b].position);
    });

    Unit chosen{};
    for(bool joint:{false,true}) {
        std::array<bool,92> used{};
        std::array<std::vector<int>,11> choices;
        std::vector<int> order;
        for(int i=0;i<11;++i) if(roles[i].position==Return) {
            if(roles[i].rank>1 || used[ret[roles[i].rank]]) return false;
            chosen[i]=roster[ret[roles[i].rank]].id;
            used[ret[roles[i].rank]]=true;
        }
        for(int i=0;i<11;++i) {
            auto role=roles[i];
            if(role.position==Return) continue;
            order.push_back(i);
            auto add=[&](int p){
                if(p>=0 && roster[p].available && !used[p] &&
                   std::find(choices[i].begin(),choices[i].end(),p)==choices[i].end()) choices[i].push_back(p);
            };
            if(role.position==FormerFullback) {
                for(int p:(joint?fallback:listed)) add(p);
            } else {
                for(auto row:depth)
                    if(row.position==role.position && row.rank==role.rank) add(index(row.id));
                for(auto row:depth) if(row.position==role.position) {
                    const auto p=index(row.id);
                    if(p>=0 && (!joint || !protectedPlayer[p])) add(p);
                }
                if(joint && role.position<=18) for(int p:fallback) add(p);
            }
        }
        std::sort(order.begin(),order.end(),[&](int a,int b){
            return std::make_tuple(roles[a].position!=FormerFullback,choices[a].size(),a)<
                   std::make_tuple(roles[b].position!=FormerFullback,choices[b].size(),b);
        });
        // Bounded even on unexpected badly depleted rosters. Do not return a
        // partially filled unit if the budget is exhausted.
        unsigned steps=0;
        auto match=[&](auto&& self,std::size_t at)->bool {
            if(at==order.size()) return true;
            if(++steps>20000) return false;
            const auto slot=order[at];
            for(int p:choices[slot]) if(!used[p]) {
                used[p]=true;
                chosen[slot]=roster[p].id;
                if(self(self,at+1)) return true;
                used[p]=false;
                if(steps>20000) break;
            }
            return false;
        };
        if(match(match,0)) {
            output=chosen;
            return true;
        }
    }
    return false;
}
}

