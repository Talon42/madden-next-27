// Scratch-only guard for the observed divide by zero when FB minimum is zero.
static std::uintptr_t fbRatioResume=0, fbRatioNext=0;
static volatile LONG fbZeroRatioSkips=0;
__declspec(naked) static void SkipOptionalFullbackRatio() {
    __asm {
        cmp ecx, 2
        jne normal
        cmp dword ptr [esp+ecx*4+094h], 0
        jne normal
        lock inc dword ptr [fbZeroRatioSkips]
        jmp dword ptr [fbRatioNext]
    normal:
        div dword ptr [esp+ecx*4+094h]
        jmp dword ptr [fbRatioResume]
    }
}
static bool InstallFullbackMinimumProbe(const unsigned char* base) {
#if defined(MADDEN_FRANCHISE_CANDIDATE)
#else
    const auto flag=GetFileAttributesW((root+L"FranchiseNoFBRatio.flag").c_str());
    if (flag==INVALID_FILE_ATTRIBUTES || (flag&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT))) return false;
#endif
    constexpr unsigned start=0x2ea060, site=0x2ea069, resume=0x2ea070, next=0x2ea080;
    constexpr unsigned char expected[]={0x8b,0x44,0x8c,0x40,0x6b,0xc0,0x64,0x33,0xd2,0xf7,0xb4,0x8c,0x94,0,0,0,
      0x0f,0xbf,0xc0,0x83,0xf8,0x64,0x7e,0x08,0x3b,0xc6,0x7c,0x04,0x8b,0xf0,0x8b,0xd9,0x41,0x4d,0x75,0xdc};
    if (!Readable(base+start,sizeof expected,base) || std::memcmp(base+start,expected,sizeof expected)) {
        Gameplay::LogFormat(L"Schedule","NoFB zero-divisor guard refused: changed native loop\n");return false;
    }
    auto* dst=const_cast<unsigned char*>(base+site);
    DWORD old=0;
    if (!VirtualProtect(dst,7,PAGE_EXECUTE_READWRITE,&old)) {
        Gameplay::LogFormat(L"Schedule","NoFB zero-divisor guard refused: protection\n");return false;
    }
    fbRatioResume=reinterpret_cast<std::uintptr_t>(base+resume);
    fbRatioNext=reinterpret_cast<std::uintptr_t>(base+next);
    const auto rel=static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&SkipOptionalFullbackRatio)-
                                             reinterpret_cast<std::uintptr_t>(dst+5));
    unsigned char jump[]={0xe9,0,0,0,0,0x90,0x90};
    std::memcpy(jump+1,&rel,sizeof rel);
    std::memcpy(dst,jump,sizeof jump);
    FlushInstructionCache(GetCurrentProcess(),dst,sizeof jump);
    DWORD ignored=0;
    const bool restored=VirtualProtect(dst,7,old,&ignored)!=FALSE;
    Gameplay::LogFormat(L"Schedule","NoFB zero-divisor guard active for FB only; protection_restored=%d\n",restored);
    return restored;
}
