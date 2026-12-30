
/* Isolated test-only budget guard. Included in verified PregameDepthChart object.
 * No new installed file, no new manual policy, no query during expiry cursor.
 */
#include "RenewalBudgetPolicy.h"
#include "../../Budgets/Source/RookieScale.h"
namespace RenewalBudgetTrial {
using namespace RenewalBudgetPolicy;
using Expiry=int(__cdecl*)(unsigned,unsigned);
using Minimum=void(__cdecl*)(unsigned,unsigned*);
using ServiceFloor=int(__cdecl*)(unsigned,unsigned*);
using Allocate=void(__cdecl*)(unsigned,unsigned,unsigned,unsigned,unsigned*);
using Close=CloseCursor;
Expiry nativeExpiry=nullptr;
void* gate=nullptr;void* refuse=nullptr;void* commit=nullptr;void* released=nullptr;
struct Row {unsigned id,group,remaining;};
struct Veto {unsigned id,group,room,pickCost,lower,upper;};
struct State { Context c; Veto veto[MaxRoster]{}; Row rows[MaxRoster]{}; unsigned n=0,pending=0x7fff,projected=0;bool rejected=false,active=false;unsigned decisions=0,vetoes=0,uncertain=0; unsigned reason=0,phase=999,week=999,task=999,drRows=999,pickExpected=999,pickRead=0;int nativeRc=0; };
thread_local State local{};
constexpr unsigned Missing=0x7fff;
constexpr char taskSql[]="select 'ASCM' into \x85 from 'NIOM'\n";
constexpr char ownerSql[]="select 'CUFC' into \x85 and 'PRFC' into \x85 from 'HCOC' where ('DIGT' = \x85) and ('SPOC' = \x82)\n";
constexpr char capSql[]="select 'DACS' into \x85 and 'UMAS' into \x85 from 'IRLS'\n";
constexpr char payrollSql[]="select 'ASMT' into \x85 from 'MAET' where ('DIGT' = \x85)\n";
constexpr char rosterOpen[]="declare \x8a cursor for select * from 'YALP' where ('DIGT' = \x85)\n";
constexpr char rosterFetch[]="fetch from \x8a 'DIGP' into \x85 and 'SOPP' into \x85 and 'RVOP' into \x85 and 'LYCP' into \x85\n";
constexpr char pickOpen[]="declare \x8a cursor for select * from 'KPRD' where ('DIPD' = \x85) order by 'MNPD' desc\n";
constexpr char pickCount[]="select count(*) into \x84 from 'KPRD' where ('DIPD' = \x85)\n";
constexpr char pickFetch[]="fetch from \x8a 'MNPD' into \x85 and 'DIPD' into \x85\n";
constexpr char draftCount[]="select count(*) into \x84 from 'LPRD' where ('MTRD' = \x85)\n";
// Native 0x6F67DB accepts 0x14/15/17 for a count query, initialized
// zero; 0x63920F native draft check reads that zero-initialized word.
// Reject any other errors, and never accept a nonzero count on an empty status.
bool CountResult(int rc,unsigned value){return rc==0||(!value&&(rc==0x14||rc==0x15||rc==0x17));}
bool EndCursor(Cursor& c,int rc){const int closed=c.handle?reinterpret_cast<Close>(image+0x2b3750)(&c):0;return !closed&&(rc==0x14||rc==0x15||rc==0x17);}
bool Fits(unsigned total,unsigned bonus,const unsigned (&floors)[4],unsigned* first=nullptr) {
 unsigned a[7]{};reinterpret_cast<Allocate>(image+0x304d30)(total,bonus,4,0,a);
 for(unsigned i=0;i<4;++i)if(a[i]<floors[i]||a[i]>65535||a[i]+bonus/4>131071)return false;
 if(first)*first=a[0]+bonus/4;return true;
}
bool Price(unsigned slot,unsigned cap,unsigned unit,const unsigned (&floors)[4],unsigned& first) {
 auto d=RookieScale::Price(slot+1,cap,unit);
 if(!d.total)return false;
 if(!Fits(d.total,d.bonus,floors)) {
   unsigned lo=d.total+1,hi=d.total+1024;
   if(hi>=262144||!Fits(hi,d.bonus,floors))return false;
   while(lo<hi) {unsigned mid=lo+(hi-lo)/2;if(Fits(mid,d.bonus,floors))hi=mid;else lo=mid+1;}
   d.total=lo;
 }
 return Fits(d.total,d.bonus,floors,&first)&&first>0;
}
bool Collect(State& s,unsigned team,unsigned human) {
 if(team>=32||human>1){s.reason=1;return false;}
 auto w=Snapshot();s.phase=w.phase;s.week=w.week;
 unsigned step=999,cfuc=99,cfrp=99,cap=0,unit=0,dr=0;
 if(w.rc){s.reason=2;s.nativeRc=w.rc;return false;}
 if(w.phase!=175||w.week!=22){s.reason=3;return false;}
 if((s.nativeRc=query(nullptr,taskSql,&step))!=0){s.reason=4;return false;}
 s.task=step;if(step!=16){s.reason=5;return false;}
 if((s.nativeRc=query(nullptr,ownerSql,&cfuc,&cfrp,team,0u))!=0){s.reason=6;return false;}
 if(cfuc!=human||cfrp!=1){s.reason=7;return false;}
 if((s.nativeRc=query(nullptr,capSql,&cap,&unit))!=0){s.reason=8;return false;}
 if(unit!=10000||cap<100000000||cap>2147483647u){s.reason=9;return false;}
 if((s.nativeRc=query(nullptr,payrollSql,&s.c.pay,team))!=0){s.reason=10;return false;}
 s.nativeRc=query(nullptr,draftCount,&dr,team);if(!CountResult(s.nativeRc,dr)){s.reason=12;return false;}
 s.drRows=dr;if(dr!=0){s.reason=13;return false;}
 // Raw PPIR coverage does not depend on injury availability. Count every
 // paid natural-position incumbent toward raw floor: this deliberately
 // understates any additional PPIA needs, never increases vetoes due to
 // injury, and leaves in-season injury replacement completely stock.
 // Unknown future rookie positions still get optimistic distinct credit.
 s.c.cap=(cap+unit/2)/unit;s.c.club=team;
 unsigned floor[4]{};
 for(unsigned i=0;i<4;++i)if((s.nativeRc=reinterpret_cast<ServiceFloor>(image+0x313d30)(i,&floor[i]))!=0||!floor[i]){s.reason=14;return false;}
 s.c.floor=floor[0];
 reinterpret_cast<Minimum>(image+0x31de30)(1,s.c.mins);
 unsigned totalMin=0;for(unsigned v:s.c.mins){if(v>55){s.reason=15;return false;}totalMin+=v;}
 if(totalMin!=45){s.reason=15;return false;} // exact baseline and expected native group vector
 unsigned expected=0;s.nativeRc=query(nullptr,pickCount,&expected,team);if(!CountResult(s.nativeRc,expected)||expected>224){s.reason=16;return false;}s.pickExpected=expected;
 Cursor p{0,0,0xffffffffu,0};int rc=-1;bool closedPick=false;
 bool seen[224]{};unsigned picksRead=0;
 __try {
 rc=query(nullptr,pickOpen,&p,team);
 if(!rc)for(;;){
   unsigned slot=999,owner=999;rc=query(nullptr,pickFetch,&p,&slot,&owner);if(rc)break;
   if(slot>=224||owner!=team||seen[slot]){rc=-1;break;}
   seen[slot]=true;++picksRead;
   if(owner==team){unsigned hit=0;if(!Price(slot,cap,unit,floor,hit)){rc=-1;break;}++s.c.picks;s.c.pickCost+=hit;}
 }
 } __finally {closedPick=EndCursor(p,rc);}
 s.pickRead=picksRead;if(!closedPick||picksRead!=expected||s.c.picks>224){s.reason=17;s.nativeRc=rc;return false;}
 Cursor r{0,0,0xffffffffu,0};rc=-1;bool closedRoster=false;
 __try {
 rc=query(nullptr,rosterOpen,&r,team);
 if(!rc)for(;;){
   unsigned id=Missing,pos=99,ovr=99,remaining=99;
   rc=query(nullptr,rosterFetch,&r,&id,&pos,&ovr,&remaining);if(rc)break;
   if(id>=Missing||pos>=21||ovr>99||remaining>7||s.n>=MaxRoster){rc=-1;break;}
   bool duplicate=false;for(unsigned i=0;i<s.n;++i)duplicate|=s.rows[i].id==id;
   if(duplicate){rc=-1;break;}
   auto g=groupOf[pos];s.rows[s.n++]={id,g,remaining};
   if(remaining)++s.c.counts[g];
 }
 } __finally {closedRoster=EndCursor(r,rc);}
 if(!closedRoster){s.reason=18;s.nativeRc=rc;return false;}
 // Roster queries are closed before the engine opens its existing expiry
 // cursor. Read the cap again to catch an inconsistent initial snapshot.
 unsigned finalPay=0;if((s.nativeRc=query(nullptr,payrollSql,&finalPay,team))!=0||s.c.pay!=finalPay){s.reason=19;return false;}
 return true;
}
bool SafeCollect(State& s,unsigned team,unsigned human) {
 __try{return Collect(s,team,human);}__except(EXCEPTION_EXECUTE_HANDLER){s.reason=20;return false;}
}
Row* Find(State& s,unsigned id){for(unsigned i=0;i<s.n;++i)if(s.rows[i].id==id)return &s.rows[i];return nullptr;}
bool Validate(State& s,const unsigned* f,Row*& row){
 if(!s.c.valid)return false;
 unsigned club=f[0x10c/4],pos=f[0x58/4],id=f[0x18/4],remaining=f[0x44/4];
 row=Find(s,id);
 if(club!=s.c.club||pos>=21||!row||row->group!=groupOf[pos]||row->remaining!=remaining){s.c.valid=false;++s.uncertain;return false;}
 return true;
}
int __cdecl Decide(const unsigned* f,unsigned proposed,unsigned cap) {
 auto& s=local;Row* r=nullptr;
 if(!s.active||!Validate(s,f,r))return 0;
 // The native cmp at 735092 was already executed. Only legal accepted
 // quotes are candidates; don't hijack existing cap failures or tags.
 if(cap!=s.c.cap||f[0x6c/4]!=cap||s.c.pay!=f[0x3c/4]||f[0x20/4]!=proposed||s.pending!=Missing){s.c.valid=false;++s.uncertain;return 0;}
 if(proposed>cap)return 0;
 s.pending=r->id;s.projected=proposed;s.rejected=false;
 const auto* b=reinterpret_cast<const unsigned char*>(f);
 bool expired=(r->remaining==0&&f[0x78/4]==0&&f[0x5c/4]==0);
 bool normal=(b[0x16]==0&&b[0x12]==1);
 ++s.decisions;
 if(Refuse(s.c,r->group,proposed,expired,normal,true)){
   s.rejected=true;
   if(s.vetoes<MaxRoster){unsigned counts[Groups]{};for(unsigned i=0;i<Groups;++i)counts[i]=s.c.counts[i];++counts[r->group];
      const auto bnd=Compute(counts,s.c.mins,s.c.picks,s.c.pickCost,s.c.floor);
      s.veto[s.vetoes]={r->id,r->group,cap-proposed,s.c.pickCost,unsigned(bnd.lower),unsigned(bnd.upper)};
   }
   ++s.vetoes;return 1;
 }
 return 0;
}
void __cdecl Finish(const unsigned* f,unsigned ret,unsigned isRelease) {
 auto& s=local;Row* r=nullptr;if(!s.active||!Validate(s,f,r))return;
 const unsigned old=r->remaining;
 if(ret!=0){s.c.valid=false;++s.uncertain;return;}
 if(isRelease) {
   // Native release of unexpired holdouts can change payroll/dead accounting;
   // never infer its exact cost. Stop this club's guard, stock thereafter.
   if(old||f[0x78/4]!=0){s.c.valid=false;++s.uncertain;return;}
   if(s.pending!=Missing&&s.pending!=r->id){s.c.valid=false;++s.uncertain;return;}
   r->id=Missing;s.pending=Missing;s.rejected=false;return;
 }
 if(s.pending!=r->id||s.rejected||f[0x20/4]!=s.projected){s.c.valid=false;++s.uncertain;return;}
 if(!old)++s.c.counts[r->group];
 r->remaining=Missing; // candidate cursor should not revisit same player; fails open if it does.
 s.c.pay=s.projected;s.pending=Missing;
}
// Pushfd+pushad save the original native registers/flags. Aligned FXSAVE
// preserves x87/SSE; no native DB query or RNG inside these mid-cursor hooks.
__declspec(naked) void Gate() {
 __asm {
  pushfd
  pushad
  mov ebx,esp
  sub esp,528
  and esp,0xfffffff0
  fxsave [esp]
  lea ecx,[ebx+36]
  push dword ptr [ebx+28]
  push edi
  push ecx
  call Decide
  add esp,12
  fxrstor [esp]
  mov esp,ebx
  test eax,eax
  jnz denied
  popad
  popfd
  jmp dword ptr [gate]
 denied:
  popad
  popfd
  jmp dword ptr [refuse]
 }
}
__declspec(naked) void Commit() {
 __asm {
  pushfd
  pushad
  mov ebx,esp
  sub esp,528
  and esp,0xfffffff0
  fxsave [esp]
  lea ecx,[ebx+36]
  push 0
  push dword ptr [ebx+28]
  push ecx
  call Finish
  add esp,12
  fxrstor [esp]
  mov esp,ebx
  popad
  popfd
  jmp dword ptr [commit]
 }
}
__declspec(naked) void Released() {
 __asm {
  pushfd
  pushad
  mov ebx,esp
  sub esp,528
  and esp,0xfffffff0
  fxsave [esp]
  lea ecx,[ebx+44] // native release call args (+8) still present
  push 1
  push dword ptr [ebx+28]
  push ecx
  call Finish
  add esp,12
  fxrstor [esp]
  mov esp,ebx
  popad
  popfd
  jmp dword ptr [released]
 }
}
int __cdecl ExpiryHook(unsigned team,unsigned human) {
 if(_ReturnAddress()!=image+0x335309||local.active)return nativeExpiry(team,human);
 local={};local.active=true;local.c.valid=SafeCollect(local,team,human);
 const bool initially=local.c.valid;
 const int result=nativeExpiry(team,human);
 Gameplay::LogFormat(L"renewal-budget-trial","team=%u delegated=%u bound=%u decisions=%u expired_nonrenewals=%u uncertain=%u stock_result=%d reason=%u query_rc=%d phase=%u week=%u task=%u draft_rows=%u pick_expected=%u pick_read=%u roster_rows=%u",team,human,unsigned(initially),local.decisions,local.vetoes,local.uncertain,result,local.reason,local.nativeRc,local.phase,local.week,local.task,local.drRows,local.pickExpected,local.pickRead,local.n);
 for(unsigned i=0;i<local.vetoes&&i<MaxRoster;++i){const auto& v=local.veto[i];
  Gameplay::LogFormat(L"renewal-budget-trial","team=%u expired_pg=%u group=%u projected_room=%u draft_cost=%u min_with_draft_credit=%u no_credit=%u units=10000",team,v.id,v.group,v.room,v.pickCost,v.lower,v.upper);
 }
 local={};return result;
}
bool Install(){
 static_assert(sizeof(void*)==4,"x86 only");
 if(reinterpret_cast<std::uintptr_t>(image)!=0x400000||!IsProcessorFeaturePresent(PF_XMMI_INSTRUCTIONS_AVAILABLE))return false;
 struct Pin{unsigned rva;unsigned char bytes[12];};
 static constexpr Pin pins[]={
{0x334b30,{0x81,0xec,0xf8,0x00,0x00,0x00,0x53,0x8b,0x9c,0x24,0x00,0x01}},
{0x335304,{0xe8,0x27,0xf8,0xff,0xff,0x83,0xc4,0x08,0xeb,0x09,0x56,0xe8}},
{0x335098,{0x0f,0x86,0x17,0x01,0x00,0x00,0x8b,0x94,0x24,0x0c,0x01,0x00}},
{0x33509e,{0x8b,0x94,0x24,0x0c,0x01,0x00,0x00,0x8b,0x44,0x24,0x18,0x52}},
{0x3351ef,{0x8b,0xf0,0x85,0xf6,0x89,0x7c,0x24,0x3c,0x75,0x88,0xa1,0xa4}},
{0x3350b0,{0x8b,0xf0,0x83,0xc4,0x08,0x85,0xf6,0x0f,0x85,0xc4,0x00,0x00}},
{0x313d30,{0x51,0x56,0x8b,0x74,0x24,0x0c,0x83,0xfe,0x12,0x76,0x05,0xbe}},
{0x304d30,{0x8b,0x54,0x24,0x08,0xdb,0x44,0x24,0x08,0x83,0xec,0x1c,0x85}},
{0x31de30,{0x8b,0x44,0x24,0x04,0x83,0xe8,0x00,0x56,0x74,0x46,0x48,0x74}},
{0x2b3750,{0x8b,0x54,0x24,0x04,0x8b,0x42,0x0c,0x85,0xc0,0x74,0x7a,0xc7}},
{0x3458db,{0x80,0x7c,0x24,0x08,0x01,0x75,0x2a,0x39,0x5c,0x24,0x18,0x76}},
{0x346030,{0x56,0x8b,0x74,0x24,0x0c,0x57,0x8b,0x7c,0x24,0x0c,0x6a,0x00}},
 };
 for(const auto& p:pins)if(!Match(image+p.rva,p.bytes,sizeof p.bytes))return false;
 nativeExpiry=reinterpret_cast<Expiry>(image+0x334b30);
 gate=const_cast<unsigned char*>(image+0x335098);refuse=const_cast<unsigned char*>(image+0x33509e);
 commit=const_cast<unsigned char*>(image+0x3351ef);released=const_cast<unsigned char*>(image+0x3350b0);
 if(DetourTransactionBegin()!=NO_ERROR)return false;
 if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR||
    DetourAttach(reinterpret_cast<void**>(&nativeExpiry),reinterpret_cast<void*>(&ExpiryHook))!=NO_ERROR||
    DetourAttach(&gate,reinterpret_cast<void*>(&Gate))!=NO_ERROR||
    DetourAttach(&commit,reinterpret_cast<void*>(&Commit))!=NO_ERROR||
    DetourAttach(&released,reinterpret_cast<void*>(&Released))!=NO_ERROR){
  DetourTransactionAbort();return false;
 }
 return DetourTransactionCommit()==NO_ERROR;
}
}

