#include "../Source/LeagueRecordPanelText.h"
#include <cassert>
#include <cstdio>
#include <cstring>
extern void OtherTUArm(bool);
using namespace LeagueRecordHistory::PanelText;
int main(){
    auto* raw=static_cast<unsigned char*>(VirtualAlloc(nullptr,0x92000,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE));assert(raw);
    auto b=reinterpret_cast<std::uintptr_t>(raw);*reinterpret_cast<unsigned*>(raw)=0x487;*reinterpret_cast<unsigned*>(raw+8)=0x271;*reinterpret_cast<std::uintptr_t*>(raw+12)=b+Table;
    std::memcpy(raw+FirstVm,FirstSig,sizeof FirstSig);std::memcpy(raw+LastVm,LastSig,sizeof LastSig);std::memcpy(raw+LastSetter,SetterSig,sizeof SetterSig);
    auto* first=reinterpret_cast<NativeText*>(raw+First);auto* last=reinterpret_cast<NativeText*>(raw+Last);
    std::memcpy(raw+FirstText,"No",3);std::memcpy(raw+LastText,"PLAYERS",8);
    *first={1,2,reinterpret_cast<char*>(raw+FirstText)};*last={1,7,reinterpret_cast<char*>(raw+LastText)};
    char text[32]{};NativeText dst{1,31,text};unsigned cases=0;
    assert(!Replacement(&dst,first,Caller));++cases;
    OtherTUArm(true);assert(!Replacement(&dst,first,Caller+1));assert(!Replacement(&dst,last,Caller));cases+=2;
    auto s=Replacement(&dst,first,Caller);assert(s&&!std::strcmp(s,"Historical"));s=Replacement(&dst,last,Caller);assert(s&&!std::strcmp(s,"RECORD"));assert(!Replacement(&dst,last,Caller));cases+=3;
    OtherTUArm(true);dst.length=2;assert(!Replacement(&dst,first,Caller));dst.length=31;assert(!Replacement(&dst,last,Caller));cases+=2;
    OtherTUArm(true);dst.length=31;assert(Replacement(&dst,first,Caller));OtherTUArm(false);assert(!Replacement(&dst,last,Caller));cases+=2;
    OtherTUArm(true);first->type=2;assert(!Replacement(&dst,first,Caller));first->type=1;first->length=3;assert(!Replacement(&dst,first,Caller));first->length=2;cases+=2;
    OtherTUArm(true);for(unsigned n=0;n<sizeof FirstSig;++n){raw[FirstVm+n]^=1;assert(!Replacement(&dst,first,Caller));raw[FirstVm+n]^=1;++cases;}
    for(unsigned n=0;n<sizeof LastSig;++n){raw[LastVm+n]^=1;assert(!Replacement(&dst,first,Caller));raw[LastVm+n]^=1;++cases;}
    for(unsigned n=0;n<sizeof SetterSig;++n){raw[LastSetter+n]^=1;assert(!Replacement(&dst,first,Caller));raw[LastSetter+n]^=1;++cases;}
    *reinterpret_cast<std::uintptr_t*>(raw+12)=b+Table+1;assert(!Replacement(&dst,first,Caller));*reinterpret_cast<std::uintptr_t*>(raw+12)=b+Table;++cases;
    raw[FirstText]='n';assert(!Replacement(&dst,first,Caller));raw[FirstText]='N';++cases;
    assert(Replacement(&dst,first,Caller));assert(Replacement(&dst,last,Caller));cases+=2;
    // Never mutate any native descriptor or string. Actual copy belongs to the one existing hook.
    assert(!std::strcmp(first->text,"No")&&!std::strcmp(last->text,"PLAYERS"));assert(text[0]==0);cases+=3;
    VirtualFree(raw,0,MEM_RELEASE);std::printf("PASS %u exact-scene one-shot historic panel tests including cross-TU latch\n",cases);
}
