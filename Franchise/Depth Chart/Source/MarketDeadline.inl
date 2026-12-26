// Included inside MarketPriority. The only mutation is native control flow.
// 72CE2F is reached once per PSOD=0 day. Replays bypass this entry hook.
namespace Deadline {
void* clamp=nullptr;
void* finish=nullptr;
struct Walk {
    const unsigned* frame;
    unsigned leaders, offers, passes;
};
thread_local Walk walk{};

void __cdecl Begin(const unsigned* frame) {
    walk={frame,0,0,0};
}

int __cdecl Again(const unsigned* frame) {
    if(frame[0x68/4]!=0 || walk.frame!=frame)return 0;
    unsigned leaders=0,offers=0;
    constexpr char active[]="select count(*) into \x85 from 'ATSP' where ('SISP' > \x85) and ('SISP' < \x85)\n";
    constexpr char queue[]="select count(*) into \x85 from 'FOIS'\n";
    const bool read=!query(nullptr,active,&leaders,0u,7u) &&
                    (!leaders || !query(nullptr,queue,&offers));
    // SIOF includes the current leader. A replacement can leave PSTA
    // unchanged. Failure removes a SIOF row, signing removes a leader.
    const bool progress=!walk.passes || (leaders<=walk.leaders && offers<=walk.offers &&
                        (leaders<walk.leaders || offers<walk.offers));
    const bool repeat=read && leaders && offers && progress;
    Gameplay::LogFormat(L"market-deadline","pass=%u active=%u queue=%u read=%u repeat=%u",
        walk.passes+1,leaders,offers,unsigned(read),unsigned(repeat));
    if(repeat)walk={frame,leaders,offers,walk.passes+1};
    else walk={};
    return repeat;
}

__declspec(naked) void Start() {
    __asm {
        pushad
        lea eax,[esp+24] // original ESP minus saved EBX and EBP at 72CE58
        push eax
        call Begin
        add esp,4
        popad
        jmp dword ptr [clamp]
    }
}
__declspec(naked) void Closed() {
    __asm {
        cmp dword ptr [esp+68h],0
        jne doneWalking
        pushad
        lea eax,[esp+32]
        push eax
        call Again
        add esp,4
        test eax,eax
        popad
        jz doneWalking
        // Undo just 72CE58's saves. Restore cursor initializers before
        // the native timer clamp and fresh PSTA declaration. No day tick.
        pop ebp
        pop ebx
        xor edi,edi
        or esi,-1
        jmp dword ptr [clamp]
    doneWalking:
        jmp dword ptr [finish]
    }
}
}
