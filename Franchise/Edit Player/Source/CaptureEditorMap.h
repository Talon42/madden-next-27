#pragma once

// Opt-in development capture, after the known executable's code is available.
// Captures fixed executable code and read-only metadata ranges, not save data.
static void CaptureEditorMap(const Gameplay::ModuleContext& ctx) {
    struct Region { DWORD rva; DWORD size; };
    static constexpr Region ranges[] = {
        {0x001000,0x408000}, // executable code only; needed to follow the ratings call chain
        {0x300000,0xA000}, {0x410000,0x30000}, {0x43A000,0xB00}, {0x4C43B0,0x2A0},
    };
    wchar_t temp[MAX_PATH]{}, output[MAX_PATH]{};
    const DWORD n=GetTempPathW(MAX_PATH,temp);
    if (!n || n>=MAX_PATH || swprintf_s(output,L"%lsMaddenNext27-EditorMap.bin",temp)<0) return;
    HANDLE file=CreateFileW(output,GENERIC_WRITE,FILE_SHARE_READ,nullptr,CREATE_ALWAYS,FILE_ATTRIBUTE_TEMPORARY,nullptr);
    if(file==INVALID_HANDLE_VALUE) { Gameplay::Log(L"Editor map: cannot open diagnostic output."); return; }
    unsigned count=0;
    for (const auto& range : ranges) {
        for(DWORD off=0; off<range.size;) {
            auto* at=ctx.image+range.rva+off;
            MEMORY_BASIC_INFORMATION m{};
            if(!VirtualQuery(at,&m,sizeof m) || m.AllocationBase!=ctx.image || m.State!=MEM_COMMIT ||
               (m.Protect&(PAGE_GUARD|PAGE_NOACCESS))) break;
            const auto available=static_cast<unsigned char*>(m.BaseAddress)+m.RegionSize-at;
            const auto left=range.size-off;
            if(available<=0) break;
            const auto span=static_cast<DWORD>(static_cast<unsigned long>(available)>=left?left:static_cast<unsigned long>(available));
            const Region part{range.rva+off,span};
            DWORD wrote=0;
            if(!WriteFile(file,&part,sizeof part,&wrote,nullptr) || wrote!=sizeof part ||
               !WriteFile(file,at,span,&wrote,nullptr) || wrote!=span) break;
            off+=span;
            ++count;
        }
    }
    CloseHandle(file);
    Gameplay::Log(count?L"Editor map: startup diagnostic captured.":L"Editor map: no code captured.");
}
