#pragma once
// Single shared allocator; exact old native entry points, preserving native fallback.
// Included inside MappedEditTrace.cpp anonymous namespace after editor globals.
using JerseyAllocator=unsigned(__cdecl*)(unsigned,unsigned,const unsigned char*);
using JerseyMaskBuilder=int(__cdecl*)(unsigned,unsigned char*);
using JerseyListBuilder=void(__cdecl*)();
JerseyAllocator originalJerseyAllocate=nullptr;
JerseyMaskBuilder nativeJerseyMask=nullptr;
void* originalJerseyMaskGate=nullptr;
void* jerseyMaskContinue=reinterpret_cast<void*>(0x708520),*jerseyMaskNext=reinterpret_cast<void*>(0x7084f3);
JerseyListBuilder originalJerseyList=nullptr,originalJerseyClamp=nullptr;
void* originalJerseySelect=nullptr;
using JerseyRng=unsigned(__cdecl*)(unsigned);
JerseyRng jerseyRng=nullptr;

bool jerseyActive=false;
constexpr char jerseyPlayerSql[]="select 'DIGT' into \x85 and 'SOPP' into \x85 and 'NEJP' into \x85 from 'YALP' where ('DIGP' = \x85)\n";
constexpr char jerseyCountSql[]="select count(*) into \x82 from 'YALP' where ('DIGT' = \x85) and ('NEJP' = \x85)\n";
constexpr char jerseyMaskSql[]="select 'MNJJ' into \x89 from 'MAET' where 'DIGT' = \x85\n";
struct JerseyPlayer {unsigned team=~0u,pos=~0u,num=~0u;};
bool ReadJerseyPlayer(unsigned id,JerseyPlayer& p){return query&&!query(nullptr,jerseyPlayerSql,&p.team,&p.pos,&p.num,id)&&p.team>=1&&p.team<=32&&p.pos<21&&p.num<=127;}
bool ReadJerseyCount(unsigned team,unsigned num,unsigned& count){count=0;return query&&!query(nullptr,jerseyCountSql,&count,team,num)&&count<=100;}
unsigned __cdecl ModernJerseyAllocateImpl(unsigned p,unsigned preferred,const unsigned char* occupied,unsigned team,std::uintptr_t caller){
    // Only actual draft generation and normal club acquisition; fantasy/pro bowl untouched.
    if((caller!=0x760bfc&&caller!=0x7004b5)||p>=21||!occupied||!jerseyRng)return originalJerseyAllocate(p,preferred,occupied);
    JerseyNumbers::Mask mask{};std::memcpy(mask.data(),occupied,mask.size());
    if(caller==0x7004b5){
        // Older native saves may have rebuilt their occupancy before #0 was supported.
        // ESI at this caller is the destination team. Uncertain eligibility blocks #0 only.
        unsigned count=0;
        if(team<1||team>32||!ReadJerseyCount(team,0,count)||count)JerseyNumbers::Set(mask,0);
        if(JerseyNumbers::PreservePreferred(preferred,mask))return preferred;
    }
    if(caller==0x760bfc&&preferred!=JerseyNumbers::Unset)return originalJerseyAllocate(p,preferred,occupied);
    const unsigned sum=JerseyNumbers::AvailableWeight(p,mask);
    if(sum){const unsigned draw=jerseyRng(sum);const unsigned chosen=JerseyNumbers::Choose(p,mask,draw);if(chosen<100)return chosen;}
    // If every legal number is occupied, preserve stock exceptional any-number fallback.
    return originalJerseyAllocate(p,preferred,mask.data());
}
// cdecl native (position, preferred, occupancy); acquisition caller ESI is team.
__declspec(naked) unsigned ModernJerseyAllocate(){__asm{
    push dword ptr [esp]
    push esi
    push dword ptr [esp+20]
    push dword ptr [esp+20]
    push dword ptr [esp+20]
    call ModernJerseyAllocateImpl
    add esp,20
    ret
}}
// Native mask rebuild ignored zero until now. Preserve exact upper-bound path and all SQL.
__declspec(naked) void ModernJerseyMaskGate(){__asm{
    mov ecx,[esp+8]
    cmp ecx,99
    ja maskNext
    jmp dword ptr [jerseyMaskContinue]
maskNext:
    jmp dword ptr [jerseyMaskNext]
}}
bool ReadStoredJerseyMask(unsigned team,JerseyNumbers::Mask& m){return query&&!query(nullptr,jerseyMaskSql,m.data(),team);}
bool ReadJerseyMask(unsigned team,JerseyNumbers::Mask& m){
    JerseyNumbers::Mask live{};
    if(!ReadStoredJerseyMask(team,m)||nativeJerseyMask(team,live.data()))return false;
    for(unsigned i=0;i<m.size();++i)m[i]|=live[i];return true;
}
bool WriteStoredJerseyMask(unsigned team,const JerseyNumbers::Mask& m){
    constexpr char sql[]="update 'MAET' set 'MNJJ' = \x89 where ('DIGT' = \x85)\n";
    JerseyNumbers::Mask actual{};
    return query&&!query(nullptr,sql,m.data(),team)&&ReadStoredJerseyMask(team,actual)&&actual==m;
}
bool JerseyEditorScope(){return jerseyActive&&franchiseEditor&&selection&&editorPlayer==*selection;}
#ifndef MADDEN_JERSEY_TEST_ADDRESS
#define MADDEN_JERSEY_TEST_ADDRESS(type,addr) reinterpret_cast<volatile type*>(addr)
#endif
volatile unsigned* const jerseyPosition=MADDEN_JERSEY_TEST_ADDRESS(unsigned,0xdaf678);
volatile unsigned* const jerseyCurrent=MADDEN_JERSEY_TEST_ADDRESS(unsigned,0xdaf72c);
volatile unsigned char* const jerseyList=MADDEN_JERSEY_TEST_ADDRESS(unsigned char,0xdaf610);
volatile unsigned char* const jerseyListCount=MADDEN_JERSEY_TEST_ADDRESS(unsigned char,0xdaf878);
volatile unsigned* const jerseyListSelected=MADDEN_JERSEY_TEST_ADDRESS(unsigned,0xdaf87c);
volatile unsigned char* const jerseyRangeState=MADDEN_JERSEY_TEST_ADDRESS(unsigned char,0xdaf876);
bool RefreshJerseyList(){
    if(!JerseyEditorScope())return false;
    JerseyPlayer p{};JerseyNumbers::Mask m{};const unsigned pos=*jerseyPosition;
    if(pos>=21||!ReadJerseyPlayer(editorPlayer,p)||!ReadJerseyMask(p.team,m))return false;
    const auto list=JerseyNumbers::MakeList(pos,p.pos,p.num,m);
    if(!list.count)return false;
    unsigned selected=list.selected;const unsigned current=*jerseyCurrent;
    for(unsigned i=0;i<list.count;++i){jerseyList[i]=list.numbers[i];if(list.numbers[i]==current)selected=i;}
    *jerseyListCount=static_cast<unsigned char>(list.count);*jerseyListSelected=selected;
    // If the position changed and the prior jersey is now illegal, pick an available legal one.
    if(pos!=p.pos&&!JerseyNumbers::Legal(pos,current))*jerseyCurrent=list.numbers[selected];
    return true;
}
void __cdecl ModernJerseyList(){if(!RefreshJerseyList())originalJerseyList();}
void __cdecl ModernJerseyClamp(){if(JerseyEditorScope())*jerseyRangeState=2;else originalJerseyClamp();}
unsigned __cdecl ModernJerseySelectValue(unsigned value){
    if(!JerseyEditorScope())return JerseyNumbers::Invalid;
    // The stock event supplies actual value after resolving list index.
    for(unsigned i=0;i<*jerseyListCount&&i<100;++i)if(jerseyList[i]==value){*jerseyCurrent=value;return value;}
    return JerseyNumbers::Invalid;
}
__declspec(naked) void ModernJerseySelect(){__asm{
    push eax
    push eax
    call ModernJerseySelectValue
    add esp,4
    cmp eax,-1
    jne modernSelected
    pop eax
    jmp dword ptr [originalJerseySelect]
modernSelected:
    add esp,4
    ret
}}
