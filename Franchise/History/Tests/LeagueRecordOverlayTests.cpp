#include "../Source/LeagueRecordOverlay.h"
#include <cstdarg>
#include <cassert>
#include <cstdio>
using namespace LeagueRecordHistory;using namespace LeagueRecordHistory::Display;
namespace {
int rc=132,year=0,mode=2,anchor=1; NativeRec fixture{};
int __cdecl TestQuery(int,const char* sql,...){va_list ap;va_start(ap,sql);auto* dst=va_arg(ap,int*);if(std::strstr(sql,"'NIOM'"))*dst=mode;else if(std::strstr(sql,"'IAES'"))*dst=year;else if(std::strstr(sql,"'HHCS'"))*dst=anchor;else{va_end(ap);return 1;}va_end(ap);return 0;}
int __cdecl TestRead(int,NativeRec* out){*out=fixture;return rc;}
void Setup(unsigned c,unsigned s){*reinterpret_cast<unsigned*>(image+CategoryGlobal)=c;*reinterpret_cast<unsigned*>(image+ScopeGlobal)=s;}
}
int main(){
  image=static_cast<unsigned char*>(VirtualAlloc(nullptr,0x4d0000,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE));assert(image);
  query=&TestQuery;gameRead=seasonRead=&TestRead;
  unsigned cases=0;
  for(int m=0;m<2;++m)for(int c=0;c<6;++c){Setup(c,m);for(int ix=0;ix<Counts[c];++ix){const auto*row=Lookup(static_cast<Scope>(m),Offsets[c]+ix);assert(row);
    rc=132;assert(Winner(ix)==row&&Identity(ix,12)==12);cases+=2;
    fixture={row->scaledValue,1,2,0,0};rc=0;assert(Winner(ix)==row);fixture.value++;assert(!Winner(ix)&&Identity(ix,12)==12);cases+=3;
    fixture.value=row->scaledValue;fixture.tgid=32;assert(!Winner(ix));fixture.tgid=2;fixture.pgid=32767;assert(!Winner(ix));fixture.pgid=1;fixture.year=-1;assert(!Winner(ix));fixture.year=0;cases+=3;
    if(m==1){fixture.week=31;assert(!Winner(ix));fixture.week=0;++cases;}
    rc=23;assert(!Winner(ix));rc=132;mode=1;assert(!Winner(ix));mode=2;year=30;assert(!Winner(ix));year=0;anchor=0;assert(!Winner(ix));anchor=1;cases+=4;
    assert(!Winner(Counts[c]));++cases;
  }}
  Setup(6,0);assert(!Winner(0));Setup(0,2);assert(!Winner(0));cases+=2;
  // Five real descriptors, validated pointer identity and non-overlap. Stock output is overwritten atomically only if ALL fit.
  Setup(0,0);rc=132;char text[5][32];NativeText desc[5];std::uintptr_t args[6]{},entry[10]{};args[0]=0;
  for(int i=0;i<5;++i){std::strcpy(text[i],"stock");desc[i]={1,32,text[i]};args[i+1]=reinterpret_cast<std::uintptr_t>(&desc[i]);}
  entry[0]=reinterpret_cast<std::uintptr_t>(image+RowSite+5);entry[1]=reinterpret_cast<std::uintptr_t>(text[0]);entry[2]=reinterpret_cast<std::uintptr_t>(text[1]);entry[3]=reinterpret_cast<std::uintptr_t>(text[4]);entry[9]=reinterpret_cast<std::uintptr_t>(args);
  Frame f{};f.esp=reinterpret_cast<std::uintptr_t>(entry)-4;f.ebx=reinterpret_cast<std::uintptr_t>(text[2]);f.edi=reinterpret_cast<std::uintptr_t>(text[3]);f.eax=0;
  Render(&f);assert(!std::strcmp(text[0],"5477")&&!std::strcmp(text[1],"Peyton Manning")&&!std::strcmp(text[2],"Denver Broncos")&&!std::strcmp(text[3],"2013")&&!std::strcmp(text[4],"N/A"));cases+=5;
  auto reset=[&](){for(int i=0;i<5;++i)std::strcpy(text[i],"stock");};auto unchanged=[&](){for(int i=0;i<5;++i)assert(!std::strcmp(text[i],"stock"));assert(!RenderedHistory(0,-1,false));};
  for(int i=0;i<5;++i){reset();desc[i].length=1;Render(&f);unchanged();desc[i].length=32;reset();desc[i].type=2;Render(&f);unchanged();desc[i].type=1;cases+=2;}
  reset();args[0]=1;Render(&f);unchanged();args[0]=0;reset();entry[0]++;Render(&f);unchanged();entry[0]--;reset();entry[1]=reinterpret_cast<std::uintptr_t>(text[2]);Render(&f);unchanged();entry[1]=reinterpret_cast<std::uintptr_t>(text[0]);cases+=3;
  // Malformed overlap (player and team are same actual native descriptor buffer).
  reset();desc[2].text=text[1];f.ebx=reinterpret_cast<std::uintptr_t>(text[1]);Render(&f);unchanged();desc[2].text=text[2];f.ebx=reinterpret_cast<std::uintptr_t>(text[2]);++cases;
  // Native winner receives only the modern year; all other native row text remains untouched.
  rc=0;fixture={5478,1,2,0,0};reset();Render(&f);assert(!std::strcmp(text[3],"2026"));for(int i=0;i<5;++i)if(i!=3)assert(!std::strcmp(text[i],"stock"));assert(Identity(0,2)==2&&PlayerIdentity(0,1)==1&&PanelText::token.step==0);cases+=7;
  year=29;fixture.year=29;reset();Render(&f);assert(!std::strcmp(text[3],"2055"));fixture.year=30;reset();Render(&f);unchanged();fixture.year=29;desc[3].length=4;reset();Render(&f);unchanged();desc[3].length=32;cases+=3;
  // Historical row successfully displayed: top record must match exact selected row and native identity.
  year=0;fixture={5477,1,2,0,0};reset();Render(&f);assert(!std::strcmp(text[1],"Peyton Manning"));assert(Identity(0,2)==-1&&PlayerIdentity(0,1)==-1&&PanelText::token.step==1);cases+=4;
  fixture.pgid=3;assert(Identity(0,2)==2&&PlayerIdentity(0,3)==3&&PanelText::token.step==0);fixture.pgid=1;assert(Identity(0,2)==2);cases+=4;
  reset();Render(&f);assert(Identity(0,2)==-1);desc[0].length=1;reset();Render(&f);assert(!std::strcmp(text[0],"stock")&&!std::strcmp(text[3],"2026")&&Identity(0,2)==2&&PlayerIdentity(0,1)==1);desc[0].length=32;cases+=5;
  reset();Render(&f);assert(Identity(0,2)==-1);assert(!Winner(7)&&Identity(0,2)==-1);cases+=2;Setup(1,0);assert(!RenderedHistory(0,2,false));Setup(0,0);assert(!RenderedHistory(0,2,false));cases+=3;
  reset();Render(&f);assert(Identity(0,2)==-1);year=1;assert(!RenderedHistory(0,2,false));year=0;assert(!RenderedHistory(0,2,false));cases+=3;
  reset();Render(&f);assert(Identity(0,2)==-1);mode=1;assert(!RenderedHistory(0,2,false));mode=2;assert(!RenderedHistory(0,2,false));cases+=3;
  reset();Render(&f);assert(Identity(0,2)==-1);rc=132;assert(!RenderedHistory(0,-1,false));rc=0;assert(!RenderedHistory(0,2,false));cases+=3;
  VirtualFree(image,0,MEM_RELEASE);image=nullptr;std::printf("PASS %u league UI native-mock identity and guarded row cases\n",cases);
}


