#pragma once
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
namespace TeamRecordOverlay {
enum class Scope:int { Game=0,Season=1 };
enum class ReadStatus:int { Valid=0,Missing=132,Failed=-1 };
enum class Choice { Stock,NativeCalendar,Historical };
struct Row { int toid; Scope scope; int tsix,value,year; const char* week; const char* opponent; };
struct Native { ReadStatus status; int value,year; };
struct Labels { char value[12]{},week[17]{},year[12]{},opponent[17]{}; };
inline bool Printable(const char* s,std::size_t limit){
    if(!s)return false;
    const auto n=std::strlen(s);
    if(n>limit)return false;
    for(size_t i=0;i<n;++i)if(static_cast<unsigned char>(s[i])<32||static_cast<unsigned char>(s[i])>126)return false;
    return true;
}
inline bool Valid(const Row& r){
    return r.toid>=1&&r.toid<=32&&r.tsix>=0&&r.tsix<16&&r.year>=1966&&r.year<=2025&&
        (r.scope==Scope::Season||r.scope==Scope::Game)&&Printable(r.week,16)&&Printable(r.opponent,16);
}
// Caller has independently verified franchise/identity, record query success,
// and immutable baseline source coverage. Missing row is not a zero statistic.
inline Choice Select(const Row* historical,Scope scope,int tsix,const Native& native,Labels& out){
    if(tsix<0||tsix>=16||(scope!=Scope::Game&&scope!=Scope::Season))return Choice::Stock;
    if(native.status!=ReadStatus::Valid&&native.status!=ReadStatus::Missing)return Choice::Stock;
    if(native.status==ReadStatus::Valid&&(native.year<0||native.year>29))return Choice::Stock;
    const bool use=historical&&Valid(*historical)&&historical->scope==scope&&historical->tsix==tsix&&
        (native.status==ReadStatus::Missing||(tsix<8?historical->value>=native.value:historical->value<=native.value));
    if(use){
        std::snprintf(out.value,sizeof out.value,"%d",historical->value);
        std::snprintf(out.year,sizeof out.year,"%d",historical->year);
        std::snprintf(out.week,sizeof out.week,"%s",scope==Scope::Game&&historical->week[0]&&std::strcmp(historical->week,"?")?historical->week:"---");
        std::snprintf(out.opponent,sizeof out.opponent,"%s",scope==Scope::Game&&historical->opponent[0]&&std::strcmp(historical->opponent,"?")?historical->opponent:"---");
        return Choice::Historical;
    }
    if(native.status==ReadStatus::Valid){
        std::snprintf(out.year,sizeof out.year,"%d",2026+native.year);
        return Choice::NativeCalendar;
    }
    return Choice::Stock;
}
}
