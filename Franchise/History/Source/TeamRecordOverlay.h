#pragma once
// Single scoped Team Records VM call-site shim. Stock runs first.
// No persistence, table insertion, record comparator, or global text changes.
#include <windows.h>
#include <array>
#include <cstdint>
#include <cstring>
#include "TeamRecordOverlayMath.h"
namespace TeamRecordOverlay {
namespace {
constexpr unsigned CallbackSite=0x27281e,CallbackTarget=0x272580,GameReadRva=0x353ee0,SeasonReadRva=0x353f40,QueryRva=0x2b5eb0;
constexpr unsigned TeamGlobal=0x4cac88,TypeGlobal=0x9b1180,IndexGlobal=0x4cac48;
struct TeamName {const char* city;const char* name;};
// Exact Reg2026 stored TOID identities; preserve relocation lineage separately.
constexpr TeamName names[32]={
 {"Chicago","Bears"},{"Cincinnati","Bengals"},{"Buffalo","Bills"},{"Denver","Broncos"},
 {"Cleveland","Browns"},{"Tampa Bay","Buccaneers"},{"Arizona","Cardinals"},{"Los Angeles","Chargers"},
 {"Kansas City","Chiefs"},{"Indianapolis","Colts"},{"Dallas","Cowboys"},{"Miami","Dolphins"},
 {"Philadelphia","Eagles"},{"Atlanta","Falcons"},{"San Francisco","49ers"},{"New York","Giants"},
 {"Jacksonville","Jaguars"},{"New York","Jets"},{"Detroit","Lions"},{"Green Bay","Packers"},
 {"Carolina","Panthers"},{"New England","Patriots"},{"Las Vegas","Raiders"},{"Los Angeles","Rams"},
 {"Baltimore","Ravens"},{"Washington","Commanders"},{"New Orleans","Saints"},{"Seattle","Seahawks"},
 {"Pittsburgh","Steelers"},{"Tennessee","Titans"},{"Minnesota","Vikings"},{"Houston","Texans"}
};
using Query=int(__cdecl*)(int,const char*,...);
struct GameRecord{int value,week,year,opponent;};
using GameRead=int(__cdecl*)(int,int,GameRecord*);
using SeasonRead=int(__cdecl*)(int,int,int*,int*);
struct NativeText{unsigned type,length;char* text;};
static_assert(sizeof(NativeText)==12);
struct Frame{std::uintptr_t edi,esi,ebp,esp,ebx,edx,ecx,eax;};
static_assert(sizeof(Frame)==32);
unsigned char* image{};
void* stock{};
Query query{};
GameRead gameRead{};SeasonRead seasonRead{};
const Row* rows{};size_t count{};
bool Memory(const void* p,size_t n,bool writable=false,const void* owner=nullptr){
    if(!p||!n)return false;
    MEMORY_BASIC_INFORMATION m{};if(!VirtualQuery(p,&m,sizeof m)||m.State!=MEM_COMMIT||(owner&&m.AllocationBase!=owner)||(m.Protect&(PAGE_GUARD|PAGE_NOACCESS)))return false;
    const auto k=m.Protect&0xff;
    if(writable&&k!=PAGE_READWRITE&&k!=PAGE_WRITECOPY&&k!=PAGE_EXECUTE_READWRITE&&k!=PAGE_EXECUTE_WRITECOPY)return false;
    if(k==PAGE_EXECUTE)return false;
    auto off=reinterpret_cast<std::uintptr_t>(p)-reinterpret_cast<std::uintptr_t>(m.BaseAddress);
    return off<=m.RegionSize&&n<=m.RegionSize-off;
}
bool Modern(int& year){
    int mode=0;year=-1;
    if(query(0,"select 'PYTM' into \x82 from 'NIOM'\n",&mode)||mode!=2||
       query(0,"select 'RYES' into \x82 from 'IAES'\n",&year)||year<0||year>29)return false;
    constexpr char anchor[]="select count(*) into \x82 from 'HHCS' where ('RYES' = \x85) and ('TWES' = \x85) and ('NWES' = \x85) and ('ATSG' = \x85) and ('GTAG' = \x85) and ('GTHG' = \x85)\n";
    unsigned a=0,b=0;
    if(query(0,anchor,&a,0u,25u,17u,1u,27u,23u)||a!=1u||
       query(0,anchor,&b,0u,25u,17u,1u,10u,25u)||b!=1u)return false;
    return true;
}
bool Identity(int team,int& id){
    int year=-1;if(team<0||team>=32||!Modern(year))return false;
    unsigned unique=0;int type=-1;char name[32]{},city[32]{};
    if(query(0,"select 'DIOT' into \x82 and 'PYTT' into \x82 and 'ANDT' into \x88 and 'ANLT' into \x88 from 'MAET' where 'DIGT' = \x85\n",&id,&type,name,city,team)||id<1||id>32||
       query(0,"select count(*) into \x82 from 'MAET' where ('DIOT' = \x85) and ('DIGT' < \x85)\n",&unique,id,32u)||unique!=1u)return false;
    if(type==0)return !std::strcmp(name,names[id-1].name)&&!std::strcmp(city,names[id-1].city);
    // Native SIM048 relocation preserved type5 and original TOID, with exact current name/city in OTRL.
    // Refuse opening-year custom clubs or any ambiguous/missing relocation entry.
    if(type!=5||year==0)return false;
    char relocatedName[32]{},relocatedCity[32]{};unsigned records=0;
    if(query(0,"select count(*) into \x82 from 'LRTO' where 'DIGT' = \x85\n",&records,team)||records!=1u||
       query(0,"select 'ANDT' into \x88 and 'ANLT' into \x88 from 'LRTO' where 'DIGT' = \x85\n",relocatedName,relocatedCity,team))return false;
    return name[0]&&city[0]&&!std::strcmp(name,relocatedName)&&!std::strcmp(city,relocatedCity);
}
const Row* Lookup(int id,Scope scope,int tsix){
    // Compiled data must have one row per key. Fail closed on accidental duplicates.
    const Row* result=nullptr;
    for(size_t i=0;i<count;++i)if(rows[i].toid==id&&rows[i].scope==scope&&rows[i].tsix==tsix){
        if(result)return nullptr;result=&rows[i];
    }
    return result;
}
bool Buffer(const NativeText* d,const char* expected,const char* value){
    if(!Memory(d,sizeof *d)||d->type!=1||d->text!=expected||d->length>1024)return false;
    const size_t n=std::strlen(value)+1;
    // Conservative: descriptor length itself must cover NUL. Native opponent copy is capped at 17 bytes.
    return d->length>=n&&Memory(d->text,n,true);
}
bool WriteLabels(const NativeText* const* a,const char* const* expected,Choice c,const Labels& l){
    if(c==Choice::Stock)return false;
    const char* values[]={l.value,l.week,l.year,l.opponent};
    for(int i=0;i<4;++i)if(c==Choice::Historical||i==2){
        if(!Buffer(a[i],expected[i],values[i]))return false;
    }
    if(c==Choice::Historical)for(int i=0;i<4;++i)for(int j=i+1;j<4;++j){
        const auto x=reinterpret_cast<std::uintptr_t>(expected[i]),y=reinterpret_cast<std::uintptr_t>(expected[j]);
        if(x<y+std::strlen(values[j])+1&&y<x+std::strlen(values[i])+1)return false;
    }
    for(int i=0;i<4;++i)if(c==Choice::Historical||i==2)std::memcpy(a[i]->text,values[i],std::strlen(values[i])+1);
    return true;
}
void __cdecl Render(const Frame* f){
    if(!Memory(f,sizeof *f)||!image)return;
    // At the exact call-site 67281E, dispatcher pushed saved ESI, EBX, EDI,
    // and record pointer. Frame.esp is hook entry ESP minus PUSHFD.
    auto* entry=reinterpret_cast<const std::uintptr_t*>(f->esp+4);
    if(!Memory(entry,8*sizeof(std::uintptr_t))||entry[0]!=reinterpret_cast<std::uintptr_t>(image+CallbackSite+5))return;
    auto* args=reinterpret_cast<const std::uintptr_t*>(entry[7]);
    if(!Memory(args,5*sizeof(std::uintptr_t))||args[0]!=f->eax||f->eax>=16)return;
    if(!Memory(image+TeamGlobal,4,false,image)||!Memory(image+TypeGlobal,4,false,image)||!Memory(image+IndexGlobal,64,false,image))return;
    const int team=*reinterpret_cast<int*>(image+TeamGlobal),type=*reinterpret_cast<int*>(image+TypeGlobal);
    const int tsix=reinterpret_cast<int*>(image+IndexGlobal)[f->eax];
    if(type<0||type>1||tsix<0||tsix>=16)return;
    int id=0;if(!Identity(team,id))return;
    Scope scope=static_cast<Scope>(type);Native n{ReadStatus::Failed,0,-1};
    int rc=-1;
    if(scope==Scope::Game){GameRecord g{};rc=gameRead(team,tsix,&g);n.value=g.value;n.year=g.year;}
    else rc=seasonRead(team,tsix,&n.value,&n.year);
    n.status=rc==0?ReadStatus::Valid:rc==132?ReadStatus::Missing:ReadStatus::Failed;
    Labels labels{};auto c=Select(Lookup(id,scope,tsix),scope,tsix,n,labels);
    const NativeText* desc[4];for(int i=0;i<4;++i)desc[i]=reinterpret_cast<const NativeText*>(args[i+1]);
    const char* expected[]={reinterpret_cast<const char*>(entry[1]),reinterpret_cast<const char*>(f->edi),reinterpret_cast<const char*>(f->ebx),reinterpret_cast<const char*>(f->esi)};
    WriteLabels(desc,expected,c,labels);
}
__declspec(naked) void Callback(){
    __asm {
        pushfd
        pushad
        mov eax,[esp+28]
        mov ecx,[esp+12]
        push dword ptr [ecx+8]
        call dword ptr [stock]
        add esp,4
        push esp
        call Render
        add esp,4
        popad
        popfd
        ret
    }
}
}
inline bool Install(unsigned char* base,const Row* data,size_t n){
    if(!base||!data||!n||n>1024)return false;
    for(size_t i=0;i<n;++i){if(!Valid(data[i]))return false;for(size_t j=0;j<i;++j)if(data[i].toid==data[j].toid&&data[i].scope==data[j].scope&&data[i].tsix==data[j].tsix)return false;}
    // exact arguments and call, no broad Detour or global formatter.
    constexpr unsigned char expected[]={0x8b,0x44,0x24,0x0c,0x8b,0x70,0x04,0x8b,0x76,0x08,0x8b,0x48,0x10,0x8b,0x50,0x0c,0x53,0x8b,0x5a,0x08,0x57,0x8b,0x78,0x08,0x8b,0x7f,0x08,0x8b,0x00,0x56,0x8b,0x71,0x08,0xe8,0x5d,0xfd,0xff,0xff,0x83,0xc4,0x04,0x5f,0x5b,0xb0,0x01,0x5e,0xc3};
    constexpr unsigned char call[]={0xe8,0x5d,0xfd,0xff,0xff};
    if(!Memory(base+0x2727fd,sizeof expected,false,base)||std::memcmp(base+0x2727fd,expected,sizeof expected)||
       !Memory(base+CallbackSite,sizeof call,false,base)||std::memcmp(base+CallbackSite,call,sizeof call)||
       !Memory(base+GameReadRva,16,false,base)||!Memory(base+SeasonReadRva,16,false,base)||!Memory(base+QueryRva,16,false,base))return false;
    DWORD old=0,ignored=0;if(!VirtualProtect(base+CallbackSite,5,PAGE_EXECUTE_READWRITE,&old))return false;
    image=base;rows=data;count=n;stock=base+CallbackTarget;query=reinterpret_cast<Query>(base+QueryRva);
    gameRead=reinterpret_cast<GameRead>(base+GameReadRva);seasonRead=reinterpret_cast<SeasonRead>(base+SeasonReadRva);
    const auto rel=static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&Callback)-reinterpret_cast<std::uintptr_t>(base+CallbackSite+5));
    std::memcpy(base+CallbackSite+1,&rel,4);FlushInstructionCache(GetCurrentProcess(),base+CallbackSite,5);
    VirtualProtect(base+CallbackSite,5,old,&ignored);return true;
}
}
