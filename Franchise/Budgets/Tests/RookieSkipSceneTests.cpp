#include "../Source/RookieSkipScene.h"
#include <cassert>
#include <fstream>
#include <iostream>
#include <iterator>
#include <vector>
using namespace RookieSkipScene;
using Bytes=std::vector<unsigned char>;
struct VMTest {
    const Bytes& b;std::size_t pc=Gate;std::vector<unsigned> st{11,22,0x12345678,0x87654321,44,7,66};
    unsigned current=5,stopAt=7,scene=0x12345678,ret=0x87654321,gate=0,modalResult=1,modal=0,restore=0,step=0,refresh=0,finish=0;
    bool done=false,two=false,dynamic=false;
    unsigned imm(){auto v=Read32(b.data()+pc);pc+=4;return v;}
    int shortIndex(){std::int16_t v;std::memcpy(&v,b.data()+pc,2);pc+=2;return v;}
    unsigned pop(){assert(!st.empty());auto v=st.back();st.pop_back();return v;}
    unsigned idx(int offset)const{auto k=static_cast<int>(st.size())+offset;assert(k>=0&&k<static_cast<int>(st.size()));return k;}
    void run(){
        for(unsigned i=0;i<160&&!done;++i){
            if(pc==StockNext){assert(step==1&&modal==0&&restore==0&&st.size()==7&&st[2]==scene&&st[5]==stopAt);done=true;break;}
            assert(pc<b.size());const auto op=b[pc++];
            switch(op){
            case 0x10:st.push_back(imm());break;
            case 0x1a:{auto k=idx(static_cast<int>(st.back())-1);st.back()=st[k];break;}
            case 0x36:{auto v=pop();st.back()=st.back()==v;break;}
            case 0x3f:{auto d=static_cast<int>(pop());if(!pop())pc+=d;break;}
            case 0x40:pc+=static_cast<int>(pop());break;
            case 0x41:st.push_back(st.back());break;
            case 0x42:pop();break;
            case 0x43:{const auto dest=imm();assert(st.back()==scene);
                if(dest==0x4f0cd){assert(st[st.size()-2]==stopAt&&current==stopAt);++refresh;}
                else if(dest==0x4e905)++finish;else assert(false);break;}
            case 0x44:assert(pop()==ret);done=true;assert(st.size()==3&&st.back()==scene);break;
            case 0x55:{auto off=imm();auto at=idx(shortIndex());assert(st[at]==scene&&off==0xc8);st.push_back(current);break;}
            case 0x56:{auto off=imm();auto at=idx(shortIndex());assert(st[at]==scene&&off==0xc8);current=pop();break;}
            case 0x6a:break;
            case 0x6f:st.back()|=0x80000000u;break;
            case 0x70:{assert(b[pc++]==8);const auto p=st.size()-9;
                assert(st[p]==0x14000c&&st[p+2]==1&&st[p+3]==(0x80000000u|171));
                assert(st[p+4]==(0x80000000u|(dynamic?172u:159u))&&st[p+5]==(two?(0x80000000u|168u):0u));
                assert(st[p+6]==(0x80000000u|174)&&!st[p+7]&&!st[p+8]);
                assert(pc==ModalOp+2);st.resize(p);st.back()=modalResult;++modal;break;}
            case 0x0b:{const auto n=pop();assert(n<=1);const auto d=st.size()-n-1,result=d-1;const auto id=st[d];pop();
                if(id==0x80000013){assert(n==0);st[result]=gate;}
                else if(id==0x80000014){assert(n==0&&modal==1);++restore;st[result]=0;}
                else if(id==0x80000003){assert(n==1);++step;}
                else assert(false);break;}
            default:assert(false);
            }
        }
        assert(done);
        if(gate==1)assert(step==1&&current==5&&refresh==0&&finish==0);
        else assert(step==0&&modal==1&&restore==1&&current==stopAt&&refresh==1&&finish==1);
    }
};
int main(int argc,char** argv){
    assert(argc==2);std::ifstream f(argv[1],std::ios::binary);Bytes stock((std::istreambuf_iterator<char>(f)),{});assert(stock.size()==Size);
    Bytes b=stock;b.resize(PatchedSize);assert(Patch(b.data(),b.size()));
    for(std::size_t i=0;i<Size;++i)if(i<Gate||i>=Gate+6)assert(b[i]==stock[i]);
    VMTest proceed{b};proceed.gate=1;proceed.run();
    VMTest fallback{b};fallback.run();
    auto ptr=[&](std::size_t o){return static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(b.data()+o));};
    Write32(b.data()+12,ptr(Descriptors));Write32(b.data()+Desc1+8,ptr(OriginalText1));Write32(b.data()+Desc2+8,ptr(OriginalText2));
    for(unsigned mode=0;mode<3;++mode){
        assert(Warning(b.data(),b.size(),mode==2?"1 ROSTER SLOT NEEDED TO SIGN DRAFT PICKS":"$13,540,000 CAP ROOM NEEDED TO SIGN DRAFT PICKS",mode==1?"1 ROSTER SLOT NEEDED TO SIGN DRAFT PICKS":""));
        assert(Read32(b.data()+Desc1+8)==ptr(Text1)&&Read32(b.data()+Desc2+8)==ptr(Text2));
        for(unsigned ordinal:{0u,1u,2u,3u,0xffffffffu}){VMTest blocked{b};blocked.two=mode==1;blocked.dynamic=true;blocked.modalResult=ordinal;blocked.run();}
        assert(Restore(b.data(),b.size())&&Read32(b.data()+Desc1+8)==ptr(OriginalText1)&&Read32(b.data()+Desc2+8)==ptr(OriginalText2));
    }
    Write32(b.data()+Desc1+8,0);auto stale=b;assert(!Warning(b.data(),b.size(),"a","b")&&b==stale&&!Restore(b.data(),b.size()));
    auto bad=stock;bad.resize(PatchedSize);bad[Gate]^=1;auto original=bad;assert(!Patch(bad.data(),bad.size())&&bad==original);
    std::cout<<"PASS confirmed Skip All scene VM: native task exactly once when legal; blocked cap/roster/both never invokes task, all five dismiss ordinals, exact current task selection/refresh, exact caller return, descriptor restoration and stale rejection\n";
}
