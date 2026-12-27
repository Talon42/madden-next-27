#include <windows.h>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <cstdarg>
#include <intrin.h>
#include "../Source/JerseyNumbers.h"
using Query=int(__cdecl*)(void*,const char*,...);
static Query query=nullptr;
static unsigned selectedPlayer=77,editorPlayer=77;
static volatile unsigned* selection=&selectedPlayer;
static bool franchiseEditor=true;
alignas(4) static unsigned char workspace[0x1000]{};
#define MADDEN_JERSEY_TEST_ADDRESS(type,addr) reinterpret_cast<volatile type*>(workspace+((addr)-0xdaf000))
#include "../Source/JerseyNative.inl"
static unsigned teamValue=9,posValue=10,numValue=55,zeroCount=1,stockCalls=0,rngCalls=0;
static bool failCount=false,failMask=false;
static JerseyNumbers::Mask stockBits{},nativeBits{};
static int __cdecl FakeQuery(void*,const char* sql,...){
 va_list ap;va_start(ap,sql);int rc=0;
 if(std::strstr(sql,"count(*)")){auto* out=va_arg(ap,unsigned*);const unsigned team=va_arg(ap,unsigned),num=va_arg(ap,unsigned);assert(team==teamValue);*out=num==0?zeroCount:0;rc=failCount?-1:0;}
 else if(std::strstr(sql,"update")){auto* bits=va_arg(ap,const unsigned char*);assert(va_arg(ap,unsigned)==teamValue);if(failMask)rc=-1;else std::memcpy(stockBits.data(),bits,13);}
 else if(std::strstr(sql,"MNJJ")){auto* bits=va_arg(ap,unsigned char*);assert(va_arg(ap,unsigned)==teamValue);std::memcpy(bits,stockBits.data(),13);rc=failMask?-1:0;}
 else {auto* t=va_arg(ap,unsigned*);auto* p=va_arg(ap,unsigned*);auto* n=va_arg(ap,unsigned*);assert(va_arg(ap,unsigned)==selectedPlayer);*t=teamValue;*p=posValue;*n=numValue;}
 va_end(ap);return rc;
}
static unsigned __cdecl FakeStock(unsigned,unsigned,const unsigned char*){++stockCalls;return 88;}
static unsigned __cdecl FakeDraw(unsigned max){assert(max>0);++rngCalls;return 0;}
static int __cdecl FakeMask(unsigned t,unsigned char* out){assert(t==teamValue);std::memcpy(out,nativeBits.data(),13);return 0;}
static void __cdecl FakeList(){++stockCalls;}
int main(){query=FakeQuery;originalJerseyAllocate=FakeStock;jerseyRng=FakeDraw;nativeJerseyMask=FakeMask;originalJerseyList=FakeList;originalJerseyClamp=FakeList;jerseyActive=true;
 JerseyNumbers::Mask mask{};
 assert(ModernJerseyAllocateImpl(10,127,mask.data(),0,0x760bfc)==0&&rngCalls==1);
 assert(ModernJerseyAllocateImpl(10,127,mask.data(),0,0x505ad6)==88&&stockCalls==1);
 assert(ModernJerseyAllocateImpl(10,42,mask.data(),0,0x760bfc)==88&&stockCalls==2);
 assert(ModernJerseyAllocateImpl(10,60,mask.data(),teamValue,0x7004b5)==60&&rngCalls==1); // free legacy retained
 assert(ModernJerseyAllocateImpl(10,0,mask.data(),teamValue,0x7004b5)==1&&rngCalls==2); // occupied zero even stale mask
 zeroCount=0;assert(ModernJerseyAllocateImpl(10,0,mask.data(),teamValue,0x7004b5)==0&&rngCalls==2);
 failCount=true;assert(ModernJerseyAllocateImpl(10,0,mask.data(),teamValue,0x7004b5)==1&&rngCalls==3);failCount=false;
 for(unsigned n=0;n<100;++n)if(JerseyNumbers::Legal(10,n))JerseyNumbers::Set(mask,n);
 assert(ModernJerseyAllocateImpl(10,127,mask.data(),teamValue,0x7004b5)==88&&stockCalls==3);
 // Fixed native editor globals in isolated test process, no game loaded.

 *jerseyPosition=10;*jerseyCurrent=55;JerseyNumbers::Set(stockBits,55);JerseyNumbers::Set(stockBits,90);JerseyNumbers::Set(nativeBits,0);
 assert(RefreshJerseyList());assert(*jerseyListCount==68);assert(jerseyList[*jerseyListSelected]==55);
 assert(ModernJerseySelectValue(90)==JerseyNumbers::Invalid);assert(ModernJerseySelectValue(20)==20&&*jerseyCurrent==20);assert(ModernJerseySelectValue(80)==JerseyNumbers::Invalid);
 *jerseyPosition=12;assert(RefreshJerseyList());assert(JerseyNumbers::Legal(12,*jerseyCurrent));
 auto updated=stockBits;JerseyNumbers::Clear(updated,55);JerseyNumbers::Set(updated,99);assert(WriteStoredJerseyMask(teamValue,updated));assert(JerseyNumbers::Occupied(stockBits,90)&&JerseyNumbers::Occupied(stockBits,99)&&!JerseyNumbers::Occupied(stockBits,55));
 failMask=true;assert(!RefreshJerseyList());assert(!WriteStoredJerseyMask(teamValue,updated));failMask=false;
 franchiseEditor=false;ModernJerseyList();ModernJerseyClamp();assert(stockCalls==5);assert(ModernJerseySelectValue(20)==JerseyNumbers::Invalid);
 std::puts("PASS native callback route, legacy zero, exact UI globals/list, collision, mask update/failure, stock scope");}
