#define MADDEN_IR_CAP_GUARD_TEST
#include "../Source/InjuryCapGuard.cpp"
#include <cassert>
#include <cstdarg>
#include <cstdio>
namespace InjuryCapGuard {
namespace {
unsigned actual=1014, expectedId=740, calls=0, nativeCalls=0, seenClub=0, seenId=0;
int queryRc=0;
int __cdecl StubQuery(void*,const char* sql,...) {
    assert(std::strcmp(sql,member)==0);
    va_list a;va_start(a,sql);
    unsigned* v=va_arg(a,unsigned*);
    const unsigned id=va_arg(a,unsigned);
    va_end(a);
    assert(id==expectedId);
    ++calls;*v=actual;return queryRc;
}
int __cdecl StockIR(unsigned id,unsigned club) {++nativeCalls;seenId=id;seenClub=club;return 0;}
// Emulate the exact live stack layout. The original continuation checks
// a preserved sentinel register and original flags as well as the route.
__declspec(naked) void AcceptFixture() {
    __asm {
        jnc invalid_accept
        cmp ecx,012345678h
        jne invalid_accept
        mov eax,1
        add esp,8e4h
        ret
    invalid_accept:
        mov eax,2
        add esp,8e4h
        ret
    }
}
__declspec(naked) void SkipFixture() {
    __asm {
        jnc invalid_skip
        cmp ecx,012345678h
        jne invalid_skip
        xor eax,eax
        add esp,8e4h
        ret
    invalid_skip:
        mov eax,2
        add esp,8e4h
        ret
    }
}
__declspec(naked) int __cdecl Fixture(unsigned, unsigned) {
    __asm {
        sub esp,8e4h
        mov eax,[esp+8e8h]
        mov [esp+24h],eax
        mov eax,[esp+8ech]
        mov [esp+8e0h],eax
        mov ecx,012345678h
        stc
        jmp BeforeAppend
    }
}
}
int Run() {
    query=StubQuery;placeIR=StockIR;
    appendNative=reinterpret_cast<void*>(&AcceptFixture);
    fetchNext=reinterpret_cast<void*>(&SkipFixture);
    // Actual archived Bergeron: retired TGID1014, ATL13; reject before
    // candidate accounting/IR commitment. Actual archived Simpson same case.
    assert(Fixture(740,13)==0);assert(Commit(740,13)==rejected&&nativeCalls==0);
    expectedId=661;actual=12; // Hurts: legitimate PHI IR remains native.
    assert(Fixture(661,12)==1);assert(Commit(661,12)==0&&nativeCalls==1&&seenId==661&&seenClub==12);
    assert(Fixture(661,13)==0);assert(Commit(661,13)==rejected&&nativeCalls==1);
    actual=1009;assert(Fixture(661,12)==0);assert(Commit(661,12)==rejected);
    actual=12;queryRc=0x14;assert(Fixture(661,12)==0);assert(Commit(661,12)==rejected);
    queryRc=0;const unsigned prior=calls;
    assert(Fixture(0x7fff,12)==0&&Fixture(661,32)==0&&calls==prior);
    assert(Commit(661,32)==rejected&&nativeCalls==1);
    std::puts("Injury cap guard: native stack routing and IR membership regressions PASS.");
    return 0;
}
}
int main(){return InjuryCapGuard::Run();}
