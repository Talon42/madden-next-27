#pragma once
#include <cstdint>
#include <cstddef>
#include <cstring>
namespace ManualExtensionScene {
// Presentation-only state. A quote authorizes the attempt; only the
// successful non-null stock 12/1 load authorizes combined rows.
enum class Presentation : unsigned { Stock, Await, Attempt, Verified };
struct SceneState {
    Presentation state=Presentation::Stock;
    void Reset(){state=Presentation::Stock;}
    void Arm(){state=Presentation::Await;}
    bool Visible() const{return state==Presentation::Verified;}
    bool Begin(unsigned group,unsigned scene,bool valid){
        if(group!=12||scene!=1)return false;
        if(state!=Presentation::Await&&state!=Presentation::Verified)return false;
        if(!valid){Reset();return false;}
        state=Presentation::Attempt;return true;
    }
    bool Finish(bool success){
        if(state!=Presentation::Attempt)return false;
        state=success?Presentation::Verified:Presentation::Stock;
        return success;
    }
};
// Verified modern franchise phase/week pairs. Pro Bowl (150/22) and
// offseason (175) are not club competition/active Team Management.
constexpr std::uintptr_t CaptionCaller=0x6dd25c,HeaderCaller=0x6e560f;
constexpr unsigned DescriptorTable=0x7bee0,CaptionDescriptor=0x7c528,CaptionText=0x7e430,HeaderDescriptor=0x7c594,HeaderText=0x7e4b0;
struct TextScope {
    std::uintptr_t caller=0,scene=0,observed=0,table=0,descriptor=0,text=0;
    unsigned type=0,length=0,capacity=0,argc=0,ordinal=0,year=0;
    bool visible=false,exactText=false;
};
constexpr bool CaptionAllowed(const TextScope& t){
    return t.visible&&t.scene&&t.scene==t.observed&&t.caller==CaptionCaller&&
      t.table==t.scene+DescriptorTable&&t.descriptor==t.scene+CaptionDescriptor&&
      t.text==t.scene+CaptionText&&t.type==1&&t.length==8&&t.exactText&&
      t.capacity>=9&&t.capacity<=1024;
}
constexpr bool HeaderAllowed(const TextScope& t){
    return t.visible&&t.scene&&t.scene==t.observed&&t.caller==HeaderCaller&&
      t.table==t.scene+DescriptorTable&&t.descriptor==t.scene+HeaderDescriptor&&
      t.text==t.scene+HeaderText&&t.type==1&&t.length==7&&t.exactText&&
      t.capacity>=5&&t.capacity<=1024&&t.argc==1&&t.ordinal>=1&&t.ordinal<=7&&
      t.year>=2026&&t.year<=2055;
}
constexpr unsigned CalendarYear(const TextScope& t){return t.year+t.ordinal-1;}
enum class ContractScreen : unsigned { None,Info,Offer,RFA };
constexpr unsigned SceneSlot(unsigned group,unsigned scene){
    return group==3&&scene==22?0u:group==4&&scene==20?1u:group==7&&scene==9?2u:group==12&&scene==3?3u:
      group==3&&scene==26?4u:group==12&&scene==1?5u:group==12&&scene==43?6u:7u;
}
constexpr ContractScreen SlotScreen(unsigned slot){
    return slot<4?ContractScreen::Info:slot<6?ContractScreen::Offer:slot==6?ContractScreen::RFA:ContractScreen::None;
}
struct HeaderGeometry {unsigned table,desc,text;bool titleCase;};
constexpr HeaderGeometry Geometry(ContractScreen screen){
    return screen==ContractScreen::Info?HeaderGeometry{0x70e2c,0x715ac,0x73ef0,true}:
      screen==ContractScreen::RFA?HeaderGeometry{0x7ba50,0x7c158,0x7e004,false}:
      screen==ContractScreen::Offer?HeaderGeometry{DescriptorTable,HeaderDescriptor,HeaderText,false}:HeaderGeometry{};
}
constexpr bool GlobalHeaderAllowed(const TextScope& t,ContractScreen screen){
    const auto g=Geometry(screen);
    return screen!=ContractScreen::None&&t.visible&&t.scene&&t.scene==t.observed&&t.caller==HeaderCaller&&
      t.table==t.scene+g.table&&t.descriptor==t.scene+g.desc&&t.text==t.scene+g.text&&
      t.type==1&&t.length==7&&t.exactText&&t.capacity>=5&&t.capacity<=1024&&
      t.argc==1&&t.ordinal>=1&&t.ordinal<=7;
}
constexpr unsigned EffectiveYear(unsigned season,unsigned phase,unsigned week,unsigned stage,unsigned mode);
constexpr unsigned InfoStart(unsigned effective,unsigned term,unsigned remaining,unsigned ordinal){
    return effective&&term&&term<=7&&remaining&&remaining<=term&&ordinal&&ordinal<=term?
      effective-(term-remaining):0;
}
constexpr unsigned OfferStart(unsigned effective,bool append,bool combined,unsigned remaining,bool newEligible){
    if(!effective)return 0;
    if(combined)return append&&remaining&&remaining<=7?effective:0;
    if(append)return remaining&&remaining<7&&newEligible?effective+remaining:0;
    return effective;
}
constexpr bool ActiveTeamPhase(unsigned season,unsigned phase,unsigned week){
    if(season>=30)return false;
    switch(phase){
        case 200:return week==0; // training camp
        case 0:return week<=2;   // three preseason weeks
        case 25:return week<=17; // eighteen regular weeks
        case 50:return week==18;
        case 75:return week==19;
        case 100:return week==20;
        case 125:return week==21;
        default:return false;
    }
}
// Re-sign Players list 3/21 or16/11 opens native stock 12/1 only
// after exact mode0 caller66284F. PCYL has rolled; SEYR is prior year.
constexpr bool TeamManagementEntry(std::uintptr_t caller,unsigned mode){return caller==0x62a297&&mode==0;}
constexpr bool OffseasonReSignEntry(std::uintptr_t caller,unsigned mode,bool nativePinned){return nativePinned&&caller==0x66284f&&mode==0;}
constexpr bool OffseasonReSignPhase(unsigned season,unsigned phase,unsigned week,unsigned stage,unsigned previous,unsigned mode){
    // Exact native ReSign checkpoints: stage16 follows RFA15. Final
    // season has no verified further franchise year, so leave it stock.
    return season<29&&phase==175&&week==22&&stage==16&&previous==15&&mode==2;
}
constexpr bool ExtensionCaptionScope(bool combined,bool offseason){return combined&&!offseason;}
constexpr unsigned EffectiveYear(unsigned season,unsigned phase,unsigned week,unsigned stage,unsigned mode){
    if(mode!=2||season>=30)return 0;
    if(ActiveTeamPhase(season,phase,week)||(phase==150&&week==22))return 2026+season;
    // Exact archived Post->RFA/Resign and before/after FA -> Camp:
    // PCYL already decremented while SEYR is still the completed year.
    if(phase==175&&week==22&&stage>=15&&stage<=22)return 2027+season;
    return 0; // no guessing in earlier/unknown offseason phases.
}
}
