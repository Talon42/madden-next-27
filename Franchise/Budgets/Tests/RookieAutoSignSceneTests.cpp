#include "../Source/RookieAutoSignScene.h"
#include <cassert>
#include <fstream>
#include <iostream>
#include <iterator>
#include <vector>
#include <algorithm>
using namespace RookieAutoSignScene;
using Buffer=std::vector<unsigned char>;
// Minimal symbolic VM with exact native stack effects from the
// 6E4A32 dispatch table (0x10/1A/1B/36/3F/40/41/42/43/44/6A/6F/70/0B).
// Native calls and modal completion are modeled, not executed. Both scene
// methods must preserve caller return IP and exact scene-pointer argument.
struct Execution {
    const Buffer& b;std::size_t pc;std::vector<std::uint32_t> st;
    unsigned modalCount=0,signCount=0,predCount=0,cancelCount=0,refreshCount=0,rebuildCount=0;
    std::uint32_t firstResult=1,secondResult=1,predicate=1,scene=0x12345678,ret=0x76543210;
    bool done=false,warningTitle=false,confirmationTitle=false;
    std::uint32_t pop(){assert(!st.empty());auto x=st.back();st.pop_back();return x;}
    std::size_t index(std::int32_t i)const{
        auto p=static_cast<std::intptr_t>(st.size())+i-1;
        assert(p>=0&&p<static_cast<std::intptr_t>(st.size()));return p;
    }
    std::uint32_t imm(){auto v=Read32(b.data()+pc);pc+=4;return v;}
    void run(){
        for(unsigned i=0;i<300&&!done;++i){
            assert(pc<b.size());const auto op=b[pc++];
            switch(op){
            case 0x10:st.push_back(imm());break;
            case 0x1a:{auto at=index(static_cast<std::int32_t>(st.back()));st.back()=st[at];break;}
            case 0x1b:{auto at=index(static_cast<std::int32_t>(st.back()));auto v=st[st.size()-2];st[at]=v;pop();pop();break;}
            case 0x36:{auto v=pop();st.back()=st.back()==v;break;}
            case 0x3f:{auto d=static_cast<std::int32_t>(pop());if(!pop())pc+=d;break;}
            case 0x40:pc+=static_cast<std::int32_t>(pop());break;
            case 0x41:st.push_back(st.back());break;
            case 0x42:pop();break;
            case 0x43:{
                const auto target=imm();
                // 43 pushes the continuation, nested stock method returns
                // with the same argument slots; caller consumes the args.
                assert(st.back()==scene);
                if(target==0xcd0b6)++cancelCount;
                else if(target==0xcc489){assert(refreshCount==0);++rebuildCount;}
                else if(target==0xcc8c9){assert(rebuildCount==1);++refreshCount;}
                else assert(false);
                break;
            }
            case 0x44:assert(pop()==ret);done=true;break;
            case 0x6a:break;
            case 0x6f:st.back()|=0x80000000u;break;
            case 0x70:{
                const auto args=b[pc++];assert(args==8&&st.size()>=10);
                const auto p=st.size()-9;
                assert(st[p]==0x14000c);
                if(st[p+3]==(0x80000000u|272)){
                    confirmationTitle=true;assert(st[p+2]==2&&st[p+4]==(0x80000000u|267));
                    assert(st[p+5]==0&&st[p+6]==(0x80000000u|263)&&st[p+7]==(0x80000000u|264)&&st[p+8]==0);
                }else if(st[p+3]==(0x80000000u|255)){
                    warningTitle=true;assert(st[p+6]==(0x80000000u|260));
                    assert(st[p+7]==0&&st[p+8]==0);
                }
                st.resize(p);st.back()=modalCount++?secondResult:firstResult;break;
            }
            case 0x0b:{
                // 6E4D37 removes count and one slot; result is written
                // below native ID and remaining argument slots.
                const auto n=pop();assert(n<=1);const auto size=st.size();
                assert(size>=n+2);
                const auto id=st[size-n-1];const auto result=size-n-2;
                pop();
                if(id==0x80000017){assert(n==0);st[result]=predicate;++predCount;}
                else if(id==0x8000000f){assert(n==1);++signCount;}
                else assert(false);
                break;
            }
            default:assert(false);
            }
        }
        assert(done&&st.size()==3&&st[2]==scene);
    }
};
static std::size_t CheckPopup(const Buffer& b,std::size_t at,bool ask,bool two,bool fixed=false){
    auto literal=[&](std::uint32_t val){assert(b[at]==0x10&&Read32(b.data()+at+1)==val);at+=5;};
    auto text=[&](unsigned id){literal(id);assert(b[at++]==0x6f);};
    literal(0x14000c);literal(ask?0x160:0x240);literal(ask?2:1);
    text(ask?272:255);
    text(ask?267:256);if(two&&!ask)text(257);else literal(0);
    text(ask?263:260);if(ask)text(264);else literal(0);literal(0);
    if(fixed){while(at<0xcc7b7)assert(b[at++]==0x6a);assert(at==0xcc7b7);}
    assert(b[at++]==0x70&&b[at++]==8);return at;
}
int main(int argc,char** argv){
    assert(argc==2);std::ifstream f(argv[1],std::ios::binary);
    Buffer stock((std::istreambuf_iterator<char>(f)),{});assert(stock.size()==Size);
    Buffer changed=stock;changed.resize(PatchedSize);assert(Patch(changed.data(),changed.size()));
    assert(Target(changed.data(),Cut)==Cancel&&Target(changed.data(),Cpu)==Cancel);
    assert(Target(changed.data(),SignBranch)==Extra);
    assert(!std::memcmp(changed.data()+Cancel,stock.data()+Cancel,sizeof CancelBytes));
    assert(!std::memcmp(changed.data()+Normal,stock.data()+Normal,0x83));
    assert(CheckPopup(changed,Warning,false,false,true)==0xcc7b9);
    assert(CheckPopup(changed,Extra+1,true,false)==Extra+52);
    // Both nested stock functions take a single scene pointer. Their
    // exact original entry bytes and call boundaries remain unchanged.
    assert(!std::memcmp(changed.data()+0xcc489,stock.data()+0xcc489,0x131));
    assert(!std::memcmp(changed.data()+0xcc5ba,stock.data()+0xcc5ba,0x198));
    assert(!std::memcmp(changed.data()+0xcc8c9,stock.data()+0xcc8c9,0x160));
    // Original continuation, result store, both conditional branches and
    // Cancel callback remain exact: only old destructive compares differ.
    for(std::size_t i=0xcc7b9;i<Cancel;++i)
        if(!(i>=0xcc7c6&&i<0xcc7ca)&&!(i>=0xcc7ff&&i<0xcc803)&&
           !(i>=Cut&&i<Cut+6)&&!(i>=Cpu&&i<Cpu+6))assert(changed[i]==stock[i]);
    const auto confirmAt=Read32(changed.data()+ConfirmDesc+8);
    assert(!std::strcmp(reinterpret_cast<const char*>(changed.data()+confirmAt),Confirm));
    for(unsigned id:{272u,275u}){
        const auto d=0x9d920+id*12;
        assert(Read32(changed.data()+d+4)==12&&!std::strcmp(reinterpret_cast<const char*>(changed.data()+Read32(changed.data()+d+8)),"Sign Players"));
    }
    // Warning: exact stock entry and same logical result callback for every
    // reasonable native modal ordinal/dismiss; no destructive dispatch.
    for(auto result:{0u,1u,2u,3u,0xffffffffu}){
        Execution e{changed,0xcc752,{11,22,0x12345678,0x76543210}};
        e.firstResult=result;e.run();
        assert(e.modalCount==1&&e.cancelCount==1&&e.signCount==0&&e.warningTitle&&e.rebuildCount==0);
    }
    // Explicit Sign All starts after the existing method's 3 local slots
    // have been allocated. No/Escape never call native sign or refresh;
    // Yes + success/failure returns through same original scene context.
    for(auto result:{0u,1u,2u,3u,0xffffffffu})for(unsigned blocked:{0u,1u}){
        Execution e{changed,SignBranch,{11,22,0x12345678,0x76543210,44,55,66}};
        e.firstResult=result;e.predicate=blocked;e.run();
        assert(e.signCount==(result==1));
        assert(e.refreshCount==(result==1)&&e.rebuildCount==(result==1));
        assert(e.modalCount==(result==1&&blocked?2u:1u));
        assert(e.cancelCount==0&&e.confirmationTitle);
    }
    const auto patched=changed;assert(!RuntimeWarning(changed.data(),changed.size(),"cap","")&&changed==patched);
    auto write=[&](std::size_t off,std::uint32_t v){Write32(changed.data()+off,v);};
    auto ptr=[&](std::size_t off){return static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(changed.data()+off));};
    write(12,ptr(0x9d920));write(Desc1+8,ptr(Text1));write(Desc2+8,ptr(Text2));
    constexpr char cap[]="$13,540,000 CAP ROOM NEEDED TO SIGN DRAFT PICKS";
    constexpr char slots[]="1 ROSTER SLOT NEEDED TO SIGN DRAFT PICKS";
    for(unsigned mode=0;mode<3;++mode){
        assert(RuntimeWarning(changed.data(),changed.size(),mode==2?slots:cap,mode==1?slots:""));
        CheckPopup(changed,Warning,false,mode==1,true);
        CheckPopup(changed,ExtraWarning+1,false,mode==1);
        Execution e{changed,0xcc752,{11,22,0x12345678,0x76543210}};
        e.firstResult=1;e.run();assert(e.cancelCount==1&&e.warningTitle);
    }
    write(Desc1+8,0);const auto old=changed;
    assert(!RuntimeWarning(changed.data(),changed.size(),"bad","bad")&&changed==old);
    auto stale=stock;stale.resize(PatchedSize);stale[SignBranch]^=1;
    auto before=stale;assert(!Patch(stale.data(),stale.size())&&stale==before);
    std::cout<<"PASS native VM symbolic stack/return: 5 warning dismiss ordinals, 10 Sign All Yes/No/dismiss outcomes, cap/roster/both, exact stock popup continuation and Cancel, 3-local cleanup, selected-only action, scene-local Sign Players\n";
}
