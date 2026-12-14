#define WIN32_LEAN_AND_MEAN
#include "../Runtime/Diagnostics.h"
#include "PlaycallingAI.h"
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
bool modernAI=false;
void* contextOriginal=nullptr;
SRWLOCK stateLock=SRWLOCK_INIT;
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
    auto& lock=stateLock;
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
    AcquireSRWLockExclusive(&stateLock);
    struct Release { ~Release(){ReleaseSRWLockExclusive(&stateLock);} } release;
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
// The record builder takes ESI. Its two callers select offense and defense.
// Return to the original caller with the builder's register results intact.
void __cdecl ReviewCall(Overtime::PlayContext* call,const unsigned char* caller) {
    if (caller!=image+0x117b88 || !Writable(call,sizeof *call) || call->quarter!=5 ||
        !TryAcquireSRWLockExclusive(&stateLock)) return;
    Snapshot s{};
    const bool sampled=Sample(s) && s.quarter==5;
    const bool valid=sampled && overtimeClock && CurrentClock()==overtimeClock;
    const auto policy=valid ? Overtime::AdjustPlayCall(opening,s.possession,s.down,s.seconds,s.score0,s.score1,*call)
                            : Overtime::PlayPolicy::Native;
    // The menu can rebuild the same decision every frame. Log changes in
    // situation, not frames or clock ticks, and reserve room for the reply.
    struct CallTrace {
        unsigned possession, down, score0, score1;
        int yards, goal, margin, policy, decisionDown, decisionQuarter, lateClock;
    };
    static CallTrace previous{};
    static unsigned lines=0;
    const bool eligible=trace && valid && s.down>=1 && s.down<=4;
    const CallTrace next={s.possession,s.down,s.score0,s.score1,call->distance,call->toGoal,
        call->margin,static_cast<int>(policy),call->down,call->quarter,s.seconds<=15};
    const bool report=eligible && (previous.possession!=next.possession || previous.down!=next.down ||
        previous.score0!=next.score0 || previous.score1!=next.score1 || previous.yards!=next.yards ||
        previous.goal!=next.goal || previous.margin!=next.margin || previous.policy!=next.policy ||
        previous.decisionDown!=next.decisionDown || previous.decisionQuarter!=next.decisionQuarter ||
        previous.lateClock!=next.lateClock) && lines<256;
    if (report) { previous=next; ++lines; }
    ReleaseSRWLockExclusive(&stateLock);
    if (report) {
        constexpr const wchar_t* names[]={L"native",L"opening",L"winning-kick",L"tying-kick",L"must-go"};
        wchar_t line[240]{};
        swprintf_s(line,L"OT offense: %ls score=%u-%u poss=%u time=%u down=%u distance=%d goal=%d margin=%d decision Q=%d down=%d time=%d",
            names[static_cast<unsigned>(policy)],s.score0,s.score1,s.possession,s.seconds,s.down,
            call->distance,call->toGoal,call->margin,call->quarter,call->down,call->seconds);
        Gameplay::Log(line);
    }
}
__declspec(naked) void BuildContext() {
    __asm {
        call dword ptr [contextOriginal]
        pushfd
        pushad
        push dword ptr [esp+36]
        push esi
        call ReviewCall
        add esp,8
        popad
        popfd
        ret
    }
}

bool AttachAI(unsigned char* base) {
    constexpr unsigned char builder[]={0x83,0xec,0x0c,0x53,0x55,0x57,0xe8,0x95,0x1e,1,0};
    constexpr unsigned char offense[]={0x56,0x8b,0xf0,0xe8,0x88,0xfc,0xff,0xff,0xe8,0x23,0x1b,1,0};
    constexpr unsigned char quarter[]={0xe8,0xf8,0x0c,0xf1,0xff,0x6a,1,0x66,0x89,0x46,0x0c,0xe8,0x9d,0x0d,0xf1,0xff};
    if (!Readable(base+0x117810,0x380) ||
        std::memcmp(base+0x117810,builder,sizeof builder) ||
        std::memcmp(base+0x117b80,offense,sizeof offense) ||
        std::memcmp(base+0x1179d3,quarter,sizeof quarter)) return false;
    contextOriginal=base+0x117810;
    if (DetourTransactionBegin()!=NO_ERROR) return false;
    if (DetourUpdateThread(GetCurrentThread())!=NO_ERROR ||
        DetourAttach(&contextOriginal,reinterpret_cast<void*>(BuildContext))!=NO_ERROR) {
        DetourTransactionAbort();
        return false;
    }
    return DetourTransactionCommit()==NO_ERROR;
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
    if (!installed) {
        enabled=configured;
        trace=traceConfigured;
    }
    if (!enabled && !trace) return {ModuleStatus::Stock,L"overtime override disabled"};
    if (!installed && ctx.startup) {
        installed=Attach(ctx.image);
        if (installed && enabled && ctx.config.IsValue(L"Overtime",L"ModernAI",L"1")) {
            modernAI=AttachAI(ctx.image);
            Gameplay::Log(modernAI ? L"OT score-aware playcalling hook attached" :
                L"WARNING: OT AI hook unavailable; stock playcalling retained");
        }
    }
    if (installed && modernAI) return {ModuleStatus::Active,L"reply possession, clock cap and score-aware playcalling"};
    if (installed) return {ModuleStatus::Active,enabled
        ? L"reply possession and quarter-length clock (max 10:00)"
        : L"observation only; stock overtime behavior retained"};
    if (ctx.startup) return {ModuleStatus::Pending};
    return {ModuleStatus::Failed,L"validated overtime sites unavailable; stock rules retained"};
}
}
