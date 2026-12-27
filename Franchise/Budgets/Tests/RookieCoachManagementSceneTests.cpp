#include "../Source/RookieCoachManagementScene.h"
#include <cassert>
#include <fstream>
#include <iostream>
#include <iterator>
#include <vector>
#include <cstring>
using namespace RookieCoachManagementScene;
int main(){
    std::vector<unsigned char> orig(Size);
    auto* p=orig.data();
    W(p,0,1723); W(p,4,48); W(p,48,0x2c904);
    W(p,ChildDescriptor,0x4ebe4); W(p,ChildDescriptor+4,8); W(p,ChildDescriptor+8,Children);
    W(p,48+20*Fill,0x56940); W(p,48+20*Removed,0x663f0);
    W(p,FillY,0x43840000); W(p,RemovedY,0x43700000);
    for(unsigned i=0;i<8;++i){W(p,Children+8*i,0xffffffff); W(p,Children+8*i+4,ChildIds[i]);}
    std::memcpy(p+RemovedCallback,CallbackPrefix,sizeof CallbackPrefix);
    std::memcpy(p+Callsite,Caller,sizeof Caller);
    std::memcpy(p+0xc050f,HiddenWrite,sizeof HiddenWrite);
    assert(orig.size()==Size);
    assert(Route(16,21)&&Route(15,25));
    for(unsigned g=0;g<32;++g)for(unsigned s=0;s<64;++s)
        if(!((g==16&&s==21)||(g==15&&s==25)))assert(!Route(g,s));
    auto b=orig;assert(Patch(b.data(),b.size()));
    assert(U(b.data(),ChildDescriptor+4)==8&&U(b.data(),ChildDescriptor+8)==Children);
    for(unsigned i=0;i<8;++i){assert(U(b.data(),Children+i*8)==0xffffffff);assert(U(b.data(),Children+i*8+4)==ChildIds[i]);}
    assert(U(b.data(),FillY)==U(orig.data(),RemovedY));
    assert(U(b.data(),RemovedY)==0xc5000000); float hiddenY=0; std::memcpy(&hiddenY,b.data()+RemovedY,4);assert(hiddenY==-2048.0f);
    assert(b[RemovedCallback]==0x44);
    size_t differences=0;for(size_t i=0;i<b.size();++i)if(b[i]!=orig[i]){assert(i==RemovedCallback || (i>=RemovedY&&i<RemovedY+4) || (i>=FillY&&i<FillY+4));++differences;}
    assert(differences>=3&&differences<=9);
    auto before=b;assert(!Patch(b.data(),b.size())&&b==before);
    for(auto at:{ChildDescriptor+4,Children+12,FillY,RemovedY,RemovedCallback,Callsite,std::size_t(0xc050f)}){
        b=orig;b[at]^=1;before=b;assert(!Patch(b.data(),b.size())&&b==before);
    }
    assert(!Patch(orig.data(),orig.size()-1));
    std::cout<<"PASS both exact Management routes; all 1723 object records and 8 active child IDs byte-identical; all descriptors intact; only two parent Y positions and prior no-op callback changed; corrupt/short fixture rejected\n";
}