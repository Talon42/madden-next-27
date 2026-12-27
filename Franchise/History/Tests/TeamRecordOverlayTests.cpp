#include "../Source/TeamRecordTitle.h"
#include <cassert>
#include <cstdarg>
#include <cstdio>
using namespace TeamRecordOverlay;
namespace {
int nativeValue=20,nativeYear=0,nativeRC=0,teamId=1,teamType=0,nowYear=0,mode=2,modern=1,unique=1,relocations=1,stockCalls=0;
const char* nick="Bears";const char* city="Chicago";
const char* relocNick="Piranhas";const char* relocCity="Los Angeles";
void* fakeCase{};void* fakeTitle{};
std::uintptr_t captured{};unsigned capturedGroup{},capturedMember{},capturedEvent{},capturedObject{},capturedCount{};
std::uintptr_t __cdecl Capture(unsigned g,unsigned m,void*,unsigned e,const unsigned* o,unsigned n,const std::uintptr_t* args){
    capturedGroup=g;capturedMember=m;capturedEvent=e;capturedObject=*o;capturedCount=n;captured=args[0];return 0x12345678;
}
int __cdecl Q(int,const char* sql,...){
    va_list a;va_start(a,sql);
    if(std::strstr(sql,"'NIOM'"))*va_arg(a,int*)=mode;
    else if(std::strstr(sql,"'IAES'"))*va_arg(a,int*)=nowYear;
    else if(std::strstr(sql,"'HHCS'"))*va_arg(a,unsigned*)=modern;
    else if(std::strstr(sql,"count(*)")&&std::strstr(sql,"'LRTO'"))*va_arg(a,unsigned*)=relocations;
    else if(std::strstr(sql,"count(*)")&&std::strstr(sql,"'MAET'"))*va_arg(a,unsigned*)=unique;
    else if(std::strstr(sql,"'LRTO'")){strcpy_s(va_arg(a,char*),32,relocNick);strcpy_s(va_arg(a,char*),32,relocCity);}
    else if(std::strstr(sql,"'MAET'")){*va_arg(a,int*)=teamId;*va_arg(a,int*)=teamType;strcpy_s(va_arg(a,char*),32,nick);strcpy_s(va_arg(a,char*),32,city);}
    else{va_end(a);return 99;}
    va_end(a);return 0;
}
int __cdecl G(int team,int tsix,GameRecord* g){assert(team==0&&tsix>=0&&tsix<16);*g={nativeValue,2,nativeYear,7};return nativeRC;}
int __cdecl S(int team,int tsix,int* value,int* year){assert(team==0&&tsix>=0&&tsix<16);*value=nativeValue;*year=nativeYear;return nativeRC;}
__declspec(naked) void Stock(){
    __asm {
        inc dword ptr [stockCalls]
        mov edx,[esp+4]
        mov word ptr [edx],0x53
        mov word ptr [edi],0x53
        mov word ptr [ebx],0x53
        mov word ptr [esi],0x53
        ret
    }
}
// Create exactly the native VM dispatcher entry frame before case6727FD.
__declspec(naked) void Entry(){
    __asm {
        push esi
        jmp dword ptr [fakeCase]
    }
}
__declspec(naked) std::uintptr_t CallTitle(unsigned,unsigned,void*,unsigned,const unsigned*,unsigned,const std::uintptr_t*){
    __asm {
        push ebp
        mov ebp,esp
        push dword ptr [ebp+32]
        push dword ptr [ebp+28]
        push dword ptr [ebp+24]
        push dword ptr [ebp+20]
        push dword ptr [ebp+16]
        push dword ptr [ebp+12]
        push dword ptr [ebp+8]
        jmp dword ptr [fakeTitle]
    }
}
void Run(std::uintptr_t* args){
    __asm {
        push args
        push 0
        call Entry
        add esp,8
    }
}
constexpr Row synthetic[]={
    {1,Scope::Game,0,30,1975,"12","Baltimore Colts"},
    {1,Scope::Game,14,-53,1967,"2","Oakland Raiders"},
    {1,Scope::Game,3,511,1974,"?","Brooklyn Dodgers"},
    {1,Scope::Game,4,520,1982,"DIV","St Louis Cards"},
    {1,Scope::Season,0,460,1985,"",""}
};
void Eq(const char* a,const char* b){assert(!std::strcmp(a,b));}
}
int main(){
    Labels l{};assert(Select(&synthetic[0],Scope::Game,0,{ReadStatus::Missing,0,-1},l)==Choice::Historical);Eq(l.value,"30");Eq(l.year,"1975");
    assert(Select(&synthetic[0],Scope::Game,0,{ReadStatus::Valid,30,2},l)==Choice::Historical);
    assert(Select(&synthetic[0],Scope::Game,0,{ReadStatus::Valid,31,2},l)==Choice::NativeCalendar);Eq(l.year,"2028");
    assert(Select(&synthetic[1],Scope::Game,14,{ReadStatus::Valid,-54,0},l)==Choice::NativeCalendar);
    assert(Select(&synthetic[1],Scope::Game,14,{ReadStatus::Valid,-53,0},l)==Choice::Historical);Eq(l.value,"-53");
    Row zero{1,Scope::Game,8,0,1999,"WC","Oilers"};
    assert(Select(&zero,Scope::Game,8,{ReadStatus::Valid,0,0},l)==Choice::Historical);Eq(l.value,"0");
    assert(Select(&zero,Scope::Game,8,{ReadStatus::Failed,0,0},l)==Choice::Stock);
    assert(Select(&zero,Scope::Game,8,{ReadStatus::Valid,0,63},l)==Choice::Stock);
    // Exact original case bytes + fake mapped memory. Never touch Madden.
    auto* p=static_cast<unsigned char*>(VirtualAlloc(nullptr,0xa00000,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE));assert(p);
    constexpr unsigned char original[]={0x8b,0x44,0x24,0x0c,0x8b,0x70,0x04,0x8b,0x76,0x08,0x8b,0x48,0x10,0x8b,0x50,0x0c,0x53,0x8b,0x5a,0x08,0x57,0x8b,0x78,0x08,0x8b,0x7f,0x08,0x8b,0x00,0x56,0x8b,0x71,0x08,0xe8,0x5d,0xfd,0xff,0xff,0x83,0xc4,0x04,0x5f,0x5b,0xb0,0x01,0x5e,0xc3};
    memcpy(p+0x2727fd,original,sizeof original);
    p[CallbackSite+1]^=1;assert(!Install(p,synthetic,_countof(synthetic)));p[CallbackSite+1]^=1;
    Row duplicate[2]={synthetic[0],synthetic[0]};assert(!Install(p,duplicate,2));
    DWORD old;assert(VirtualProtect(p+0x272000,4096,PAGE_EXECUTE_READ,&old));
    assert(Install(p,synthetic,_countof(synthetic)));assert(p[CallbackSite]==0xe8);
    stock=reinterpret_cast<void*>(&Stock);query=&Q;gameRead=&G;seasonRead=&S;fakeCase=p+0x2727fd;
    *reinterpret_cast<int*>(p+TeamGlobal)=0;auto* type=reinterpret_cast<int*>(p+TypeGlobal);auto* indexes=reinterpret_cast<int*>(p+IndexGlobal);
    *type=0;indexes[0]=0;
    char buffers[4][32]{};NativeText desc[4]={{1,32,buffers[0]},{1,32,buffers[1]},{1,32,buffers[2]},{1,32,buffers[3]}};
    std::uintptr_t args[5]={0,reinterpret_cast<std::uintptr_t>(&desc[0]),reinterpret_cast<std::uintptr_t>(&desc[1]),reinterpret_cast<std::uintptr_t>(&desc[2]),reinterpret_cast<std::uintptr_t>(&desc[3])};
    auto run=[&](int n){indexes[0]=n;const int before=stockCalls;Run(args);assert(stockCalls==before+1);};
    nativeRC=132;run(0);Eq(buffers[0],"30");Eq(buffers[1],"12");Eq(buffers[2],"1975");Eq(buffers[3],"Baltimore Colts");
    nativeRC=0;nativeValue=30;run(0);Eq(buffers[2],"1975");
    nativeValue=31;run(0);Eq(buffers[0],"S");Eq(buffers[2],"2026");Eq(buffers[3],"S");
    nativeValue=-53;run(14);Eq(buffers[0],"-53");Eq(buffers[3],"Oakland Raiders");
    nativeValue=0;run(3);Eq(buffers[1],"---");Eq(buffers[3],"Brooklyn Dodgers");
    run(4);Eq(buffers[1],"DIV");Eq(buffers[3],"St Louis Cards");
    *type=1;run(0);Eq(buffers[0],"460");Eq(buffers[1],"---");Eq(buffers[2],"1985");Eq(buffers[3],"---");
    *type=0;modern=0;run(0);Eq(buffers[2],"S");modern=1;
    unique=2;run(0);Eq(buffers[2],"S");unique=1;
    nick="Custom";run(0);Eq(buffers[2],"S");nick="Bears";
    teamType=5;nick=relocNick;city=relocCity;run(0);Eq(buffers[2],"S");nowYear=2;run(0);Eq(buffers[2],"1975");
    relocations=0;run(0);Eq(buffers[2],"S");relocations=1;
    teamType=0;nick="Bears";city="Chicago";
    desc[3].length=3;run(0);Eq(buffers[0],"S");Eq(buffers[2],"S");desc[3].length=32;
    desc[2].type=0;run(0);Eq(buffers[2],"S");desc[2].type=1;
    desc[3].text=buffers[2];run(0);Eq(buffers[0],"S");Eq(buffers[2],"S");desc[3].text=buffers[3];
    nativeRC=99;run(0);Eq(buffers[2],"S");
    // Exact stock resource fixture independently decoded from original TERF;
    // simulate only its two pointer fixups for exact scoped title guard.
    FILE* f=nullptr;assert(fopen_s(&f,"Team Records Scene.bin","rb")==0&&f);
    auto* scene=static_cast<unsigned char*>(VirtualAlloc(nullptr,540153,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE));assert(scene);
    assert(fread(scene,1,540153,f)==540153);fclose(f);
    *reinterpret_cast<std::uintptr_t*>(scene+0xc)=reinterpret_cast<std::uintptr_t>(scene+TitleTable);
    auto* descriptor=reinterpret_cast<NativeText*>(scene+TitleDesc);
    descriptor->text=reinterpret_cast<char*>(scene+TitleText);
    auto* other=reinterpret_cast<NativeText*>(scene+0x6005c);other->text=reinterpret_cast<char*>(scene+0x61b98);
    unsigned object=10;std::uintptr_t argument=reinterpret_cast<std::uintptr_t>(descriptor);
    std::memcpy(p+TitleCall-16,titleContext,sizeof titleContext);
    p[TitleCall-16]^=1;assert(!InstallTitle(p));p[TitleCall-16]^=1;
    assert(VirtualProtect(p+(TitleCall&~4095u),4096,PAGE_EXECUTE_READ,&old));
    assert(InstallTitle(p));assert(p[TitleCall]==0xe8);
    // Fake continuation only: native caller's add esp,1c is intact; then pop EBP+ret
    // to return to standalone synthetic caller.
    assert(VirtualProtect(p+(TitleCall&~4095u),4096,PAGE_EXECUTE_READWRITE,&old));
    p[TitleCall+8]=0x5d;p[TitleCall+9]=0xc3;FlushInstructionCache(GetCurrentProcess(),p+TitleCall,16);
    fakeTitle=p+TitleCall;
    titleStock=&Capture;modern=1;mode=2;nowYear=0;
    assert(CallTitle(15,14,nullptr,9,&object,1,&argument)==0x12345678);
    const auto* title=reinterpret_cast<const NativeText*>(captured);assert(title==&titleReplacement);Eq(title->text,"Team Records 1966+");
    assert(capturedGroup==15&&capturedMember==14&&capturedEvent==9&&capturedObject==10&&capturedCount==1);
    TitleHook(15,16,nullptr,9,&object,1,&argument);assert(captured==argument);
    TitleHook(15,14,nullptr,8,&object,1,&argument);assert(captured==argument);
    object=11;TitleHook(15,14,nullptr,9,&object,1,&argument);assert(captured==argument);object=10;
    modern=0;TitleHook(15,14,nullptr,9,&object,1,&argument);assert(captured==argument);modern=1;
    argument=reinterpret_cast<std::uintptr_t>(other);TitleHook(15,14,nullptr,9,&object,1,&argument);assert(captured==argument);
    argument=reinterpret_cast<std::uintptr_t>(descriptor);scene[TitleCode]^=1;TitleHook(15,14,nullptr,9,&object,1,&argument);assert(captured==argument);scene[TitleCode]^=1;
    assert(VirtualFree(scene,0,MEM_RELEASE));
    Row preEra{1,Scope::Game,0,99,1965,"1","Bears"};assert(!Valid(preEra));
    puts("PASS exact Team Records caption scope & 1966+ data boundary");
    puts("PASS synthetic historical overlay: exact VM call/register/descriptor ABI, stock first, signed records, ties, missing/errors, full year, relocation, custom and capacity guards.");
    assert(VirtualFree(p,0,MEM_RELEASE));return 0;
}
