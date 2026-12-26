#include <cassert>
#include <cstdio>
#include <cstring>
namespace Gameplay { void LogFormat(const wchar_t*,const char*,...) {} }
unsigned pending,queueSize,queries,days,attempts,passes,ticks,winner,successAt,timer,draws;
bool failRead,stalled,refetched,manual;
unsigned denied;
int query(void*,const char* sql,unsigned* result,unsigned lo=0,unsigned hi=0) {
    ++queries;
    if(failRead)return 1;
    if(std::strstr(sql,"ATSP")) {
        assert(!lo && hi==7);
        *result=pending;
    } else {
        assert(std::strstr(sql,"FOIS"));
        *result=queueSize;
    }
    return 0;
}
#include "../Source/MarketDeadline.inl"

// Stub the native transaction. Simulate insertion behind the cursor
// on every failed leader, including a repeated last-day timer reset.
void __cdecl NativePass() {
    ++passes;
    if(!days && timer>1)timer=1;
    if(!pending || stalled || --timer)return;
    ++attempts;
    // A successful offer in this scenario requires a cut. The stub
    // models the existing non-delegated branch refusing that cut.
    if(manual && attempts==successAt)++denied;
    if(attempts==successAt && !manual) {
        winner=attempts;
        pending=queueSize=0;
    } else {
        timer=2+draws++%3;
        pending=--queueSize ? 1u:0u;
        if(pending && refetched)--timer; // replacement ahead of this cursor
    }
}
using namespace Deadline;
__declspec(naked) void ClampStub() {
    __asm {
        push ebx
        push ebp
        call NativePass
        mov edi,1
        xor esi,esi
        jmp Closed
    }
}
__declspec(naked) void FinishStub() {
    __asm {
        inc ticks
        pop ebp
        pop ebx
        add esp,80h
        popad
        ret
    }
}
__declspec(naked) void RunDay() {
    __asm {
        pushad
        sub esp,80h
        mov eax,days
        mov [esp+60h],eax
        test eax,eax
        jnz ordinary
        jmp Start
    ordinary:
        jmp ClampStub
    }
}
void run(unsigned day,unsigned count,unsigned accepted) {
    days=day; queueSize=count; pending=count?1:0;
    timer=3; successAt=accepted;
    attempts=passes=ticks=winner=draws=queries=0;
    RunDay();
    assert(ticks==1);
}
int main() {
    clamp=reinterpret_cast<void*>(&ClampStub);
    finish=reinterpret_cast<void*>(&FinishStub);
    run(0,2,2); assert(winner==2 && passes==2 && draws==1 && !pending);
    run(0,4,0); assert(!winner && passes==4 && draws==4 && !pending);
    run(0,5,4); assert(winner==4 && passes==4 && draws==3);
    refetched=true;
    run(0,2,2); assert(winner==2 && passes==2 && draws==1);
    refetched=false;
    manual=true;
    run(0,2,2); assert(!winner && denied==1 && !pending && passes==2);
    manual=false;
    run(0,3,1); assert(winner==1 && passes==1);
    run(0,0,0); assert(!attempts && passes==1);
    run(1,3,2); assert(!queries && timer==2 && passes==1 && !attempts);
    run(255,3,2); assert(!queries && passes==1);
    failRead=true;
    run(0,2,2); assert(passes==1 && pending);
    failRead=false; stalled=true;
    run(0,3,0); assert(passes==2 && pending);
    std::puts("Deadline x86 cursor and fallback fixtures passed");
}
