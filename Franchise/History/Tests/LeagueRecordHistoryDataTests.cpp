#include "../Source/LeagueRecordHistoryData.h"
#include <cassert>
#include <cstring>
#include <cstdio>
int main(){using namespace LeagueRecordHistory;
  unsigned n=0;
  for(int m=0;m<2;++m)for(int ix=0;ix<32;++ix){auto s=static_cast<Scope>(m);const Row*r=Lookup(s,ix);assert(r&&r->scope==s&&r->psix==ix&&r->year>=1920&&r->year<=2025);assert(r->scaledValue>=0);assert(std::strlen(r->team)<=15&&std::strlen(r->player)<=19&&std::strlen(r->valueText)<=8&&std::strlen(r->week)<=4);
    for(int y=0;y<=29;++y){assert(HistoricalWins(r,Status(132),-1,-1,y));assert(!HistoricalWins(r,Status(23),0,0,y));assert(!HistoricalWins(r,Status(1),0,0,y));assert(HistoricalWins(r,Status(0),r->scaledValue,y,y));assert(HistoricalWins(r,Status(0),r->scaledValue-1,y,y));assert(!HistoricalWins(r,Status(0),r->scaledValue+1,y,y));assert(!HistoricalWins(r,Status(0),-1,y,y));assert(!HistoricalWins(r,Status(0),r->scaledValue,-1,y));assert(!HistoricalWins(r,Status(0),r->scaledValue,y+1,y));n+=9;}
    assert(!HistoricalWins(r,Status(132),0,0,-1)&&!HistoricalWins(r,Status(132),0,0,30));n+=2;
  }
  assert(!Lookup(Scope::Game,-1)&&!Lookup(Scope::Season,32)&&!Lookup(static_cast<Scope>(2),0));
  assert(!HistoricalWins(nullptr,Status(132),0,0,0));n+=4;
  assert(Lookup(Scope::Season,16)->scaledValue==325);assert(std::strcmp(Lookup(Scope::Season,16)->team,"Boston Yanks")==0);assert(std::strcmp(Lookup(Scope::Season,16)->valueText,"32.58")==0);
  assert(Lookup(Scope::Season,11)->scaledValue==84);assert(std::strcmp(Lookup(Scope::Game,4)->week,"WC")==0);n+=5;
  std::printf("PASS %u all-row comparator, metadata, tie, failure, and identity cases\n",n);
}
