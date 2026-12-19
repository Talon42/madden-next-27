// MADDEN_COMBINED_RUNTIME only. The launcher and game may both map this
// module; only mainapp.exe installs the D3D9 interception.
namespace {
constexpr uintptr_t kPatch6Base=0x400000;
constexpr unsigned kStartupFactorySlot=0xa61370;
constexpr unsigned kGameFactorySlot=0x40a510;
constexpr unsigned kGameFactoryThunk=0x3b34bc;
constexpr unsigned kGameFactoryCall=0x2cc564;
constexpr unsigned char kFactoryThunkBytes[]={0xff,0x25,0x10,0xa5,0x80,0x00};
constexpr unsigned char kFactoryCallBytes[]={0xe8,0x53,0x6f,0x0e,0x00,0x85,0xc0,0x89,0x83,0x20,0x2e,0x13,0x00};

static DisplayFactory selectedFactory=nullptr;
static DisplayFactory forwardFactory=nullptr;
static unsigned char* factoryImage=nullptr;

static bool FactoryMapped(const void* location,SIZE_T length,const void* image=nullptr,bool executable=false) {
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(location,&m,sizeof m)||m.State!=MEM_COMMIT||(image&&m.AllocationBase!=image)
       ||(m.Protect&(PAGE_GUARD|PAGE_NOACCESS)))return false;
    const DWORD protect=m.Protect&0xffu;
    if(executable && protect!=PAGE_EXECUTE && protect!=PAGE_EXECUTE_READ
       && protect!=PAGE_EXECUTE_READWRITE && protect!=PAGE_EXECUTE_WRITECOPY)return false;
    const auto off=reinterpret_cast<uintptr_t>(location)-reinterpret_cast<uintptr_t>(m.BaseAddress);
    return off<=m.RegionSize && length<=m.RegionSize-off;
}
static DisplayFactory ReadFactorySlot(unsigned rva) {
    DisplayFactory value=nullptr;
    const auto* p=factoryImage+rva;
    if(FactoryMapped(p,sizeof value,factoryImage))std::memcpy(&value,p,sizeof value);
    return value;
}
static bool ExactGameFactoryCall() {
    return FactoryMapped(factoryImage+kGameFactoryCall,sizeof kFactoryCallBytes,factoryImage,true)
        && !std::memcmp(factoryImage+kGameFactoryCall,kFactoryCallBytes,sizeof kFactoryCallBytes)
        && FactoryMapped(factoryImage+kGameFactoryThunk,sizeof kFactoryThunkBytes,factoryImage,true)
        && !std::memcmp(factoryImage+kGameFactoryThunk,kFactoryThunkBytes,sizeof kFactoryThunkBytes);
}
static IDirect3D9* WINAPI GameFactory(UINT sdk) {
    TickGameplayDisplay();
    InitOnceExecuteOnce(&initialized,Init,nullptr,nullptr);
    return WrapDisplayFactory(forwardFactory,sdk);
}
static bool RedirectDecodedFactory() {
    auto* cell=reinterpret_cast<PVOID volatile*>(factoryImage+kGameFactorySlot);
    const auto previous=ReadFactorySlot(kGameFactorySlot);
    if(previous==GameFactory)return true;
    if(previous!=selectedFactory || !ExactGameFactoryCall())return false;
    DWORD old=0,unused=0;
    auto* writable=factoryImage+kGameFactorySlot;
    if(!VirtualProtect(writable,sizeof(PVOID),PAGE_READWRITE,&old))return false;
    const auto before=InterlockedCompareExchangePointer(cell,reinterpret_cast<PVOID>(&GameFactory),
        reinterpret_cast<PVOID>(selectedFactory));
    const BOOL restored=VirtualProtect(writable,sizeof(PVOID),old,&unused);
    return restored && (before==reinterpret_cast<PVOID>(selectedFactory) ||
        before==reinterpret_cast<PVOID>(&GameFactory));
}
static IDirect3D9* WINAPI FactoryBootstrap(UINT sdk) {
    const auto* caller=reinterpret_cast<const unsigned char*>(_ReturnAddress());
    if(caller==factoryImage+kGameFactoryCall+5 && ExactGameFactoryCall()) {
        // Safe only once the original game import is decoded. If its IAT
        // cannot be redirected, this call remains filtered by game origin.
        RedirectDecodedFactory();
        return GameFactory(sdk);
    }
    return forwardFactory(sdk);
}
static bool SelectedFromLoadedD3D9() {
    const auto boot=ReadFactorySlot(kStartupFactorySlot);
    if(boot && FactoryMapped(reinterpret_cast<const void*>(boot),1,nullptr,true)) {
        HMODULE owner=nullptr;
        if(GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
            reinterpret_cast<LPCWSTR>(boot),&owner) &&
            reinterpret_cast<DisplayFactory>(GetProcAddress(owner,"Direct3DCreate9"))==boot) {
            selectedFactory=boot;
            return true;
        }
    }
    // Do not load a DLL or choose a system path. If startup imports are not
    // snapped, query only the loader-selected module that is already mapped.
    const auto d3d=GetModuleHandleW(L"d3d9.dll");
    selectedFactory=d3d?reinterpret_cast<DisplayFactory>(GetProcAddress(d3d,"Direct3DCreate9")):nullptr;
    return selectedFactory && FactoryMapped(reinterpret_cast<const void*>(selectedFactory),1,nullptr,true);
}
static bool ArmGameDisplay() {
    factoryImage=reinterpret_cast<unsigned char*>(GetModuleHandleW(nullptr));
    if(reinterpret_cast<uintptr_t>(factoryImage)!=kPatch6Base) {
        OutputDebugStringW(L"MaddenMods: unsupported base address for the Direct3D 9 bootstrap.");
        return false;
    }
    if(!SelectedFromLoadedD3D9()) {
        OutputDebugStringW(L"MaddenMods: Windows has not mapped a usable Direct3DCreate9 export.");
        return false;
    }
    forwardFactory=selectedFactory;
    // An already initialized game can use its real IAT immediately.
    if(RedirectDecodedFactory())return true;
    // A Detours startup import runs before the game initializes this IAT.
    // Only the exact game call above wraps the selected factory's output;
    // intermediary graphics modules and all other callers pass straight on.
    if(DetourTransactionBegin()!=NO_ERROR) {
        OutputDebugStringW(L"MaddenMods: could not begin the Direct3D 9 startup detour.");
        return false;
    }
    if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR ||
       DetourAttach(reinterpret_cast<PVOID*>(&forwardFactory),FactoryBootstrap)!=NO_ERROR) {
        DetourTransactionAbort();
        forwardFactory=selectedFactory;
        OutputDebugStringW(L"MaddenMods: Windows-selected Direct3DCreate9 could not be intercepted.");
        return false;
    }
    if(DetourTransactionCommit()!=NO_ERROR) {
        forwardFactory=selectedFactory;
        OutputDebugStringW(L"MaddenMods: the Direct3D 9 startup detour did not commit.");
        return false;
    }
    return true;
}
}
extern "C" BOOL WINAPI DllMain(HINSTANCE,DWORD reason,LPVOID) {
    if(reason!=DLL_PROCESS_ATTACH || DetourIsHelperProcess())return TRUE;
    wchar_t path[MAX_PATH]{};
    const DWORD n=GetModuleFileNameW(nullptr,path,_countof(path));
    const auto* leaf=n && n<_countof(path)?wcsrchr(path,L'\\'):nullptr;
    if(!leaf || _wcsicmp(leaf+1,L"mainapp.exe"))return TRUE;
    DetourRestoreAfterWith();
    // No LoadLibrary, configuration or device work under loader lock.
    return ArmGameDisplay()?TRUE:FALSE;
}
