#define WIN32_LEAN_AND_MEAN
#include "../Runtime/Diagnostics.h"
#include "PossessionRules.h"
#include "OvertimeRules.h"
#include <detours.h>
#include <cstring>
#include <cwchar>

namespace {
using Clock = unsigned (__cdecl*)(unsigned);
using Advance = void (__cdecl*)();
void* clockOriginal=nullptr;
void* advanceOriginal=nullptr;
const unsigned char* image=nullptr;
bool installed=false;
bool enabled=false, trace=false;
Overtime::PossessionRules opening;
unsigned char* overtimeClock=nullptr;
unsigned nominalBefore=0;
bool endSuppressed=false;

bool Readable(const void* address, size_t n) {
    MEMORY_BASIC_INFORMATION region{};
    if (!address || !VirtualQuery(address,&region,sizeof region) ||
        region.State!=MEM_COMMIT || (region.Protect & (PAGE_GUARD|PAGE_NOACCESS))) return false;
    const auto protect=region.Protect & 0xff;
    if (protect!=PAGE_READONLY && protect!=PAGE_READWRITE && protect!=PAGE_WRITECOPY &&
        protect!=PAGE_EXECUTE_READ && protect!=PAGE_EXECUTE_READWRITE &&
        protect!=PAGE_EXECUTE_WRITECOPY) return false;
    const auto p=reinterpret_cast<ULONG_PTR>(address);
    const auto start=reinterpret_cast<ULONG_PTR>(region.BaseAddress);
    return p>=start && p-start<region.RegionSize && n<=region.RegionSize-(p-start);
}

struct Snapshot {
    unsigned quarter, seconds, nominal, flags, down, possession, score0, score1;
};
template<typename T> T Value(const unsigned char* p) {
    T result{};
    std::memcpy(&result,p,sizeof result);
    return result;
}
unsigned char* CurrentClock() {return Value<unsigned char*>(image+0x4ed0d0);}

bool Writable(const void* address,size_t n) {
    MEMORY_BASIC_INFORMATION region{};
    if (!Readable(address,n) || !VirtualQuery(address,&region,sizeof region)) return false;
    const auto protect=region.Protect & 0xff;
    return protect==PAGE_READWRITE || protect==PAGE_WRITECOPY;
}
void Store(unsigned char* p,unsigned value) {std::memcpy(p,&value,sizeof value);}

bool Sample(Snapshot& s) {
    // Fixed process-image slots already gated by the exact supported executable.
    const auto* c=CurrentClock();
    const auto* p=Value<const unsigned char*>(image+0x510a20);
    if (!Readable(c,0x84) || !Readable(p,0x50)) return false;
    s={Value<unsigned>(c),Value<unsigned>(c+0x24),Value<unsigned>(c+0x28),
        Value<unsigned>(c+0x7c),Value<unsigned>(p+0x40),p[0x48],
        Value<unsigned short>(p+0x4c),Value<unsigned short>(p+0x4e)};
    return true;
}

void Log(const wchar_t* label,const Snapshot& s,unsigned result) {
    wchar_t line[240]{};
    if (swprintf_s(line,L"OT trace %ls: Q=%u time=%u nominal=%u down=%u poss=%u score=%u-%u flags=0x%x result=0x%x",
        label,s.quarter,s.seconds,s.nominal,s.down,s.possession,s.score0,s.score1,s.flags,result)>0)
        Gameplay::Log(line);
}

unsigned __cdecl ObserveClock(unsigned ticks) {
    auto result=reinterpret_cast<Clock>(clockOriginal)(ticks);
    Snapshot curr{};
    if (!Sample(curr) || curr.quarter!=5) return result;
    static SRWLOCK lock=SRWLOCK_INIT;
    if (!TryAcquireSRWLockExclusive(&lock)) return result;
    struct Unlock { SRWLOCK* lock; ~Unlock(){ReleaseSRWLockExclusive(lock);} } unlock{&lock};
    if (enabled && CurrentClock()==overtimeClock && curr.seconds &&
        opening.Observe(curr.down,curr.possession,curr.score0,curr.score1) &&
        (result & 1u) && (curr.flags & 1u) && Writable(overtimeClock+0x7c,sizeof(unsigned))) {
        if (trace && !endSuppressed) Log(L"protected possession end flag withheld",curr,result);
        endSuppressed=true;
        curr.flags &= ~1u;
        Store(overtimeClock+0x7c,curr.flags);
        result &= ~1u;
    }
    static unsigned lines=0;
    if (!trace || lines>=256) return result;
    static Snapshot previous{};
    static unsigned lastResult=0;
    static bool seen=false;
    if (!seen || previous.down!=curr.down || previous.possession!=curr.possession ||
        previous.score0!=curr.score0 || previous.score1!=curr.score1 ||
        previous.flags!=curr.flags || lastResult!=result || (!curr.seconds && previous.seconds)) {
        Log(L"clock",curr,result);
        ++lines;
        previous=curr;
        lastResult=result;
        seen=true;
    }
    return result;
}
void __cdecl ObserveAdvance() {
    Snapshot before{}, after{};
    const bool haveBefore=Sample(before);
    reinterpret_cast<Advance>(advanceOriginal)();
    if (haveBefore && Sample(after) && (before.quarter>=4 || after.quarter>=5)) {
        if (enabled && before.quarter==4 && before.seconds==0 && after.quarter==5 &&
            before.score0==before.score1 && after.score0==after.score1 &&
            after.seconds && after.seconds==after.nominal) {
            auto* c=CurrentClock();
            if (Writable(c,0x84)) {
                opening.Begin(after.score0);
                endSuppressed=false;
                overtimeClock=c;
                nominalBefore=after.nominal;
                const auto length=Overtime::RegularPeriodSeconds(after.nominal);
                if (length<after.nominal) {
                    Store(c+0x24,length);
                    Store(c+0x28,length);
                    Sample(after);
                }
                if (trace) Log(L"rules armed with 10-minute clock cap",after,0);
            }
        } else if (enabled && overtimeClock && after.quarter!=5) {
            auto* c=CurrentClock();
            if(c==overtimeClock && Writable(c,0x84) &&
                nominalBefore>Overtime::PeriodSeconds(Overtime::Mode::Regular) &&
                after.nominal==Overtime::RegularPeriodSeconds(nominalBefore))
                Store(c+0x28,nominalBefore);
            overtimeClock=nullptr;
            opening={};
        }
        if (trace) { Log(L"period-before",before,0); Log(L"period-after",after,0); }
    }
}
bool Attach(unsigned char* base) {
    constexpr unsigned char clockBytes[]={0x8b,0x0d,0xd0,0xd0,0x8e,0x00,0x8b,0x51,0x1c,0x53,0x8b,0x5c,0x24,0x08};
    constexpr unsigned char advanceBytes[]={0x51,0x53,0x55,0x56,0x57,0x6a,0x01,0xbb,0xff,0x00,0x00,0x00};
    constexpr unsigned char endBytes[]={0xa1,0xd0,0xd0,0x8e,0x00,0x85,0xc0,0x74,0x21,0x83,0x38,0x05,0x75,0x1c};
    constexpr unsigned char durationBytes[]={0xe8,0x9d,0x3f,0xf0,0xff,0x50,0x6a,0x01,0xe8,0x45,0x3f,0xf0,0xff};
    if (enabled && (!Readable(base+0x288e7,sizeof endBytes) ||
        !Readable(base+0x1247fe,sizeof durationBytes) ||
        std::memcmp(base+0x288e7,endBytes,sizeof endBytes) ||
        std::memcmp(base+0x1247fe,durationBytes,sizeof durationBytes))) return false;
    auto* clock=base+0x28810;
    auto* advance=base+0x1245c0;
    if (!Readable(clock,sizeof clockBytes) || !Readable(advance,sizeof advanceBytes) ||
        std::memcmp(clock,clockBytes,sizeof clockBytes) ||
        std::memcmp(advance,advanceBytes,sizeof advanceBytes)) return false;
    image=base;
    clockOriginal=clock;
    advanceOriginal=advance;
    if (DetourTransactionBegin()!=NO_ERROR) return false;
    if (DetourUpdateThread(GetCurrentThread())!=NO_ERROR ||
        DetourAttach(&clockOriginal,reinterpret_cast<void*>(ObserveClock))!=NO_ERROR ||
        DetourAttach(&advanceOriginal,reinterpret_cast<void*>(ObserveAdvance))!=NO_ERROR) {
        DetourTransactionAbort();
        return false;
    }
    return DetourTransactionCommit()==NO_ERROR;
}
}

namespace Overtime {
Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& ctx) {
    using Gameplay::ModuleStatus;
    if (ctx.version!=Gameplay::GameVersion::UsPatch6) return {ModuleStatus::Unsupported};
    // Startup-only: toggling midgame could strand a protected reply drive.
    static const bool configured=ctx.config.IsValue(L"Overtime",L"Enabled",L"1");
    static const bool traceConfigured=ctx.config.IsValue(L"Overtime",L"Trace",L"1");
    if (!installed) { enabled=configured; trace=traceConfigured; }
    if (!enabled && !trace) return {ModuleStatus::Stock,L"overtime override disabled"};
    if (!installed && ctx.startup) installed=Attach(ctx.image);
    if (installed) return {ModuleStatus::Active,enabled
        ? L"reply possession and quarter-length clock (max 10:00)"
        : L"observation only; stock overtime behavior retained"};
    if (ctx.startup) return {ModuleStatus::Pending};
    return {ModuleStatus::Failed,L"validated overtime sites unavailable; stock rules retained"};
}
}
