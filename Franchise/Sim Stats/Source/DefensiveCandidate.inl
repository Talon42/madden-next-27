// Included only in the isolated PassingTrial translation unit.
#include "DefensivePolicy.h"
#include "CoachPhilosophyDisplay.h"

namespace SimDefenseCandidate {
namespace {

struct Coach {
    const unsigned char* team;
    int focus;
    int pressure;
};
thread_local Coach coaches[2]{};
thread_local const unsigned char* pocketGame = nullptr;
thread_local int pocketShift = 0;
const unsigned char* quickGame = nullptr;
bool enabled = false;
std::uintptr_t loaderResume, runCaller, runYes, runNo, pocketYes, pocketNo;
std::uintptr_t intYes, intNo, labelLow, labelHigh, labelResume;

template<class T> T Read(const unsigned char* data, unsigned offset) {
    T value;
    std::memcpy(&value, data + offset, sizeof(value));
    return value;
}

void __cdecl Record(const unsigned char* team, int result) {
    for (unsigned side = 0; side != 2; ++side) {
        if (team != quickGame + 0x24 + side * 0x251c) continue;
        const int focus = Read<int>(team, 0x34);
        const int pressure = Read<int>(team, 0x38);
        coaches[side] = {team, result == 0 && focus >= 0 && focus <= 100 ? focus : 50,
                             result == 0 && pressure >= 0 && pressure <= 100 ? pressure : 50};
    }
}

Coach Current(const unsigned char* game) {
    if (!enabled || game != quickGame || Read<unsigned>(game, 0x4a6c) > 3) return {};
    const auto defense = Read<unsigned>(game, 0x4a68);
    const auto offense = Read<unsigned>(game, 0x4a64);
    if (offense > 1 || defense > 1 || offense == defense ||
        coaches[defense].team != game + 0x24 + defense * 0x251c) return {};
    return coaches[defense];
}

int __cdecl RunThreshold(const unsigned char* game, int raw, std::uintptr_t caller,
                         unsigned iteration, const unsigned char* carrier) {
    if (caller != runCaller || iteration != 0 || !carrier) return raw;
    const auto coach = Current(game);
    if (!coach.team) return raw;
    // Native has already consumed this hydrated actor. Keep QB, nonstandard
    // carrier positions, special callers and all repeated loops stock.
    const unsigned pos = Read<unsigned>(carrier,4);
    return pos >= 1 && pos <= 4 ? DefensivePolicy::Run(raw,coach.focus) : raw;
}

int __cdecl CompletionThreshold(const unsigned char* game, int raw) {
    const auto coach = Current(game);
    return coach.team ? DefensivePolicy::Complete(raw, coach.focus) : raw;
}

int __cdecl PocketThreshold(const unsigned char* game, int raw) {
    const auto coach = Current(game);
    const int modified = coach.team ? DefensivePolicy::Pocket(raw, coach.pressure) : raw;
    pocketGame = coach.team ? game : nullptr;
    pocketShift = raw - modified;
    return modified;
}

int __cdecl InterceptionThreshold(const unsigned char* game, int raw) {
    const auto coach = Current(game);
    return coach.team ? DefensivePolicy::Turnover(raw, coach.pressure) : raw;
}

int __cdecl CompletionGain(const unsigned char* game, int raw) {
    if (game != pocketGame) return raw;
    pocketGame = nullptr;
    return Current(game).team ? DefensivePolicy::LongGain(raw, Read<int>(game, 0x4a84), pocketShift) : raw;
}

// SQL result EAX and the unconverted fields are still live here.
__declspec(naked) void Loader() {
    __asm {
        pushfd
        pushad
        push eax
        push esi
        call Record
        add esp,8
        popad
        popfd
        mov ecx,[esi+2ch]
        imul ecx,ecx,0ffh
        jmp dword ptr [loaderResume]
    }
}

// 408F4E: original ECX draw, EAX threshold. The native local iteration
// counter at ESP+30h starts zero and increments before a repeated visit.
__declspec(naked) void RunGate() {
    __asm {
        pushad
        mov eax,[esp+1ch]
        mov edx,[esp+58h]
        mov ecx,[esp+5ch]
        mov ebx,[esp+50h]
        mov esi,[esp+8]
        push esi
        push ebx
        push edx
        push eax
        push ecx
        call RunThreshold
        add esp,14h
        cmp [esp+18h],eax
        popad
        jl normal
        jmp dword ptr [runNo]
    normal:
        jmp dword ptr [runYes]
    }
}

__declspec(naked) void PocketGate() {
    __asm {
        add esp,8
        pushad
        push edi
        push esi
        call PocketThreshold
        add esp,8
        cmp [esp+1ch],eax
        popad
        jl clean
        jmp dword ptr [pocketNo]
    clean:
        jmp dword ptr [pocketYes]
    }
}

__declspec(naked) void IntGate() {
    __asm {
        add esp,8
        pushad
        push edi
        push esi
        call InterceptionThreshold
        add esp,8
        cmp [esp+1ch],eax
        popad
        jl picked
        jmp dword ptr [intNo]
    picked:
        jmp dword ptr [intYes]
    }
}

// All SQL-success and invalid-offense description paths share this stack
// frame. The separate non-franchise return never enters this seam.
__declspec(naked) void DefenseLabel() {
    __asm {
        mov ecx,[esp+1ch]
        mov eax,[esp+18h]
        test ecx,ecx
        jl outside_low
        cmp ecx,32h
        jg outside_high
        jmp dword ptr [labelResume]
    outside_low:
        jmp dword ptr [labelLow]
    outside_high:
        jmp dword ptr [labelHigh]
    }
}


// Exact 558930 post-franchise-SQL seam. Stock default copies and prefix
// strings are preserved; only the final two text descriptors differ.
// Fallback executes the original two instructions and rest of stock path,
// including the existing defense correction at 558A5E.
std::uintptr_t philosophyResume, philosophyEpilogue, philosophyCopy;
const char *philosophyTitle, *philosophyBlank, *philosophyOffense, *philosophyDefense;
bool WritableText(char* p, unsigned cap) {
    if (!p || !cap) return false;
    MEMORY_BASIC_INFORMATION mbi{};
    if (!VirtualQuery(p,&mbi,sizeof mbi) || mbi.State!=MEM_COMMIT ||
        (mbi.Protect&(PAGE_GUARD|PAGE_NOACCESS))) return false;
    const DWORD protection=mbi.Protect&0xffu;
    if (protection!=PAGE_READWRITE && protection!=PAGE_WRITECOPY &&
        protection!=PAGE_EXECUTE_READWRITE && protection!=PAGE_EXECUTE_WRITECOPY) return false;
    const auto off=reinterpret_cast<std::uintptr_t>(p)-reinterpret_cast<std::uintptr_t>(mbi.BaseAddress);
    return cap<=mbi.RegionSize && off<=mbi.RegionSize-cap;
}
char* __cdecl RenderPhilosophy(const std::uint32_t* frame, int sqlResult) {
    // ESP immediately after 55892B call: 8 SQL args, 4 preserved registers,
    // COTA/COTR/CDTA/CDTR, return, TGID, 8 output pointers, capacity.
    const auto oa=static_cast<int>(frame[12]),ot=static_cast<int>(frame[13]);
    const auto da=static_cast<int>(frame[14]),dt=static_cast<int>(frame[15]);
    const unsigned cap=frame[26];
    if(!CoachPhilosophyDisplay::Eligible(sqlResult,ot,oa,dt,da,cap))return nullptr;
    char* out[8]{};
    for(unsigned i=0;i<8;++i) {
        out[i]=reinterpret_cast<char*>(frame[18+i]);
        if(!WritableText(out[i],cap))return nullptr;
        const auto p=reinterpret_cast<std::uintptr_t>(out[i]);
        for(unsigned j=0;j<i;++j){
            const auto q=reinterpret_cast<std::uintptr_t>(out[j]);
            if ((p>=q ? p-q : q-p)<cap) return nullptr;
        }
    }
    using Copy=char*(__cdecl*)(char*,const char*,unsigned);
    const auto copy=reinterpret_cast<Copy>(philosophyCopy);
    copy(out[0],philosophyTitle,cap);
    for(unsigned i=1;i<8;++i)copy(out[i],philosophyBlank,cap);
    copy(out[2],philosophyOffense,cap);
    copy(out[3],CoachPhilosophyDisplay::Offense(ot,oa),cap);
    copy(out[5],philosophyDefense,cap);
    return copy(out[6],CoachPhilosophyDisplay::Defense(dt,da),cap);
}
__declspec(naked) void PhilosophyLabel() {
    __asm {
        pushfd
        pushad
        mov edx,[esp+0ch]
        add edx,4
        push eax
        push edx
        call RenderPhilosophy
        add esp,8
        test eax,eax
        jz fallback
        mov [esp+1ch],eax
        popad
        popfd
        add esp,20h
        jmp dword ptr [philosophyEpilogue]
    fallback:
        popad
        popfd
        mov esi,[esp+68h]
        mov ecx,[esp+48h]
        jmp dword ptr [philosophyResume]
    }
}


struct Site {
    unsigned rva;
    unsigned size;
    const unsigned char* expected;
    void (*hook)();
};

bool MatchAnchor(unsigned char* image, const void* address, const void* expected, std::size_t length) {
    MEMORY_BASIC_INFORMATION region{};
    if (!VirtualQuery(address,&region,sizeof region) || region.AllocationBase != image ||
        region.State != MEM_COMMIT || (region.Protect & (PAGE_NOACCESS | PAGE_GUARD))) return false;
    const auto offset = reinterpret_cast<std::uintptr_t>(address) -
                        reinterpret_cast<std::uintptr_t>(region.BaseAddress);
    return length <= region.RegionSize && offset <= region.RegionSize-length &&
           std::memcmp(address, expected, length) == 0;
}

bool Install(unsigned char* image) {
    constexpr unsigned char loader[]{0x8b,0x4e,0x2c,0x69,0xc9,0xff,0,0,0};
    constexpr unsigned char run[]{0x3b,0xc8,0x0f,0x8d,0xeb,0x02,0x00,0x00};
    constexpr unsigned char initialStock[]{0x83,0xc4,8,0x3b,0xc7,0x7c,0x2a};
    constexpr unsigned char runInit[]{0x83,0xec,0x28,0x8b,0x44,0x24,0x30,0x33,0xc9,0x89,0x4c,0x24,0x20,0x89,0x4c,0x24,0x10};
    constexpr unsigned char runLoop[]{0x8b,0x7c,0x24,0x30,0x8b,0xd8,0xa1,0x10,0x6a,0x8e,0x00,0x68,0x00,0x01,0x00,0x00,0x47,0x50,0x89,0x5c,0x24,0x1c,0x89,0x7c,0x24,0x38};
    constexpr unsigned char nonQb[]{0x3b,0xc5,0x0f,0x85,0x55,0x01,0x00,0x00};
    constexpr unsigned char pocket[]{0x83,0xc4,8,0x3b,0xc7,0x0f,0x8d,0xf3,0x0b,0,0};
    constexpr unsigned char interception[]{0x83,0xc4,8,0x3b,0xc7,0x0f,0x8d,0x1e,1,0,0};
    constexpr unsigned char philosophy[]{0x8b,0x74,0x24,0x68,0x8b,0x4c,0x24,0x48};
    constexpr unsigned char philosophySql[]{0xe8,0x80,0xd5,0x15,0x00};
    constexpr unsigned char philosophySink[]{0x8b,0x44,0x24,0x04,0x57,0x8b,0x7c,0x24,0x10};
    constexpr unsigned char label[]{0x85,0xc9,0x7c,0x6e,0x83,0xf9,0x32,0x7f,0x69};
    constexpr unsigned char pocketBase[]{223};
    constexpr unsigned char loaderCall[]{0xe8,0xe9,0xda,0x2a,0};
    constexpr unsigned char ordinaryCall[]{0xe8,0x06,0xe0,0xff,0xff};
    Site sites[] = {{0x83c7,sizeof loader,loader,Loader}, {0x8f4e,sizeof run,run,RunGate},
                    {0x94d2,sizeof pocket,pocket,PocketGate}, {0x9df4,sizeof interception,interception,IntGate},
                    {0x158a5e,sizeof label,label,DefenseLabel}, {0x158930,sizeof philosophy,philosophy,PhilosophyLabel}};
    if (!MatchAnchor(image,image+0x896b,initialStock,sizeof initialStock) ||
        !MatchAnchor(image,image+0x8650,runInit,sizeof runInit) ||
        !MatchAnchor(image,image+0x8f6a,runLoop,sizeof runLoop) ||
        !MatchAnchor(image,image+0x8cb3,nonQb,sizeof nonQb) ||
        !MatchAnchor(image,image+0x94b8,pocketBase,sizeof pocketBase) ||
        !MatchAnchor(image,image+0x83c2,loaderCall,sizeof loaderCall) ||
        !MatchAnchor(image,image+0xa645,ordinaryCall,sizeof ordinaryCall)) return false;
    if (!MatchAnchor(image,image+0x15892b,philosophySql,sizeof philosophySql) ||
        !MatchAnchor(image,image+0x28ead0,philosophySink,sizeof philosophySink))return false;
    for (const auto& site : sites)
        if (!MatchAnchor(image,image+site.rva,site.expected,site.size)) return false;

    const auto base = reinterpret_cast<std::uintptr_t>(image);
    quickGame = image + 0x4e6a20;
    loaderResume = base+0x83d0;
    runCaller = base+0xa64a; runYes = base+0x8f56; runNo = base+0x9241;
    pocketYes = base+0x94dd; pocketNo = base+0xa0d0;
    intYes = base+0x9dff; intNo = base+0x9f1d;
    labelLow = base+0x158ad0; labelHigh = labelLow; labelResume = base+0x158a67;
    philosophyResume=base+0x158938;philosophyEpilogue=base+0x158b33;
    philosophyCopy=base+0x28ead0;
    philosophyTitle=reinterpret_cast<const char*>(base+0x41cc34);
    philosophyBlank=reinterpret_cast<const char*>(base+0x40bb18);
    philosophyOffense=reinterpret_cast<const char*>(base+0x41cba8);
    philosophyDefense=reinterpret_cast<const char*>(base+0x41cb54);
    // Sites on the same 4K page share one protection acquisition. The
    // installer must run at startup before these paths can run concurrently.
    unsigned pages[6]{};
    DWORD old[6]{};
    unsigned count = 0;
    for (const auto& site : sites) {
        const unsigned page = site.rva & ~0xfffu;
        bool found = false;
        for (unsigned i = 0; i < count; ++i) if (pages[i] == page) found = true;
        if (!found) pages[count++] = page;
    }
    DWORD unused;
    unsigned acquired = 0;
    while (acquired < count && VirtualProtect(image+pages[acquired],4096,PAGE_EXECUTE_READWRITE,&old[acquired]))
        ++acquired;
    bool ok = acquired == count;
    if (ok) {
        for (const auto& site : sites) {
            auto* dst = image + site.rva;
            const auto delta = static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(site.hook)
                                                         - (base+site.rva+5));
            dst[0] = 0xe9;
            std::memcpy(dst+1,&delta,4);
            std::memset(dst+5,0x90,site.size-5);
            std::uint32_t readback;
            std::memcpy(&readback,dst+1,4);
            ok = (dst[0] == 0xe9 && readback == delta &&
                  FlushInstructionCache(GetCurrentProcess(),dst,site.size) != FALSE) && ok;
        }
        if (!ok) {
            for (const auto& site : sites) {
                std::memcpy(image+site.rva,site.expected,site.size);
                FlushInstructionCache(GetCurrentProcess(),image+site.rva,site.size);
            }
        }
    }
    for (unsigned i = 0; i < acquired; ++i)
        ok = (VirtualProtect(image+pages[i],4096,old[i],&unused) != FALSE) && ok;

    if (!ok && acquired == count) {
        for (unsigned i = 0; i < count; ++i) {
            if (!VirtualProtect(image+pages[i],4096,PAGE_EXECUTE_READWRITE,&unused)) continue;
            for (const auto& site : sites) {
                if ((site.rva & ~0xfffu) != pages[i]) continue;
                std::memcpy(image+site.rva,site.expected,site.size);
                FlushInstructionCache(GetCurrentProcess(),image+site.rva,site.size);
            }
            VirtualProtect(image+pages[i],4096,old[i],&unused);
        }
    }
    enabled = ok;
    return ok;
}
}
}
