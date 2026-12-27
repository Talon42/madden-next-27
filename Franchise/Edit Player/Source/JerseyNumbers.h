#pragma once
#include <array>
#include <cstdint>
#include "JerseyWeights.h"
namespace JerseyNumbers {
constexpr unsigned Unset=127, Invalid=~0u, Count=100;
constexpr unsigned Group(unsigned p){
    constexpr unsigned map[]={0,1,1,2,3,4,4,4,4,4,5,5,6,7,7,7,8,8,8,9,10};
    return p<21?map[p]:Invalid;
}
constexpr bool Legal(unsigned p,unsigned n){
    if(n>=Count)return false;
    switch(Group(p)){
        case 0:return n<=19;
        case 1:case 2:case 3:return n<=49||(n>=80&&n<=89);
        case 4:return n>=50&&n<=79;
        case 5:case 7:return n<=59||n>=90;
        case 6:return (n>=50&&n<=79)||n>=90;
        case 8:return n<=49;
        case 9:case 10:return n<=49||n>=90;
        default:return false;
    }
}
using Mask=std::array<unsigned char,13>;
constexpr bool Occupied(const Mask& m,unsigned n){return n>=Count||(m[n/8]&(1u<<(n%8)))!=0;}
constexpr void Set(Mask& m,unsigned n){if(n<Count)m[n/8]|=static_cast<unsigned char>(1u<<(n%8));}
constexpr void Clear(Mask& m,unsigned n){if(n<Count)m[n/8]&=static_cast<unsigned char>(~(1u<<(n%8)));}
constexpr unsigned AvailableWeight(unsigned p,const Mask& m){
    if(Group(p)==Invalid)return 0;
    unsigned sum=0;for(unsigned n=0;n<Count;++n)if(Legal(p,n)&&!Occupied(m,n))sum+=Weights[Group(p)][n];return sum;
}
constexpr unsigned Choose(unsigned p,const Mask& m,unsigned draw){
    if(Group(p)==Invalid)return Invalid;
    for(unsigned n=0;n<Count;++n)if(Legal(p,n)&&!Occupied(m,n)){
        const auto w=Weights[Group(p)][n];if(draw<w)return n;draw-=w;
    }
    return Invalid;
}
constexpr bool PreservePreferred(unsigned n,const Mask& m){return n<Count&&!Occupied(m,n);}
constexpr bool LegalChange(unsigned beforePos,unsigned beforeNum,unsigned afterPos,unsigned afterNum){
    return afterPos<21&&((beforePos==afterPos&&beforeNum==afterNum)||Legal(afterPos,afterNum));
}
struct List { std::array<unsigned char,Count> numbers{};unsigned count=0,selected=0; };
constexpr List MakeList(unsigned pos,unsigned currentPos,unsigned currentNumber,const Mask& used){
    List l{};for(unsigned n=0;n<Count;++n){
        const bool self=n==currentNumber;
        if((Legal(pos,n)||(self&&pos==currentPos))&&(!Occupied(used,n)||self)){
            if(self)l.selected=l.count;
            l.numbers[l.count++]=static_cast<unsigned char>(n);
        }
    }return l;
}
}
