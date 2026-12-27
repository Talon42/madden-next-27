#pragma once
// League Records UI only: native row and two participant accessors, exact Patch6 dispatcher.
// No historical PGID, no player/ratings writes. A historical winner displays its verified text;
// the native upper player and team panels receive the stock unset (-1) identity.
#include <windows.h>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include "LeagueRecordHistoryData.h"
#include "LeagueRecordPanelText.h"
namespace LeagueRecordHistory {
namespace Display {
namespace {
constexpr unsigned RowSite=0x25c3df,TeamSite=0x25c390,PlayerSite=0x25c486;
constexpr unsigned RowNative=0x25c1f0,TeamNative=0x25c1c0,PlayerNative=0x25c320;
constexpr unsigned GameReadRva=0x353f80,SeasonReadRva=0x353fc0,QueryRva=0x2b5eb0;
constexpr unsigned CategoryGlobal=0x4c82c0,ScopeGlobal=0x4c82bc;
constexpr int Offsets[]={0,7,12,17,20,27},Counts[]={7,5,5,3,7,5};
struct NativeRec{int value,pgid,tgid,year,week;};
using Query=int(__cdecl*)(int,const char*,...);
using Read=int(__cdecl*)(int,NativeRec*);
struct NativeText{unsigned type,length;char* text;};
struct Frame{std::uintptr_t edi,esi,ebp,esp,ebx,edx,ecx,eax;};
static_assert(sizeof(NativeText)==12&&sizeof(Frame)==32&&sizeof(NativeRec)==20);
unsigned char* image{};Query query{};Read gameRead{},seasonRead{};void* rowNative{},*teamNative{},*playerNative{};
bool Memory(const void*p,size_t n,bool writable=false,const void*owner=nullptr){
    if(!p||!n)return false;
    MEMORY_BASIC_INFORMATION m{};if(!VirtualQuery(p,&m,sizeof m)||m.State!=MEM_COMMIT||(owner&&m.AllocationBase!=owner)||(m.Protect&(PAGE_GUARD|PAGE_NOACCESS)))return false;
    const auto k=m.Protect&0xff;if(k==PAGE_EXECUTE)return false;
    if(writable&&k!=PAGE_READWRITE&&k!=PAGE_WRITECOPY&&k!=PAGE_EXECUTE_READWRITE&&k!=PAGE_EXECUTE_WRITECOPY)return false;
    const auto delta=reinterpret_cast<std::uintptr_t>(p)-reinterpret_cast<std::uintptr_t>(m.BaseAddress);
    return delta<=m.RegionSize&&n<=m.RegionSize-delta;
}
bool Modern(int&year){
    int mode=0;year=-1;
    if(!query||query(0,"select 'PYTM' into \x82 from 'NIOM'\n",&mode)||mode!=2||
       query(0,"select 'RYES' into \x82 from 'IAES'\n",&year)||year<0||year>29)return false;
    constexpr char anchor[]="select count(*) into \x82 from 'HHCS' where ('RYES' = \x85) and ('TWES' = \x85) and ('NWES' = \x85) and ('ATSG' = \x85) and ('GTAG' = \x85) and ('GTHG' = \x85)\n";
    unsigned a=0,b=0;return !query(0,anchor,&a,0u,25u,17u,1u,27u,23u)&&a==1u&&!query(0,anchor,&b,0u,25u,17u,1u,10u,25u)&&b==1u;
}
struct Selection {const Row* row{};NativeRec native{-1,-1,-1,-1,-1};ReadStatus status=ReadStatus::Failed;bool historic=false,validNative=false;};
struct Rendered {bool success=false;ReadStatus status=ReadStatus::Failed;NativeRec native{-1,-1,-1,-1,-1};};
// Only the last successfully rendered historical row in the current category/period/year may mask stock identity.
// The native table is queried again for upper-panel callbacks; stale/mismatched keys preserve stock.
struct Context {int category=-1,scope=-1,year=-1;Rendered slots[7]{};};
thread_local Context rendered{};
void ResetRendered(){rendered=Context{};}
void SetContext(int category,int scope,int year){if(rendered.category!=category||rendered.scope!=scope||rendered.year!=year){ResetRendered();rendered.category=category;rendered.scope=scope;rendered.year=year;}}
void ClearRendered(unsigned local){if(local<7)rendered.slots[local]=Rendered{};}
Selection Select(unsigned local){
    Selection o{};
    if(!image||!Memory(image+CategoryGlobal,4,false,image)||!Memory(image+ScopeGlobal,4,false,image)){ResetRendered();return o;}
    const int c=*reinterpret_cast<int*>(image+CategoryGlobal),s=*reinterpret_cast<int*>(image+ScopeGlobal);
    if(c<0||c>=6||s<0||s>1){ResetRendered();return o;}
    int year=-1;if(!Modern(year)){ResetRendered();return o;}SetContext(c,s,year);
    if(local>=static_cast<unsigned>(Counts[c])){ClearRendered(local);return o;}
    const auto scope=static_cast<Scope>(s);const int ix=Offsets[c]+static_cast<int>(local);
    o.row=Lookup(scope,ix);const int rc=(scope==Scope::Game?gameRead:seasonRead)(ix,&o.native);o.status=Status(rc);
    if(o.status==ReadStatus::Missing)o.native=NativeRec{-1,-1,-1,-1,-1};
    const auto& n=o.native;
    o.validNative=o.status==ReadStatus::Valid&&n.pgid>=0&&n.pgid<32767&&n.tgid>=0&&n.tgid<32&&n.value>=0&&n.year>=0&&n.year<=year&&
       (scope!=Scope::Game||(n.week>=0&&n.week<=30));
    if(o.status==ReadStatus::Valid&&!o.validNative){ClearRendered(local);return o;}
    o.historic=HistoricalWins(o.row,o.status,n.value,n.year,year);
    if(!o.historic)ClearRendered(local);
    return o;
}
const Row* Winner(unsigned local){const auto s=Select(local);return s.historic?s.row:nullptr;}
bool SameNative(const NativeRec&a,const NativeRec&b){return a.value==b.value&&a.pgid==b.pgid&&a.tgid==b.tgid&&a.year==b.year&&a.week==b.week;}
bool RenderedHistory(unsigned local,int native,bool player){
    const auto s=Select(local);if(!s.historic||local>=7)return false;
    auto& key=rendered.slots[local];
    if(!key.success||key.status!=s.status||!SameNative(key.native,s.native)){ClearRendered(local);return false;}
    // Upper-panel stock result must refer to the same actual native record, or exact native missing sentinel.
    const int expected=s.status==ReadStatus::Missing?-1:player?s.native.pgid:s.native.tgid;
    if(native!=expected){ClearRendered(local);return false;}
    return true;
}
bool Buffer(const NativeText*d,const char* expected,const char* value){
    if(!Memory(d,sizeof *d)||d->type!=1||d->text!=expected||d->length>1024)return false;
    const auto n=std::strlen(value)+1;return d->length>=n&&Memory(d->text,n,true);
}
bool Write(const NativeText*const*d,const char*const*expected,const char*const*values){
    for(int i=0;i<5;++i)if(!Buffer(d[i],expected[i],values[i]))return false;
    for(int i=0;i<5;++i)for(int j=i+1;j<5;++j){
        const auto x=reinterpret_cast<std::uintptr_t>(expected[i]),y=reinterpret_cast<std::uintptr_t>(expected[j]);
        if(x<y+std::strlen(values[j])+1&&y<x+std::strlen(values[i])+1)return false;
    }
    for(int i=0;i<5;++i)std::memcpy(d[i]->text,values[i],std::strlen(values[i])+1);
    return true;
}
bool WriteYear(const NativeText*const*d,const char*const*expected,int year){
    if(year<0||year>29)return false;char text[5]{};if(std::snprintf(text,sizeof text,"%d",2026+year)!=4||!Buffer(d[3],expected[3],text))return false;
    // Check actual descriptor identities and capacities even for other, untouched columns. Never overwrite an alias.
    const auto y=reinterpret_cast<std::uintptr_t>(expected[3]);
    for(int i=0;i<5;++i)if(i!=3){
        if(!Memory(d[i],sizeof *d[i])||d[i]->type!=1||d[i]->text!=expected[i]||!d[i]->length||d[i]->length>1024)return false;
        const auto x=reinterpret_cast<std::uintptr_t>(expected[i]);if(x<y+5&&y<x+d[i]->length)return false;
    }
    std::memcpy(d[3]->text,text,5);return true;
}
void __cdecl Render(const Frame*f){
    if(!Memory(f,sizeof *f)||!image){ResetRendered();PanelText::Arm(false);return;}
    const auto local=static_cast<unsigned>(f->eax);ClearRendered(local);PanelText::Arm(false);
    // Native dispatcher stack at exact row call: return, value, player, week, saved EDI/ESI/EBX, dispatcher return, command, args.
    const auto*entry=reinterpret_cast<const std::uintptr_t*>(f->esp+4);
    if(!Memory(entry,10*sizeof(std::uintptr_t))||entry[0]!=reinterpret_cast<std::uintptr_t>(image+RowSite+5))return;
    const auto*args=reinterpret_cast<const std::uintptr_t*>(entry[9]);
    if(!Memory(args,6*sizeof(std::uintptr_t))||args[0]!=f->eax)return;
    const auto sel=Select(local);
    const NativeText* desc[5];for(int i=0;i<5;++i)desc[i]=reinterpret_cast<const NativeText*>(args[i+1]);
    const char*expected[]={reinterpret_cast<const char*>(entry[1]),reinterpret_cast<const char*>(entry[2]),reinterpret_cast<const char*>(f->ebx),reinterpret_cast<const char*>(f->edi),reinterpret_cast<const char*>(entry[3])};
    if(sel.historic&&sel.row){
        const Row*r=sel.row;char year[5]{};
        if(std::snprintf(year,sizeof year,"%d",r->year)==4){
            const char*values[]={r->valueText,r->player,r->team,year,r->week};
            if(Write(desc,expected,values)){rendered.slots[local]={true,sel.status,sel.native};return;}
        }
    }
    // Native strictly better (or safe fallback from a failed historical text write): correct only the modern franchise year.
    if(sel.validNative)WriteYear(desc,expected,sel.native.year);
}
// Only a successfully rendered matching historic row masks the native profile. Before rendering, stock identity is safe.
int __cdecl Identity(unsigned local,int native){PanelText::Arm(false);return RenderedHistory(local,native,false)?-1:native;}
int __cdecl PlayerIdentity(unsigned local,int native){const bool historic=RenderedHistory(local,native,true);PanelText::Arm(historic);return historic?-1:native;}
__declspec(naked) void RowHook(){
    __asm {
        pushfd
        pushad
        mov eax,[esp+28]
        mov ecx,[esp+12]
        push dword ptr [ecx+16]
        push dword ptr [ecx+12]
        push dword ptr [ecx+8]
        call dword ptr [rowNative]
        add esp,12
        push esp
        call Render
        add esp,4
        popad
        popfd
        ret
    }
}
__declspec(naked) void TeamHook(){
    __asm {
        pushfd
        pushad
        mov eax,[esp+28]
        call dword ptr [teamNative]
        mov ecx,[esp+28]
        push eax
        push ecx
        call Identity
        add esp,8
        mov [esp+28],eax
        popad
        popfd
        ret
    }
}
__declspec(naked) void PlayerHook(){
    __asm {
        pushfd
        pushad
        mov eax,[esp+28]
        call dword ptr [playerNative]
        mov ecx,[esp+28]
        push eax
        push ecx
        call PlayerIdentity
        add esp,8
        mov [esp+28],eax
        popad
        popfd
        ret
    }
}
constexpr unsigned char RowSig[]={0x8b,0x44,0x24,0x08,0x8b,0x50,0x14,0x8b,0x4a,0x08,0x8b,0x50,0x10,0x53,0x56,0x8b,0x70,0x08,0x8b,0x76,0x08,0x57,0x8b,0x7a,0x08,0x51,0x8b,0x48,0x0c,0x8b,0x59,0x08,0x56,0x8b,0x70,0x04,0x8b,0x76,0x08,0x8b,0x00,0x56,0xe8,0x0c,0xfe,0xff,0xff,0x83,0xc4,0x0c,0x5f,0x5e,0x5b,0xb0,0x01,0xc3};
constexpr unsigned char TeamSig[]={0x8b,0x44,0x24,0x08,0x8b,0x00,0xe8,0x2b,0xfe,0xff,0xff,0x8b,0x4c,0x24,0x10,0x89,0x01,0xb0,0x01,0xc3};
constexpr unsigned char PlayerSig[]={0x8b,0x54,0x24,0x08,0x8b,0x02,0xe8,0x95,0xfe,0xff,0xff,0x8b,0x4c,0x24,0x10,0x89,0x01,0xb0,0x01,0xc3};
constexpr unsigned Site[]={RowSite,TeamSite,PlayerSite};
constexpr unsigned Target[]={RowNative,TeamNative,PlayerNative};
inline bool Exact(const unsigned char*b,unsigned offset,const unsigned char*sig,size_t n){return Memory(b+offset,n,false,b)&&!std::memcmp(b+offset,sig,n);}
}
// Call only when exact LeagueRecordRates::Apply has returned Applied; caller owns that gate.
inline bool Install(unsigned char*base,bool startup){
    if(!startup||!base||base!=reinterpret_cast<unsigned char*>(GetModuleHandleW(nullptr)))return false;
    if(!Exact(base,0x25c3b5,RowSig,sizeof RowSig)||!Exact(base,0x25c38a,TeamSig,sizeof TeamSig)||!Exact(base,0x25c480,PlayerSig,sizeof PlayerSig)||
       !Memory(base+GameReadRva,16,false,base)||!Memory(base+SeasonReadRva,16,false,base)||!Memory(base+QueryRva,16,false,base))return false;
    for(unsigned i=0;i<3;++i){if(base[Site[i]]!=0xe8)return false;std::int32_t relative{};std::memcpy(&relative,base+Site[i]+1,4);if(Site[i]+5+relative!=Target[i])return false;}
    unsigned char saved[3][5];for(unsigned i=0;i<3;++i)std::memcpy(saved[i],base+Site[i],5);
    SYSTEM_INFO si{};GetSystemInfo(&si);if(si.dwPageSize!=4096)return false;
    DWORD old=0,ignored=0;if(!VirtualProtect(base+0x25c000,4096,PAGE_EXECUTE_READWRITE,&old))return false;
    image=base;query=reinterpret_cast<Query>(base+QueryRva);gameRead=reinterpret_cast<Read>(base+GameReadRva);seasonRead=reinterpret_cast<Read>(base+SeasonReadRva);
    rowNative=base+RowNative;teamNative=base+TeamNative;playerNative=base+PlayerNative;
    const std::uintptr_t hooks[]={reinterpret_cast<std::uintptr_t>(&RowHook),reinterpret_cast<std::uintptr_t>(&TeamHook),reinterpret_cast<std::uintptr_t>(&PlayerHook)};
    for(unsigned i=0;i<3;++i){const auto delta=static_cast<std::uint32_t>(hooks[i]-reinterpret_cast<std::uintptr_t>(base+Site[i]+5));std::memcpy(base+Site[i]+1,&delta,4);}
    bool ok=FlushInstructionCache(GetCurrentProcess(),base+0x25c000,4096)!=0;
    if(!ok){for(unsigned i=0;i<3;++i)std::memcpy(base+Site[i],saved[i],5);FlushInstructionCache(GetCurrentProcess(),base+0x25c000,4096);}
    if(!VirtualProtect(base+0x25c000,4096,old,&ignored)){
        // Reopen and restore exact originals if the native page cannot return to stock protection. No success claim.
        if(VirtualProtect(base+0x25c000,4096,PAGE_EXECUTE_READWRITE,&ignored)){
            for(unsigned i=0;i<3;++i)std::memcpy(base+Site[i],saved[i],5);
            FlushInstructionCache(GetCurrentProcess(),base+0x25c000,4096);VirtualProtect(base+0x25c000,4096,old,&ignored);
        }
        return false;
    }
    return ok;
}
}
}





