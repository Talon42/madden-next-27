#include "../Source/ExtensionScene.h"
#include "../Source/ManualExtension.h"
#include "../Source/ExtensionDim.h"
#include <cassert>
#include <cstdio>
#include <initializer_list>
using namespace ManualExtensionScene;
int main(){
 unsigned phases=0,positive=0,origins=0,cases=0;
 for(unsigned season=0;season<32;++season)for(unsigned phase=0;phase<256;++phase)for(unsigned week=0;week<32;++week)for(unsigned stage=0;stage<24;++stage)for(unsigned prev:{14u,15u,16u,999u})for(unsigned mode=0;mode<4;++mode){
  bool expect=season<29&&phase==175&&week==22&&stage==16&&prev==15&&mode==2;
  assert(OffseasonReSignPhase(season,phase,week,stage,prev,mode)==expect);++phases;if(expect){++positive;assert(EffectiveYear(season,phase,week,stage,mode)==2027+season);}
 }
 assert(positive==29);
 for(auto caller:{0x62a297u,0x66284fu,0x563701u,0x56372eu,0x63f9fdu,0x640d7eu,0x681553u,0u})for(unsigned mode=0;mode<6;++mode)for(unsigned gate=0;gate<2;++gate){
  assert(TeamManagementEntry(caller,mode)==(caller==0x62a297&&mode==0));assert(OffseasonReSignEntry(caller,mode,gate!=0)==(caller==0x66284f&&mode==0&&gate));++origins;
 }
 for(unsigned combined=0;combined<2;++combined)for(unsigned offseason=0;offseason<2;++offseason)assert(ExtensionCaptionScope(combined!=0,offseason!=0)==(combined&&!offseason));
 // Re-sign rollover already advanced PCYL. Preview old schedule from PCON-PCYL,
 // year1 upcoming season, then new schedule; retain first cap and actual slots.
 for(unsigned season=0;season<29;++season)for(unsigned term=1;term<=7;++term)for(unsigned old=0;old<=term;++old)for(unsigned add=1;add<=7;++add){
  ManualExtension::Deal d{};d.term=term;d.remaining=old;
  for(unsigned j=0;j<term;++j){d.base[j]=100+j*11;d.guarantee[j]=10+j*2;d.total+=d.base[j]+d.guarantee[j];d.bonus+=d.guarantee[j];}
  if(old)d.current=d.base[term-old]+d.guarantee[term-old];
  const unsigned upcoming=2027+season,newYears=old==7?0:add;
  const bool legal=old&&old<=7&&((old==7)||(old<7&&add<=7-old));
  const unsigned count=ManualExtension::PreviewCount(d,add);
  if(!old){assert(!count);assert(OfferStart(upcoming,false,false,0,true)==upcoming);continue;}
  if(!legal)continue;
  assert(count==old+newYears&&count<=7);assert(OfferStart(upcoming,true,true,old,old<7)==upcoming);
  if(old<7)assert(OfferStart(upcoming,true,false,old,true)==upcoming+old);
  unsigned base[7]{},bonus[7]{};for(unsigned j=0;j<newYears;++j){base[j]=500+j*19;bonus[j]=40+j;}
  for(unsigned col=0;col<count;++col){
   assert(upcoming+col==(col<old?upcoming+col:upcoming+old+col-old));
   for(unsigned row=0;row<3;++row){auto v=ManualExtension::PreviewCell(d,add,base,bonus,row,col);assert(v.valid&&v.isOld==(col<old));unsigned b=col<old?d.base[term-old+col]:base[col-old],g=col<old?d.guarantee[term-old+col]:bonus[col-old];assert(v.value==(row==0?g:row==1?b:b+g));++cases;}
  }
  assert(!ManualExtension::PreviewCell(d,add,base,bonus,0,count).valid);
  ManualExtensionDim::Scope dim{0x10000000,73,4,upcoming,175,22,old,count,true};assert(ManualExtensionDim::Valid(dim));
 }
 // Only the successful exact stock scene 12/1 is ever eligible; ordinary
 // FA 3/26 and RFA12/43 cannot consume a Re-sign or Team Management token.
 for(unsigned group:{3u,12u,16u})for(unsigned member:{1u,26u,43u})for(unsigned valid=0;valid<2;++valid){SceneState s{};s.Arm();assert(s.Begin(group,member,valid!=0)==(group==12&&member==1&&valid));}
 std::printf("PASS %u exact phase/stage/mode combinations (%u legal), %u quote origins, %u active slot/row comparisons; expired/FA/RFA and caption guards.\n",phases,positive,origins,cases);
}
