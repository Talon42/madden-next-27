#include <cassert>
#include <cstdio>
#include <array>
#include <cstdarg>
#include "../Source/CoachPersonalityTrial.cpp"
#include "../Source/PassingTrial.cpp"

namespace Gameplay {
void LogFormat(const wchar_t*,const char*,...) {}
void LogComponent(const wchar_t*,const wchar_t*) {}
}

namespace {
unsigned captureN=0;
std::uint32_t captured[46]{};

std::uint32_t __cdecl CaptureSql(std::uint32_t db,const char* query,...) {
    assert(db==7 && query);
    va_list args;
    va_start(args,query);
    for(unsigned i=0;i<captureN;++i) captured[i]=va_arg(args,std::uint32_t);
    va_end(args);
    return 0x12c0;
}

unsigned InvokeInsert(void (*wrapper)(),const unsigned* words,unsigned count) {
    unsigned result;
    __asm {
        mov ecx,count
        mov eax,words
    next:
        dec ecx
        push [eax+ecx*4]
        test ecx,ecx
        jnz next
        call wrapper
        mov ecx,count
        lea esp,[esp+ecx*4]
        mov result,eax
    }
    return result;
}

void TestInsert() {
    using namespace CoachPersonalityTrial;
    gSql=reinterpret_cast<std::uintptr_t>(&CaptureSql);
    std::array<unsigned,46> in{};
    for(unsigned i=0;i<in.size();++i) in[i]=0x751000+i;
    in[0]=7; in[1]=1; in[2]=reinterpret_cast<unsigned>("T.Kay"); in[3]=34;
    captureN=44;
    assert(InvokeInsert(Retired,in.data(),46)==0x12c0);
    const unsigned retiredDefense=DefensivePolicy::NewCoach(34,"T.Kay");
    for(unsigned i=0;i<captureN;++i) {
        const unsigned entryOffset=(i+3)*4;
        unsigned expected=in[i+2];
        if(entryOffset==0x98) expected=CoachPersonality::Aggression(34,"T.Kay");
        if(entryOffset==0x9c) expected=CoachPersonality::PassShare(34,"T.Kay");
        if(entryOffset==0xa0) expected=retiredDefense&255;
        if(entryOffset==0xa4) expected=retiredDefense>>8;
        if(entryOffset==0xa8) expected=CoachPersonality::CarryShare(34,"T.Kay");
        assert(captured[i]==expected);
    }
    in[2]=34;
    captureN=23;
    assert(InvokeInsert(Created,in.data(),24)==0x12c0);
    const unsigned createdDefense=DefensivePolicy::NewCoach(34,nullptr);
    for(unsigned i=0;i<22;++i) {
        const unsigned entryOffset=(i+3)*4;
        unsigned expected=in[i+2];
        if(entryOffset==0x50) expected=CoachPersonality::Aggression(34,nullptr);
        if(entryOffset==0x54) expected=CoachPersonality::PassShare(34,nullptr);
        if(entryOffset==0x58) expected=createdDefense&255;
        if(entryOffset==0x5c) expected=createdDefense>>8;
        assert(captured[i]==expected);
    }
    assert(captured[22]==static_cast<unsigned>(CoachPersonality::CarryShare(34,nullptr)));
    assert(InvokeInsert(Created,in.data(),24)==0x12c0);
    assert(captured[(0x58/4)-3]==(createdDefense&255) && captured[(0x5c/4)-3]==(createdDefense>>8));
}

unsigned char* fixture;
std::uintptr_t entry;
std::uintptr_t originalCaller;
const unsigned char* sim;
unsigned nPops, controlValue, drawValue, threshold, labelRun, labelAgg;
unsigned observedDraw, observedThreshold, observedPointer, observedRoute;

__declspec(naked) void Probe() {
    __asm {
        push ebx
        push ebp
        push esi
        push edi
        sub esp,60h
        mov edx,[originalCaller]
        mov [esp+34h],edx
        mov edx,[sim]
        mov [esp+38h],edx
        mov edx,[labelAgg]
        mov [esp+14h],edx
        mov edx,[labelRun]
        mov [esp+18h],edx
        mov eax,[drawValue]
        mov edi,[threshold]
        mov esi,[sim]
        mov ebx,0a1b2c3d4h
        mov ebp,0f1e2d3c4h
        push offset done
        cmp [nPops],0
        je jump_site
        push 0cafebabeh
        push 0deadbeefh
    jump_site:
        jmp dword ptr [entry]
    done:
        mov [observedDraw],eax
        mov [observedThreshold],edi
        mov [observedPointer],esi
        mov [observedRoute],ecx
        cmp ebx,0a1b2c3d4h
        jne bad
        cmp ebp,0f1e2d3c4h
        jne bad
        add esp,60h
        pop edi
        pop esi
        pop ebp
        pop ebx
        ret
    bad:
        int 3
    }
}
unsigned loopIteration=0;
alignas(4) unsigned char carrier[32]{};
unsigned lastRaw=0,lastDraw=0,lastEdi=0,lastEsi=0,lastEbp=0,lastEbx=0;
__declspec(naked) void LaterProbe() {
    __asm {
        push ebx
        push ebp
        push esi
        push edi
        sub esp,60h
        mov edx,[originalCaller]
        mov [esp+34h],edx
        mov edx,[sim]
        mov [esp+38h],edx
        mov edx,[loopIteration]
        mov [esp+2ch],edx
        mov eax,[threshold]
        mov ecx,[drawValue]
        mov ebp,offset carrier
        mov esi,[sim]
        mov ebx,0a1b2c3d4h
        mov edi,0f1e2d3c4h
        push offset done
        jmp dword ptr [entry]
    done:
        mov [lastRaw],eax
        mov [lastDraw],ecx
        mov [lastEdi],edi
        mov [lastEsi],esi
        mov [lastEbp],ebp
        mov [lastEbx],ebx
        add esp,60h
        pop edi
        pop esi
        pop ebp
        pop ebx
        ret
    }
}
void LaterRoute(unsigned rva,unsigned id) {
    auto* dst=fixture+rva;
    dst[0]=0xc7;dst[1]=5;
    const auto at=reinterpret_cast<unsigned>(&observedRoute);
    std::memcpy(dst+2,&at,4);
    std::memcpy(dst+6,&id,4);
    dst[10]=0xc3;
}
void CheckLater(unsigned value,unsigned limit,unsigned expectedRoute) {
    drawValue=value;threshold=limit;
    entry=reinterpret_cast<std::uintptr_t>(fixture+0x8f4e);
    LaterProbe();
    assert(observedRoute==expectedRoute && lastDraw==value && lastRaw==limit);
    assert(lastEdi==0xf1e2d3c4u && lastEsi==reinterpret_cast<unsigned>(sim) &&
           lastEbp==reinterpret_cast<unsigned>(carrier) && lastEbx==0xa1b2c3d4u);
}
void Put(unsigned rva, std::initializer_list<unsigned char> bytes) {
    std::memcpy(fixture+rva,bytes.begin(),bytes.size());
}
void Route(unsigned rva,unsigned char id) {
    Put(rva,{0xb9,id,0,0,0,0xc3});
}
void Dword(unsigned char* data,unsigned offset,unsigned value) {
    std::memcpy(data+offset,&value,4);
}
void Check(unsigned rva,unsigned value,unsigned limit,unsigned expectedRoute) {
    nPops=1; drawValue=value; threshold=limit;
    entry=reinterpret_cast<std::uintptr_t>(fixture+rva);
    Probe();
    assert(observedRoute==expectedRoute && observedDraw==value &&
           observedThreshold==limit && observedPointer==reinterpret_cast<std::uintptr_t>(sim));
}
}
int main() {
    TestInsert();
    fixture=static_cast<unsigned char*>(VirtualAlloc(nullptr,0x500000,MEM_COMMIT|MEM_RESERVE,PAGE_EXECUTE_READWRITE));
    assert(fixture);
    Put(0x83c2,{0xe8,0xe9,0xda,0x2a,0,0x8b,0x4e,0x2c,0x69,0xc9,0xff,0,0,0});
    Put(0x896b,{0x83,0xc4,8,0x3b,0xc7,0x7c,0x2a});
    Put(0x8f4e,{0x3b,0xc8,0x0f,0x8d,0xeb,0x02,0x00,0x00});
    Put(0x8650,{0x83,0xec,0x28,0x8b,0x44,0x24,0x30,0x33,0xc9,0x89,0x4c,0x24,0x20,0x89,0x4c,0x24,0x10});
    Put(0x8f6a,{0x8b,0x7c,0x24,0x30,0x8b,0xd8,0xa1,0x10,0x6a,0x8e,0x00,0x68,0x00,0x01,0x00,0x00,0x47,0x50,0x89,0x5c,0x24,0x1c,0x89,0x7c,0x24,0x38});
    Put(0x8cb3,{0x3b,0xc5,0x0f,0x85,0x55,0x01,0x00,0x00});
    Put(0x94b8,{223});
    Put(0x94d2,{0x83,0xc4,8,0x3b,0xc7,0x0f,0x8d,0xf3,0x0b,0,0});
    Put(0x9df4,{0x83,0xc4,8,0x3b,0xc7,0x0f,0x8d,0x1e,1,0,0});
    Put(0x158a5e,{0x85,0xc9,0x7c,0x6e,0x83,0xf9,0x32,0x7f,0x69});
    Put(0xa645,{0xe8,6,0xe0,0xff,0xff});
    Put(0x158930,{0x8b,0x74,0x24,0x68,0x8b,0x4c,0x24,0x48});
    Put(0x15892b,{0xe8,0x80,0xd5,0x15,0x00});
    Put(0x28ead0,{0x8b,0x44,0x24,0x04,0x57,0x8b,0x7c,0x24,0x10});
    assert(SimDefenseCandidate::Install(fixture));
    const unsigned char initial[]{0x83,0xc4,8,0x3b,0xc7,0x7c,0x2a};
    assert(!std::memcmp(fixture+0x896b,initial,sizeof initial));
    LaterRoute(0x8f56,10); LaterRoute(0x9241,11);
    Route(0x83d0,1);
    Route(0x899c,2); Route(0x8972,3);
    Route(0x94dd,4); Route(0xa0d0,5);
    Route(0x9dff,6); Route(0x9f1d,7);
    Route(0x9b30,8); Route(0x9b40,9);
    SimDownPassTrial::gComplete=reinterpret_cast<std::uintptr_t>(fixture+0x9b30);
    SimDownPassTrial::gIncomplete=reinterpret_cast<std::uintptr_t>(fixture+0x9b40);
    // Label returns before the rest of native code; separate test below
    // executes remaining branch destinations in the captured routine.
    Put(0x158a67,{0xc3}); Put(0x158ad0,{0xc3});
    auto* game=fixture+0x4e6a20;
    unsigned count=0, completions=0, laterCount=0;
    for(unsigned side: {0u,1u}) {
        Dword(game,0x4a64,1-side);
        Dword(game,0x4a68,side);
        auto* team=game+0x24+side*0x251c;
        for(int tier: {0,25,35,40,45,50,55,60,62,65,75,100}) {
            sim=team; nPops=0; drawValue=0; threshold=0; entry=reinterpret_cast<std::uintptr_t>(fixture+0x83c7);
            Dword(team,0x34,tier); Dword(team,0x38,tier);
            Probe();
            assert(observedRoute==1);
            sim=game;
            originalCaller=reinterpret_cast<std::uintptr_t>(fixture+0xa64a);
            for(unsigned roll=0;roll<256;++roll) {
                Check(0x896b,roll,170,roll<170?2:3);
                Check(0x94d2,roll,224,roll<static_cast<unsigned>(DefensivePolicy::Pocket(224,tier))?4:5);
                Check(0x9df4,roll,24,roll<static_cast<unsigned>(DefensivePolicy::Turnover(24,tier))?6:7);
                count+=3;
            }
            Dword(carrier,4,1); loopIteration=0;
            for(unsigned nativeRaw:{0u,33u,52u,65u,256u}) {
                const auto expected=DefensivePolicy::Run(nativeRaw,tier);
                for(unsigned roll=0;roll<256;++roll) {
                    CheckLater(roll,nativeRaw,roll<static_cast<unsigned>(expected)?10:11);
                    ++laterCount;
                }
            }
            // Every subsequent loop, QB, nonstandard carrier and wrong
            // caller preserves native result exactly, even at endpoints.
            for(unsigned pos:{0u,1u,4u,5u}) {
                Dword(carrier,4,pos);
                for(unsigned iteration:{0u,1u,4u}) {
                    loopIteration=iteration;
                    const auto expected=(iteration==0&&pos>=1&&pos<=4)?DefensivePolicy::Run(52,tier):52;
                    for(unsigned roll=0;roll<256;++roll) {
                        CheckLater(roll,52,roll<static_cast<unsigned>(expected)?10:11);
                        ++laterCount;
                    }
                }
            }
            Dword(carrier,4,1); loopIteration=0;
            originalCaller=reinterpret_cast<std::uintptr_t>(fixture+0xa3d0);
            CheckLater(51,52,10);CheckLater(52,52,11);
            originalCaller=reinterpret_cast<std::uintptr_t>(fixture+0xa64a);
            // Actual compiled LateCompletion thunk; existing third-down -13 is
            // retained. Drive each final native compare base across all 100 draws.
            Dword(game,0x4a6c,2);
            Dword(game,0x4a84,0);
            sim=game; nPops=0; entry=reinterpret_cast<std::uintptr_t>(&SimDownPassTrial::LateCompletion);
            for(unsigned raw:{81u,87u,91u,97u}) {
                const auto expected=DefensivePolicy::Complete(raw,tier);
                assert(tier==50?expected==static_cast<int>(raw):true);
                for(unsigned roll=0;roll<100;++roll) {
                    drawValue=roll; threshold=raw+13;
                    Probe();
                    assert(observedRoute==(static_cast<int>(roll)<expected?8u:9u));
                    assert(observedDraw==roll && observedThreshold==raw && observedPointer==reinterpret_cast<std::uintptr_t>(sim));
                    ++completions;
                }
            }
            Dword(game,0x4a6c,0);
            originalCaller=reinterpret_cast<std::uintptr_t>(fixture+0xa3d0);
            Check(0x896b,169,170,2);
            Check(0x896b,170,170,3);
            assert(SimDefenseCandidate::CompletionThreshold(game,75)==DefensivePolicy::Complete(75,tier));
            Check(0x94d2,0,224,4);
            const int risk=DefensivePolicy::LongGain(20,0,224-DefensivePolicy::Pocket(224,tier));
            assert(SimDefenseCandidate::CompletionGain(game,20)==risk);
            assert(SimDefenseCandidate::CompletionGain(game,20)==20);
            Dword(game,0x4a84,static_cast<unsigned>(-30));
            Check(0x94d2,0,224,4);
            assert(SimDefenseCandidate::CompletionGain(game,20)==20);
            Dword(game,0x4a84,0);
        }
        sim=team; nPops=0; drawValue=23; entry=reinterpret_cast<std::uintptr_t>(fixture+0x83c7);
        Probe(); // SQL failed with non-neutral bytes still in the scratch locals.
        sim=game;
        Check(0x94d2,223,224,4);
        Check(0x94d2,224,224,5);
        assert(SimDefenseCandidate::CompletionThreshold(game,75)==75);
    }
    sim=game; nPops=0; entry=reinterpret_cast<std::uintptr_t>(fixture+0x158a5e);
    for (unsigned r:{0u,50u,51u,100u,101u})
        for (unsigned a:{0u,50u,51u,100u,101u}) {
            labelRun=r; labelAgg=a; drawValue=999; threshold=77;
            Probe();
            assert(observedRoute==r && observedDraw==a && observedThreshold==77);
        }
    for(int raw=-50;raw<=310;++raw) {
        assert(DefensivePolicy::Run(raw,50)==raw && DefensivePolicy::Complete(raw,50)==raw &&
               DefensivePolicy::Pocket(raw,50)==raw && DefensivePolicy::Turnover(raw,50)==raw);
        assert(DefensivePolicy::LongGain(raw,0,0)==raw);
    }
    for(int raw=0;raw<=100;++raw)for(int slider=0;slider<=100;++slider){
        const auto adjusted=DefensivePolicy::Complete(raw,slider);
        assert(adjusted>=0&&adjusted<=100);
        assert(raw-adjusted<=4&&adjusted-raw<=4);
        assert(adjusted+DefensivePolicy::Complete(raw,100-slider)==2*raw);
        if(slider<100)assert(DefensivePolicy::Complete(raw,slider+1)<=adjusted);
        if(raw<100)assert(DefensivePolicy::Complete(raw+1,slider)>=adjusted);
    }
    assert(DefensivePolicy::Complete(81,35)==83&&DefensivePolicy::Complete(81,62)==80);
    assert(DefensivePolicy::Complete(87,35)==88&&DefensivePolicy::Complete(87,62)==86);
    assert(DefensivePolicy::Complete(91,35)==92&&DefensivePolicy::Complete(91,62)==90);
    assert(DefensivePolicy::Complete(97,35)==97&&DefensivePolicy::Complete(97,65)==97);
    for(int raw=-32;raw<=288;++raw)for(int slider=0;slider<=100;++slider){
        const auto adjusted=DefensivePolicy::Run(raw,slider);
        assert(adjusted-raw<=20&&raw-adjusted<=20);
        assert(adjusted+DefensivePolicy::Run(raw,100-slider)==2*raw);
        if(raw<=0||raw>=256||slider==50)assert(adjusted==raw);
        else assert(adjusted>0&&adjusted<256);
        if(slider<100)assert(DefensivePolicy::Run(raw,slider+1)>=adjusted);
        if(raw<288)assert(DefensivePolicy::Run(raw+1,slider)>=adjusted);
    }
    unsigned sumRun=0,sumAgg=0;
    for(unsigned id=0;id<65536;++id) {
        const auto a=DefensivePolicy::NewCoach(id,nullptr);
        const auto b=DefensivePolicy::NewCoach(id,nullptr);
        assert(a==b && (a>>8)>=37 && (a>>8)<=63 && (a&255)>=40 && (a&255)<=60);
        sumRun+=a>>8; sumAgg+=a&255;
    }
    assert(DefensivePolicy::NewCoach(34,"T.Kay")==((53u<<8)|52u));
    std::printf("%u compiled x86 STOCK initial run/pocket/INT comparisons; %u completion-thunk and %u actual first/repeated continuation comparisons; two sides/12 tiers; generated means %.3f %.3f\n",
                count,completions,laterCount,sumRun/65536.,sumAgg/65536.);
    VirtualFree(fixture,0,MEM_RELEASE);
}
