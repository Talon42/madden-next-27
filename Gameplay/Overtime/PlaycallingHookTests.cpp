#include "Overtime.cpp"
#include <cassert>
void Gameplay::Log(const wchar_t*) {}
int main(){
 auto* base=(unsigned char*)VirtualAlloc(nullptr,0x520000,MEM_COMMIT|MEM_RESERVE,PAGE_EXECUTE_READWRITE);
 assert(base);
 image=base;
 unsigned char clock[0x84]{}, state[0x50]{};
 overtimeClock=clock;
 Store(base+0x4ed0d0,(unsigned)clock); Store(base+0x510a20,(unsigned)state);
 Store(clock,5); Store(clock+0x24,120); Store(state+0x40,4);
 opening.Begin(0); opening.Observe(0,0,0,0); opening.Observe(1,0,0,0);
 // Synthetic no-op builder and offense caller. Only the prologue executes.
 unsigned char fn[]={0x83,0xec,0x0c,0x53,0x55,0x57,0xe8,0x95,0x1e,1,0};
 unsigned char caller[]={0x56,0x8b,0xf0,0xe8,0x88,0xfc,0xff,0xff,0xe8,0x23,0x1b,1,0};
 unsigned char q[]={0xe8,0xf8,0x0c,0xf1,0xff,0x6a,1,0x66,0x89,0x46,0x0c,0xe8,0x9d,0x0d,0xf1,0xff};
 memcpy(base+0x117810,fn,sizeof fn); memcpy(base+0x117b80,caller,sizeof caller);
 assert(!AttachAI(base));
 memcpy(base+0x1179d3,q,sizeof q); assert(AttachAI(base));
 unsigned char restore[]={0x5f,0x5d,0x5b,0x83,0xc4,0x0c,0xc3};
 memcpy(base+0x117816,restore,sizeof restore);
 base[0x117b88]=0x5e; base[0x117b89]=0xc3;
 FlushInstructionCache(GetCurrentProcess(),base,0x520000);
 Overtime::PlayContext c{{},0,4,6,24,5,120,120,120};
 auto target=base+0x117b80;
 __asm {
  lea eax,c
  call target
 }
 assert(c.down==4 && c.quarter==5 && state[0x40]==4 && clock[0]==5);
 c.down=4;c.quarter=5;c.distance=7;
 __asm {
  lea eax,c
  call target
 }
 assert(c.down==4 && c.quarter==5);
 Store(state+0x40,3);
 c={{},0,3,1,11,5,120,120,120};
 __asm {
  lea eax,c
  call target
 }
 assert(c.down==3 && c.quarter==4 && state[0x40]==3 && clock[0]==5);
 Store(state+0x40,4);
 // The real offensive wrapper must consume the changed temporary context,
 // without modifying regulation, the clock or the authoritative down.
 opening.Observe(6,0,6,0);
 opening.Observe(0,0,7,0);
 opening.Observe(1,1,7,0);
 assert(opening.stage==Overtime::PossessionRules::Stage::ReplyDrive);
 Store(clock+0x24,2);
 state[0x48]=1;
 state[0x4c]=7;
 c={{},-7,4,30,88,5,2,2,2};
 __asm {
  lea eax,c
  call target
 }
 assert(c.down==3 && c.quarter==4 && c.seconds==60 && c.halfSeconds==60 && c.gameSeconds==60);
 assert(c.margin==-7 && c.distance==30 && c.toGoal==88);
 assert(state[0x40]==4 && clock[0]==5 && clock[0x24]==2);
 // Once the reply is tied, the same offense caller sees the stock context.
 opening.Observe(6,1,7,6);
 opening.Observe(0,1,7,7);
 assert(opening.stage==Overtime::PossessionRules::Stage::Stock);
 state[0x4e]=7;
 c={{},0,4,30,88,5,2,2,2};
 __asm {
  lea eax,c
  call target
 }
 assert(c.down==4 && c.quarter==5 && c.seconds==2);
return 0;
}
