#pragma once

namespace MarketPriority {
constexpr unsigned Groups=17, Limit=55;
struct Bid {
    unsigned team, total, bonus, years;
    bool Same(const Bid& b) const {
        return years && team==b.team && total==b.total && bonus==b.bonus && years==b.years;
    }
};
struct Coverage {
    unsigned need[Groups]{};
    unsigned hits[Groups][Limit]{};
    unsigned found[Groups]{};

    bool Check(const Bid& cpu,const Bid& current,unsigned group,
               const unsigned* counts,const unsigned* minimum,bool requiredShadow=false) {
        if(!cpu.Same(current)||group>=Groups||(requiredShadow ? counts[group]>=minimum[group] : counts[group]<minimum[group]))return false;
        unsigned slots=0;
        for(unsigned g=0;g<Groups;++g) {
            if(counts[g]>Limit||minimum[g]>Limit)return false;
            if(counts[g]<minimum[g]) {
                need[g]=minimum[g]-counts[g];
                slots+=need[g];
            }
        }
        return slots && slots<=Limit;
    }

    // Keep the cheapest distinct player rows for each missing group only.
    void Consider(unsigned g,unsigned hit) {
        if(g>=Groups||!need[g]||!hit)return;
        unsigned n=found[g];
        if(n==need[g] && hits[g][n-1]<=hit)return;
        if(n==need[g])--n;
        while(n && hits[g][n-1]>hit) {
            hits[g][n]=hits[g][n-1];
            --n;
        }
        hits[g][n]=hit;
        if(found[g]<need[g])++found[g];
    }

    struct Affordable { unsigned slots,cost; };
    // Preserve only the number of actual openings fillable before this offer.
    // `filled` is a group whose one opening is already covered by the offered player.
    Affordable Best(unsigned room,unsigned filled=Groups,unsigned paidCheapest=Groups) const {
        unsigned used[Groups]{},cost=0,slots=0;
        if(paidCheapest<Groups && found[paidCheapest])used[paidCheapest]=1;
        for(;;) {
            unsigned best=Groups;
            for(unsigned g=0;g<Groups;++g) {
                unsigned available=found[g];
                if(g==filled && need[g] && available>=need[g])--available;
                if(used[g]<available && (best==Groups || hits[g][used[g]]<hits[best][used[best]]))
                    best=g;
            }
            if(best==Groups || hits[best][used[best]]>room-cost)return {slots,cost};
            cost+=hits[best][used[best]++]; ++slots;
        }
    }
    unsigned AffordableCost(unsigned room) const {return Best(room).cost;}
    struct RequiredEvidence {
        unsigned missing,cheapestSameGroup,alternateSlots,alternateCost,withSlots,withCost;
        bool cheaperAlternativePreservesSlots;
    };
    // Shadow only: alternate asks are not commitments and stock cap relief may
    // change room. Do not use this evidence as an automatic rejection policy.
    RequiredEvidence Required(unsigned room,unsigned hit,unsigned g) const {
        RequiredEvidence e{};
        if(g>=Groups||!need[g]||!hit)return e;
        for(unsigned n:need)e.missing+=n;
        if(found[g])e.cheapestSameGroup=hits[g][0];
        // Count the cheapest same-position replacement once, not the maximum
        // number of unrelated holes. The chosen alternate was inside the list.
        if(e.cheapestSameGroup && e.cheapestSameGroup<=room) {
            const auto before=Best(room-e.cheapestSameGroup,Groups,g);
            e.alternateSlots=1+before.slots;e.alternateCost=e.cheapestSameGroup+before.cost;
        }
        if(hit<=room) {
            const auto after=Best(room-hit,g);e.withSlots=1+after.slots;e.withCost=hit+after.cost;
            e.cheaperAlternativePreservesSlots=e.cheapestSameGroup && e.cheapestSameGroup<hit && e.alternateSlots>e.withSlots;
        }
        return e;
    }
    bool Displaces(unsigned room,unsigned hit) const {
        const unsigned cost=AffordableCost(room);
        return cost && hit>room-cost;
    }
};
}
