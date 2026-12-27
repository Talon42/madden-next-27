#include <windows.h>
#include <cassert>
#include <cstdio>
#include <initializer_list>
#include "../Source/StableFeelingsNative.h"
using namespace StableFeelings;
static unsigned calls=0, seenStream=0, seenCount=0, wanted=0;
static unsigned __cdecl NativeMock(unsigned stream,unsigned count){
    ++calls;seenStream=stream;seenCount=count;return wanted;
}
static unsigned Run(unsigned branch,unsigned id,unsigned team,unsigned ovr,unsigned morale,unsigned count,unsigned stream){
    unsigned out=0, actualId=0, esp0=0, esp1=0;
    unsigned rva=ReturnRva[branch];
    __asm {
        mov eax,offset returned
        sub eax,rva
        mov imageBase,eax
        mov esp0,esp
        sub esp,70h
        mov ecx,branch
        xor edx,edx
        cmp ecx,2
        jne ordinaryframe
        mov edx,18h
ordinaryframe:
        mov eax,team
        mov [esp+edx+14h],eax
        mov eax,morale
        mov [esp+edx+18h],eax
        mov eax,ovr
        mov [esp+edx+1ch],eax
        mov esi,id
        push count
        push stream
        call PhraseDraw
returned:
        lea esp,[esp+78h]
        mov out,eax
        mov actualId,esi
        mov esp1,esp
    }
    assert(esp0==esp1 && actualId==id);
    return out;
}
int main(){
    originalRng=reinterpret_cast<void*>(&NativeMock);
    assert(RatingBin(59)==5&&RatingBin(60)==4&&RatingBin(69)==4&&RatingBin(70)==3&&RatingBin(75)==3&&RatingBin(76)==2&&RatingBin(81)==2&&RatingBin(82)==1&&RatingBin(89)==1&&RatingBin(90)==0);
    assert(MoraleBin(24)==4&&MoraleBin(25)==3&&MoraleBin(49)==3&&MoraleBin(50)==2&&MoraleBin(69)==2&&MoraleBin(70)==1&&MoraleBin(84)==1&&MoraleBin(85)==0);
    unsigned cases=0;
    for(unsigned b=0;b<3;b++)for(unsigned id:{1u,2u,1234u,32766u})for(unsigned team:{0u,31u,1009u})
      for(unsigned ovr:{0u,59u,60u,69u,70u,75u,76u,81u,82u,89u,90u,99u})
      for(unsigned m:{0u,24u,25u,49u,50u,69u,70u,84u,85u,100u})
      for(unsigned count=1;count<=9;count++){
        if(b<2&&count!=5)continue;
        unsigned expected=Pick(0,0,count,id,b,team,ovr,m);
        for(wanted=0;wanted<count;wanted++){
            unsigned before=calls;
            assert(Run(b,id,team,ovr,m,count,0)==expected);
            assert(calls==before+1&&seenStream==0&&seenCount==count);
            ++cases;
        }
      }
    wanted=3; assert(Run(0,0x7fff,5,80,80,5,0)==3);
    assert(Run(2,17,5,101,80,4,0)==3);
    assert(Run(2,17,5,80,101,4,0)==3);
    assert(Run(2,17,5,80,80,10,0)==3);
    assert(Run(0,17,5,80,80,5,1)==3);
    assert(Run(1,17,5,80,80,6,0)==3);
    assert(Pick(0,0,0,17,2,5,80,80)==0);
    assert(Pick(6,0,5,17,1,5,80,80)==6);
    assert(Pick(3,0,5,17,3,5,80,80)==3);
    assert(Pick(1,0,4,17,2,5,76,70)==Pick(2,0,4,17,2,5,81,84));
    unsigned diversity=0;
    for(unsigned id=1;id<100;id++)diversity|=1u<<Pick(0,0,5,id,0,5,80,80);
    assert(diversity==31);
    std::printf("PASS actual x86 wrapper replay: %u paired real RNG arguments and stable phrase selections; native call exactly once; frame/ESP/ESI preserved; bucket boundaries/invalid cases/identity diversity PASS\n",cases);
}
