#pragma once
#include <cstdint>
#include <cstring>
namespace ManualExtensionDim {
using Ptr=std::uintptr_t;
constexpr unsigned Years=7,Rows=4,SceneBytes=674787,HeaderIP=0x90504,CellIP=0x944aa;
constexpr unsigned HeaderRow=3;
struct Scope {Ptr scene=0;unsigned id=0,team=0,year=0,phase=0,week=0,old=0,total=0;bool visible=false;};
constexpr bool Valid(const Scope& s){return s.visible&&s.scene&&s.id<32767&&s.team<32&&s.year>=2026&&s.year<=2055&&s.old&&s.old<=Years&&s.total<=Years&&((s.old==Years&&s.total==Years)||(s.old<Years&&s.total>s.old));}
constexpr bool Same(const Scope&a,const Scope&b){return Valid(a)&&Valid(b)&&a.scene==b.scene&&a.id==b.id&&a.team==b.team&&a.year==b.year&&a.phase==b.phase&&a.week==b.week&&a.old==b.old&&a.total==b.total;}
constexpr bool Within(Ptr base,Ptr p,unsigned bytes){return base&&p>=base&&bytes<=SceneBytes&&p-base<=SceneBytes-bytes;}
struct Text {char bytes[32]{};unsigned len=0;};
inline bool SameText(const Text&a,const Text&b){return a.len&&a.len<sizeof a.bytes&&a.len==b.len&&!std::memcmp(a.bytes,b.bytes,a.len+1);}
struct Token {Ptr source=0,descriptor=0;unsigned row=0,col=0;Text text{};bool valid=false;};
struct Binding {Ptr object=0,dest=0;Text text{};};
struct Table {
 Scope scope{};Token token{};Binding cells[Rows][Years]{};Ptr context=0;unsigned count=0;bool failed=false;
 void Reset(){*this={};}
 void Fail(){failed=true;token={};}
 void Begin(const Scope&s){Reset();if(Valid(s))scope=s;}
 bool Current(const Scope&s)const{return !failed&&Same(scope,s);}
 bool Complete(const Scope&s)const{return Current(s)&&context&&count==Rows*scope.total;}
 bool HasObject(Ptr obj)const{if(!obj)return false;for(auto&r:cells)for(auto&b:r)if(b.object==obj)return true;return false;}
 void Arm(const Scope&s,unsigned row,unsigned col,Ptr src,Ptr desc,const Text&t){
   if(!Current(s))return;
   if(token.valid||row>=Rows||col>=scope.total||!src||!t.len||t.len>=sizeof t.bytes||(row==HeaderRow&&!desc)){Fail();return;}
   token={src,desc,row,col,t,true};
 }
 bool Bind(const Scope&s,Ptr ctx,bool active,Ptr ip,Ptr obj,Ptr dest,Ptr src,Ptr desc,const Text&t){
   if(!Current(s))return false;
   const auto q=token; token={};
   if(!q.valid||!active||!ctx||(context&&ctx!=context)||!Within(scope.scene,obj,0x28)||!dest||src!=q.source||(q.descriptor&&desc!=q.descriptor)||!SameText(t,q.text)||ip!=scope.scene+(q.row==HeaderRow?HeaderIP:CellIP)||cells[q.row][q.col].object){Fail();return false;}
   for(auto&r:cells)for(auto&b:r)if(b.object==obj||b.dest==dest){Fail();return false;}
   cells[q.row][q.col]={obj,dest,t};context=ctx;++count;return true;
 }
 bool Locked(const Scope&s,Ptr ctx,bool active,Ptr obj,Ptr dest,const Text&t)const{
   if(!Complete(s)||!active||ctx!=context||!Within(scope.scene,obj,0x28)||!dest)return false;
   for(const auto&r:cells)for(unsigned c=0;c<scope.old;++c)if(r[c].object==obj&&r[c].dest==dest&&SameText(r[c].text,t))return true;
   return false;
 }
};
// Native render passes normalized float RGBA bits. RGB alone is halved;
// preserve alpha, avoid x87 state and reject values outside finite [0,1].
constexpr bool Unit(std::uint32_t x){return x<=0x3f800000u;}
constexpr std::uint32_t Half(std::uint32_t x){
 const auto exp=x&0x7f800000u;
 if(exp>0x00800000u)return x-0x00800000u;
 const auto sig=(x&0x007fffffu)|(exp?0x00800000u:0u);
 return (sig>>1)+((sig&3u)==3u); // nearest-even at subnormal boundary
}
inline bool Attenuate(std::uint32_t* rgba){
 if(!rgba||!Unit(rgba[0])||!Unit(rgba[1])||!Unit(rgba[2])||!Unit(rgba[3]))return false;
 for(unsigned c=0;c<3;++c)rgba[c]=Half(rgba[c]);return true;
}
}
