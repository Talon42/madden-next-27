#include "../Source/ExtensionScene.h"
#include <cassert>
#include <cstdio>
#include <initializer_list>
using namespace ManualExtensionScene;
int main(){
    unsigned phases=0,positive=0;
    for(unsigned season=0;season<32;++season)for(unsigned phase=0;phase<256;++phase)for(unsigned week=0;week<32;++week){
        bool expect=false;
        if(season<30){
            for(unsigned p:{0u,1u,2u})if(phase==0&&week==p)expect=true;
            for(unsigned p=0;p<18;++p)if(phase==25&&week==p)expect=true;
            const unsigned special[][2]={{200,0},{50,18},{75,19},{100,20},{125,21}};
            for(auto& s:special)if(phase==s[0]&&week==s[1])expect=true;
        }
        assert(ActiveTeamPhase(season,phase,week)==expect);
        if(expect)++positive;
        ++phases;
    }
    assert(positive==780);
    assert(!ActiveTeamPhase(0,150,22)&&!ActiveTeamPhase(0,175,22)&&!ActiveTeamPhase(30,200,0));
    assert(!ActiveTeamPhase(0xffffffffu,200,0)&&!ActiveTeamPhase(0,0xffffffffu,0)&&!ActiveTeamPhase(0,25,0xffffffffu));
    unsigned scopeCases=0;
    for(unsigned k=0;k<64;++k){
        SceneState s{};assert(!s.Visible()&&!s.Begin(12,1,true));
        const bool stockPresent=k&1,validIdentity=k&2,validPhase=k&4,validOrigin=k&8,validQuote=k&16,exactGroup=k&32;
        if(validOrigin&&validQuote)s.Arm();
        const bool expectedBegin=validOrigin&&validQuote&&exactGroup&&validIdentity&&validPhase;
        assert(s.Begin(exactGroup?12:3,exactGroup?1:26,validIdentity&&validPhase)==expectedBegin);
        assert(!s.Visible());
        const bool expected=expectedBegin&&stockPresent;
        assert(s.Finish(stockPresent)==expected&&s.Visible()==expected);
        auto slider=s;assert(slider.Visible()==expected);
        assert(!slider.Begin(3,26,true)&&slider.Visible()==expected);
        const bool retry=expected||(validOrigin&&validQuote&&!exactGroup); // unrelated loader does not consume armed quote.
        assert(slider.Begin(12,1,true)==retry);
        if(retry){assert(!slider.Visible()&&!slider.Finish(false));}
        assert(!slider.Visible());
        slider.Reset();assert(!slider.Visible());
        ++scopeCases;
    }
    unsigned textTests=0;
    constexpr std::uintptr_t base=0x10000000u;
    TextScope cap{CaptionCaller,base,base,base+DescriptorTable,base+CaptionDescriptor,base+CaptionText,1,8,9,0,0,2026,true,true};
    TextScope hdr{HeaderCaller,base,base,base+DescriptorTable,base+HeaderDescriptor,base+HeaderText,1,7,6,1,1,2026,true,true};
    for(unsigned mask=0;mask<4096;++mask){
        auto c=cap,h=hdr;
        if(mask&1){c.visible=false;h.visible=false;}
        if(mask&2){c.caller=0;h.caller=0;}
        if(mask&4){c.observed=base+1;h.observed=base+1;}
        if(mask&8){c.table++;h.table++;}
        if(mask&16){c.descriptor++;h.descriptor++;}
        if(mask&32){c.text++;h.text++;}
        if(mask&64){c.type++;h.type++;}
        if(mask&128){c.length++;h.length++;}
        if(mask&256){c.capacity=8;h.capacity=4;}
        if(mask&512){c.exactText=false;h.exactText=false;}
        if(mask&1024)h.argc=2026;
        if(mask&2048)h.ordinal=8;
        assert(CaptionAllowed(c)==((mask&1023)==0));
        assert(HeaderAllowed(h)==(mask==0));
        ++textTests;
    }
    for(unsigned year=2026;year<=2055;++year)for(unsigned ordinal=1;ordinal<=7;++ordinal){
        auto h=hdr;h.year=year;h.ordinal=ordinal;
        assert(HeaderAllowed(h)&&CalendarYear(h)==year+ordinal-1);
        ++textTests;
    }
    hdr.year=2056;assert(!HeaderAllowed(hdr));hdr.year=2025;assert(!HeaderAllowed(hdr));
    cap.capacity=1025;assert(!CaptionAllowed(cap));
    std::printf("PASS %u exact native label/header scope cases; local year only, reject argc2026, untouched foreign/FA/re-sign and bounds.\n",textTests);
    unsigned globalCases=0;
    for(unsigned g=0;g<24;++g)for(unsigned s=0;s<60;++s){
        const unsigned slot=SceneSlot(g,s);
        const bool known=(g==3&&(s==22||s==26))||(g==4&&s==20)||(g==7&&s==9)||(g==12&&(s==3||s==1||s==43));
        assert((slot<7)==known);++globalCases;
    }
    for(auto screen:{ContractScreen::Info,ContractScreen::Offer,ContractScreen::RFA}){
        const auto g=Geometry(screen);
        TextScope h{HeaderCaller,base,base,base+g.table,base+g.desc,base+g.text,1,7,7,1,1,2026,true,true};
        for(unsigned mask=0;mask<4096;++mask){
            auto q=h;
            if(mask&1)q.visible=false;if(mask&2)q.caller=0;if(mask&4)q.observed++;
            if(mask&8)q.table++;if(mask&16)q.descriptor++;if(mask&32)q.text++;
            if(mask&64)q.type++;if(mask&128)q.length++;if(mask&256)q.capacity=4;
            if(mask&512)q.exactText=false;if(mask&1024)q.argc=2026;if(mask&2048)q.ordinal=8;
            assert(GlobalHeaderAllowed(q,screen)==(mask==0));++globalCases;
        }
    }
    for(unsigned y=0;y<32;++y)for(unsigned p=0;p<256;++p)for(unsigned w=0;w<32;++w){
        const unsigned expect=y<30&&(ActiveTeamPhase(y,p,w)||(p==150&&w==22))?2026+y:0;
        assert(EffectiveYear(y,p,w,9,2)==expect);
        const unsigned next=y<30&&p==175&&w==22?2027+y:expect;
        assert(EffectiveYear(y,p,w,15,2)==next);
        assert(!EffectiveYear(y,p,w,15,1));++globalCases;
    }
    for(unsigned year=2026;year<=2056;++year)for(unsigned n=0;n<=8;++n)for(unsigned r=0;r<=8;++r)for(unsigned ord=0;ord<=8;++ord){
        const unsigned expect=n&&n<=7&&r&&r<=n&&ord&&ord<=n?year-(n-r):0;
        assert(InfoStart(year,n,r,ord)==expect);++globalCases;
    }
    assert(EffectiveYear(3,175,22,14,2)==0&&EffectiveYear(3,175,22,15,2)==2030&&EffectiveYear(3,175,22,22,2)==2030&&EffectiveYear(3,175,22,23,2)==0);
    assert(InfoStart(2026,5,2,1)==2023&&InfoStart(2030,5,2,1)==2027&&InfoStart(2030,5,0,1)==0);
    assert(OfferStart(2026,true,true,5,true)==2026&&OfferStart(2026,true,false,5,true)==2031);
    assert(OfferStart(2030,false,false,0,false)==2030&&OfferStart(2026,true,false,7,false)==0);
    std::printf("PASS %u global exact scene/phase/calendar/contract-slot cases; no generic Year format replacement.\n",globalCases);
    std::printf("PASS %u phase/week/year states (%u positive), %u stock-scene NULL/origin/owner/phase/quote/group/lifecycle combinations. No scene allocation or data writes.\n",phases,positive,scopeCases);
}

