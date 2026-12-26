#pragma once
#include <cstdint>
namespace ManualExtension {
constexpr unsigned Slots=7,BaseMax=65535,BonusSlotMax=32767,HitMax=131071,TotalMax=262143,BonusMax=131071,Missing=32767;
struct Deal {
    unsigned term=0,remaining=0,current=0,total=0,bonus=0,base[Slots]{},guarantee[Slots]{};
};
constexpr bool Width(unsigned base,unsigned bonus) {return base<=BaseMax && bonus<=BonusSlotMax && base+bonus<=HitMax;}
constexpr bool OldValid(const Deal& old) {
    if(!old.remaining||old.remaining>old.term||old.term>Slots||old.total> TotalMax||old.bonus>BonusMax||old.bonus>old.total||old.current>HitMax)return false;
    unsigned base=0;
    for(unsigned i=0;i<Slots;++i) {
        if(!Width(old.base[i],old.guarantee[i]) || (i>=old.term && (old.base[i]||old.guarantee[i])))return false;
        base+=old.base[i];
    }
    const unsigned slot=old.term-old.remaining;
    return old.total-old.bonus==base && old.current==old.base[slot]+old.guarantee[slot];
}
constexpr unsigned AddedMax(const Deal& old) {return OldValid(old)? Slots-old.remaining:0;}
struct Offer {unsigned term=0,total=0,bonus=0,base[Slots]{},guarantee[Slots]{};};
constexpr bool NewValid(const Offer& next) {
    if(!next.term||next.term>Slots||!next.total||next.total> TotalMax||next.bonus>BonusMax||next.bonus>next.total)return false;
    unsigned b=0,g=0;
    for(unsigned i=0;i<Slots;++i) {
        if(!Width(next.base[i],next.guarantee[i]))return false;
        if(i>=next.term && (next.base[i]||next.guarantee[i]))return false;
        if(i<next.term && next.guarantee[i]!=next.bonus/next.term)return false;
        b+=next.base[i];g+=next.guarantee[i];
    }
    return b==next.total-next.bonus && g<=next.bonus && next.bonus-g<next.term;
}
struct Plan {Deal combined{};unsigned oldBase=0,oldBonus=0,newBonusRounding=0;bool valid=false;};
constexpr Plan Append(const Deal& old,const Offer& next) {
    Plan p{};
    if(!OldValid(old)||!NewValid(next)||next.term>Slots-old.remaining)return p;
    const unsigned first=old.term-old.remaining;
    unsigned b=0,g=0;
    for(unsigned i=0;i<old.remaining;++i){p.combined.base[i]=old.base[first+i];p.combined.guarantee[i]=old.guarantee[first+i];b+=p.combined.base[i];g+=p.combined.guarantee[i];}
    p.oldBase=b;p.oldBonus=g;
    if(std::uint64_t(b)+g+next.total>TotalMax||std::uint64_t(g)+next.bonus>BonusMax)return p;
    unsigned addedG=0;
    for(unsigned i=0;i<next.term;++i){const unsigned slot=old.remaining+i;p.combined.base[slot]=next.base[i];p.combined.guarantee[slot]=next.guarantee[i];addedG+=next.guarantee[i];}
    p.newBonusRounding=next.bonus-addedG;
    p.combined.term=p.combined.remaining=old.remaining+next.term;
    p.combined.current=old.current;
    p.combined.total=b+g+next.total;p.combined.bonus=g+next.bonus;
    p.valid=OldValid(p.combined);
    return p;
}
constexpr unsigned NewTotalHeadroom(const Deal& old) {
    if(!OldValid(old))return 0;
    std::uint64_t active=0;
    for(unsigned i=old.term-old.remaining;i<old.term;++i)active+=old.base[i]+old.guarantee[i];
    return active<=TotalMax? TotalMax-static_cast<unsigned>(active):0;
}
constexpr unsigned NewBonusHeadroom(const Deal& old) {
    if(!OldValid(old))return 0;
    std::uint64_t active=0;
    for(unsigned i=old.term-old.remaining;i<old.term;++i)active+=old.guarantee[i];
    return active<=BonusMax? BonusMax-static_cast<unsigned>(active):0;
}
constexpr bool ApprovalIdentity(bool active,bool failed,unsigned expectedId,unsigned expectedTeam,unsigned id,unsigned team,bool uiMatches) {
    return active&&!failed&&expectedId==id&&expectedTeam==team&&uiMatches&&id<Missing&&team<32;
}
enum RouteDisposition {StockInactive, AppendActive, RefuseStale};
constexpr RouteDisposition ClassifyRoute(bool priorActiveUI,bool activeWork,unsigned owner,unsigned incumbent,unsigned team,unsigned remaining) {
    if(owner!=1||incumbent!=team||!remaining)return priorActiveUI||activeWork?RefuseStale:StockInactive;
    return AppendActive;
}
struct DisplayTerm {unsigned current=0,added=0,total=0;bool valid=false;};
constexpr DisplayTerm DisplayedTerm(unsigned remaining,unsigned nativeShown) {
    if(!remaining||remaining>Slots)return {};
    if(remaining==Slots)return nativeShown==1?DisplayTerm{Slots,0,Slots,true}:DisplayTerm{};
    if(!nativeShown||nativeShown>Slots-remaining)return {};
    return {remaining,nativeShown,remaining+nativeShown,true};
}
struct TablePreviewCell {unsigned value=0;bool valid=false;bool isOld=false;};
constexpr unsigned PreviewAdded(const Deal& old,unsigned selected) {
    if(!OldValid(old)||old.remaining==Slots||!selected||selected>Slots-old.remaining)return 0;
    return selected;
}
constexpr unsigned PreviewCount(const Deal& old,unsigned selected) {
    return OldValid(old)?old.remaining+PreviewAdded(old,selected):0;
}
constexpr TablePreviewCell PreviewCell(const Deal& old,unsigned selected,const unsigned* newBase,const unsigned* newBonus,unsigned row,unsigned column) {
    const unsigned count=PreviewCount(old,selected);
    if(!count||row>2||column>=count||!newBase||!newBonus)return {};
    const bool prior=column<old.remaining;
    const unsigned slot=prior?old.term-old.remaining+column:column-old.remaining;
    const unsigned base=prior?old.base[slot]:newBase[slot],bonus=prior?old.guarantee[slot]:newBonus[slot];
    if(!Width(base,bonus))return {};
    return {row==0?bonus:(row==1?base:base+bonus),true,prior};
}
constexpr bool AllowedTerm(unsigned term,unsigned maximum) {return maximum>=1&&maximum<=Slots&&term>=1&&term<=maximum;}
constexpr bool Same(const Deal&a,const Deal&b) {
    if(a.term!=b.term||a.remaining!=b.remaining||a.current!=b.current||a.total!=b.total||a.bonus!=b.bonus)return false;
    for(unsigned i=0;i<Slots;++i)if(a.base[i]!=b.base[i]||a.guarantee[i]!=b.guarantee[i])return false;
    return true;
}
}
