#include "../Source/ManualExtension.h"
#include <cassert>
#include <initializer_list>
#include <cstdio>
using namespace ManualExtension;
Offer Make(unsigned term,unsigned total,unsigned bonus) {
    Offer o{};o.term=term;o.total=total;o.bonus=bonus;
    if(term && term<=Slots && total>=bonus){unsigned b=total-bonus;for(unsigned i=0;i<term;++i){o.base[i]=b/term+(i==term-1?b%term:0);o.guarantee[i]=bonus/term;}}
    return o;
}
int main() {
    unsigned long long n=0;
    for(unsigned term=1;term<=7;++term)for(unsigned r=1;r<=term;++r)for(unsigned add=1;add<=7;++add)
    for(unsigned base=1;base<=1000;base+=47)for(unsigned bonus=0;bonus<=1000;bonus+=49) {
        Deal old{};old.term=term;old.remaining=r;old.bonus=200;
        for(unsigned i=0;i<term;++i){old.base[i]=base+i;old.guarantee[i]=bonus+i;old.total+=old.base[i];}
        old.total+=old.bonus;old.current=old.base[term-r]+old.guarantee[term-r];assert(OldValid(old));
        const auto next=Make(add,1000+base,bonus);const auto p=Append(old,next);assert(p.valid==(r+add<=7));
        if(p.valid) {
            assert(p.combined.remaining==r+add&&p.combined.term==r+add&&p.combined.current==old.current);
            for(unsigned i=0;i<r;++i){assert(p.combined.base[i]==old.base[term-r+i]);assert(p.combined.guarantee[i]==old.guarantee[term-r+i]);}
            for(unsigned i=0;i<add;++i){assert(p.combined.base[r+i]==next.base[i]);assert(p.combined.guarantee[r+i]==next.guarantee[i]);}
            assert(p.combined.total==p.oldBase+p.oldBonus+next.total&&p.combined.bonus==p.oldBonus+next.bonus);
        }
        ++n;
    }
    for(unsigned max=0;max<=8;++max)for(unsigned term=0;term<=8;++term){assert(AllowedTerm(term,max)==(max>=1&&max<=7&&term>=1&&term<=max));++n;}
    for(unsigned active=0;active<=1;++active)for(unsigned failed=0;failed<=1;++failed)
    for(unsigned id:{12u,13u,Missing})for(unsigned team:{3u,4u,32u})for(unsigned matches=0;matches<=1;++matches){
        assert(ApprovalIdentity(active!=0,failed!=0,12,3,id,team,matches!=0)==(active&&!failed&&id==12&&team==3&&matches));++n;
    }
    // Pre-submit and direct commit stale visible scope: only genuinely
    // inactive UI/work may use stock for an expired or non-owned incumbent.
    for(unsigned prior=0;prior<=1;++prior)for(unsigned active=0;active<=1;++active)
    for(unsigned owner=0;owner<=1;++owner)for(unsigned club:{3u,4u,1009u})
    for(unsigned remain:{0u,1u,7u}){
        const bool activeContract=owner==1&&club==3&&remain>0;
        const auto expected=activeContract?AppendActive:(prior||active?RefuseStale:StockInactive);
        assert(ClassifyRoute(prior!=0,active!=0,owner,club,3,remain)==expected);++n;
        if(prior&&!activeContract)assert(expected!=StockInactive);
    }
    for(unsigned r=0;r<=8;++r)for(unsigned shown=0;shown<=8;++shown){
        const auto x=DisplayedTerm(r,shown);
        const bool valid=(r==7&&shown==1)||(r>=1&&r<7&&shown>=1&&shown<=7-r);
        assert(x.valid==valid);if(valid){assert(x.current==r&&x.added==(r==7?0:shown)&&x.total==r+x.added&&x.total<=7);}++n;
    }
    assert(DisplayedTerm(2,2).total==4 && DisplayedTerm(2,3).total==5 && DisplayedTerm(7,1).added==0);
    // Preview old active beginning at current slot, then new-only arrays.
    for(unsigned term=1;term<=7;++term)for(unsigned remain=1;remain<=term;++remain)
    for(unsigned selected=0;selected<=8;++selected) {
        Deal old{};old.term=term;old.remaining=remain;old.bonus=100;
        for(unsigned i=0;i<term;++i){old.base[i]=200+i*23;old.guarantee[i]=7+i*3;old.total+=old.base[i];}
        old.total+=old.bonus;old.current=old.base[term-remain]+old.guarantee[term-remain];
        unsigned a[7]{301,302,303,304,305,306,307},b[7]{11,12,13,14,15,16,17};
        const unsigned add=selected&&selected<=7-remain?selected:0;
        assert(PreviewCount(old,selected)==remain+add);
        for(unsigned row=0;row<=3;++row)for(unsigned col=0;col<=7;++col){
            const auto c=PreviewCell(old,selected,a,b,row,col);
            assert(c.valid==(row<3&&col<remain+add));
            if(c.valid){const bool prior=col<remain;const unsigned slot=prior?term-remain+col:col-remain;
                const unsigned base=prior?old.base[slot]:a[slot],bonus=prior?old.guarantee[slot]:b[slot];
                assert(c.isOld==prior&&c.value==(row==0?bonus:(row==1?base:base+bonus)));}
            ++n;
        }
        assert(old.term==term&&old.remaining==remain&&old.current==old.base[term-remain]+old.guarantee[term-remain]);++n;
    }
    Deal late{};late.term=late.remaining=4;late.base[0]=24328;late.base[1]=26804;late.base[2]=29532;late.base[3]=32536;
    for(unsigned i=0;i<4;++i)late.guarantee[i]=2972;
    late.current=27300;late.total=125088;late.bonus=11888;assert(OldValid(late));assert(NewTotalHeadroom(late)==137055);
    assert(!Append(late,Make(3,146295,10000)).valid);assert(Append(late,Make(3,137055,10000)).valid);
    Deal old7{};old7.term=7;old7.remaining=1;old7.bonus=70;old7.total=770;
    for(unsigned i=0;i<7;++i){old7.base[i]=100;old7.guarantee[i]=20;}
    old7.current=120;assert(OldValid(old7));assert(Append(old7,Make(6,600,60)).valid);
    auto bad=old7;bad.remaining=7;assert(!Append(bad,Make(1,100,10)).valid);bad.remaining=0;assert(!Append(bad,Make(1,100,10)).valid);
    bad=old7;bad.current++;assert(!Append(bad,Make(1,100,10)).valid);
    auto next=Make(3,1000,100);next.guarantee[0]++;assert(!Append(old7,next).valid);
    std::printf("PASS %llu contract compaction/extension comparisons; late packed field, native rounding, old bonus carry, seven-year maximum, invalid data guards.\n",n);
}
