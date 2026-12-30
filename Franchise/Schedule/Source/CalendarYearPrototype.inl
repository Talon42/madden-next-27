// Keep SEYR/SSYE and gameplay math native. Rebase only the franchise schedule
// presentation call sites, only on a franchise carrying the authored calendar.
static bool HasPresentedCalendar() {
    constexpr char count[]="select count(*) into \x82 from 'HHCS' where ('RYES' = \x85) and ('TWES' = \x85) and ('NWES' = \x85) and ('ATSG' = \x85)\n";
    constexpr char join[]="select count(*) into \x82 from 'HHCS' where ('RYES' = \x85) and ('TWES' = \x85) and ('NWES' = \x85) and ('ATSG' = \x85) and ('GTAG' = \x85) and ('GTHG' = \x85)\n";
    unsigned rows=0;
    if(runQuery(nullptr,count,&rows,0u,25u,17u,1u) || rows!=16u)return false;
    constexpr unsigned anchors[][2]={{27,23},{10,25}};
    for(const auto& pair:anchors) {
        rows=0;
        if(runQuery(nullptr,join,&rows,0u,25u,17u,1u,pair[0],pair[1]) || rows!=1u)return false;
    }
    return true;
}

static unsigned PresentationYear(unsigned year) {
    return (year>=2004u && year<2034u && HasPresentedCalendar()) ? year+22u : year;
}
static unsigned __cdecl ScheduleRegularAnchor(unsigned year) {
    const unsigned visible=PresentationYear(year);
    if(visible==year) return reinterpret_cast<unsigned(__cdecl*)(unsigned)>(engine+0x1360)(year);
    using namespace BroadcastPlan;
    const unsigned sept=Ordinal(visible,9,1);
    return OnOrAfter(sept,1)+3u-Ordinal(visible,1,1)+1u;
}
static unsigned __cdecl SchedulePreseasonAnchor(unsigned year) {
    return reinterpret_cast<unsigned(__cdecl*)(unsigned)>(engine+0x1380)(PresentationYear(year));
}
static unsigned __cdecl ScheduleCalendarDate(unsigned year,unsigned day,void* month,void* date) {
    using Native=unsigned(__cdecl*)(unsigned,unsigned,void*,void*);
    return reinterpret_cast<Native>(engine+0x10e0)(PresentationYear(year),day,month,date);
}
// Player Information's Year column uses the VM's first-year presentation
// command. Stock-roster history can be signed; the free-agent branch
// reads the minimum PSNG.SEYR key and can therefore return a raw six-bit wrap.
static constexpr unsigned CareerHistoryDisplayYear(unsigned legacy) {
    if(legacy>=1972u && legacy<=2033u)return legacy+22u;
    if(legacy>=2036u && legacy<=2067u)return legacy-64u+22u;
    return legacy;
}
static_assert(CareerHistoryDisplayYear(1971u)==1971u && CareerHistoryDisplayYear(1972u)==1994u);
static_assert(CareerHistoryDisplayYear(2000u)==2022u && CareerHistoryDisplayYear(2003u)==2025u);
static_assert(CareerHistoryDisplayYear(2004u)==2026u && CareerHistoryDisplayYear(2033u)==2055u);
static_assert(CareerHistoryDisplayYear(2034u)==2034u && CareerHistoryDisplayYear(2035u)==2035u);
static_assert(CareerHistoryDisplayYear(2036u)==1994u && CareerHistoryDisplayYear(2064u)==2022u);
static_assert(CareerHistoryDisplayYear(2067u)==2025u && CareerHistoryDisplayYear(2068u)==2068u);
template<unsigned Site>
static int __cdecl ActiveFranchiseYearText(char* dst,const char* fmt,unsigned legacy) {
    using Format=int(__cdecl*)(char*,const char*,...);
    // These callsites pass the native %d literal and only one number.
    constexpr unsigned kFormatRva = Site==0x25c2a5 ? 0x43ed58u : 0x40ab44u;
    if(fmt!=reinterpret_cast<const char*>(engine+kFormatRva))
        return reinterpret_cast<Format>(engine+0x3fe1a4)(dst,fmt,legacy);
    // Greatest Players: the selected career stats cursor fetches signed SEYR,
    // not induction SEYR. Decode historical/wrapped and future years only here.
    const unsigned visible=(Site==0x2706be)
        ? (HasPresentedCalendar() ? CareerHistoryDisplayYear(legacy) : legacy)
        : PresentationYear(legacy);
    static unsigned traces=0;
    if(traces<8) {
        ++traces;
        Gameplay::LogFormat(L"Schedule","calendar year label site=%06x legacy=%u display=%u\n",Site,legacy,visible);
    }
    return reinterpret_cast<Format>(engine+0x3fe1a4)(dst,fmt,visible);
}



// Player Information -> History has two native consumers. Their calendar
// inputs are signed acquisition offsets (start season minus PLAY.PYWT), which
// can be earlier than the 2004 season anchor. Never change SEAI or native
// transactions. Unsupported or unverified acquisition methods use native N/A.
static constexpr unsigned AcquisitionHistoryYear(unsigned legacy, bool modern) {
    return modern && legacy>=1973u && legacy<=2034u ? legacy+22u : legacy;
}
static_assert(AcquisitionHistoryYear(2003,true)==2025);
static_assert(AcquisitionHistoryYear(1998,true)==2020);
static_assert(AcquisitionHistoryYear(2004,true)==2026);
static_assert(AcquisitionHistoryYear(2033,true)==2055);
static_assert(AcquisitionHistoryYear(2003,false)==2003);

using AcquireBoundedFormat=int(__cdecl*)(char*,unsigned,const char*,...);
static int __cdecl PlayerAcquisitionCardYearImpl(char* dst,unsigned size,const char* fmt,unsigned legacy,unsigned source) {
    auto format=reinterpret_cast<AcquireBoundedFormat>(engine+0x28f3d0);
    constexpr unsigned kAcquiredFormat=0x41c6b8;
    if(fmt!=reinterpret_cast<const char*>(engine+kAcquiredFormat) || !HasPresentedCalendar())
        return format(dst,size,fmt,legacy);
    if(source==1023u && dst && size) {
        dst[0]='\0'; // Existing native N/A method line is retained.
        return 0;
    }
    return format(dst,size,fmt,AcquisitionHistoryYear(legacy,true));
}

__declspec(naked) static int PlayerAcquisitionCardYear() {
    __asm {
        // The call site 0x157a1b has four pushed arguments. Relative to
        // entry ESP, the already queried PPTI is at 0x38. The hook does
        // not query again, change the frame, or edit any player fields.
        mov eax,[esp+38h]
        push eax
        push dword ptr [esp+14h]
        push dword ptr [esp+14h]
        push dword ptr [esp+14h]
        push dword ptr [esp+14h]
        call PlayerAcquisitionCardYearImpl
        add esp,20
        ret
    }
}

static int __cdecl PlayerAcquisitionTableYear(char* dst,const char* fmt,unsigned legacy) {
    using Format=int(__cdecl*)(char*,const char*,...);
    auto format=reinterpret_cast<Format>(engine+0x3fe1a4);
    if(fmt!=reinterpret_cast<const char*>(engine+0x40ab44) || !HasPresentedCalendar())
        return format(dst,fmt,legacy);
    // The VM method's own next statement reads this same selected player
    // word and queries PPTI. Check only the unknown method, never a save.
    unsigned short player=0;
    std::memcpy(&player,engine+0x4c6bd8,sizeof player);
    constexpr char get[]="select 'ITPP' into \x82 from 'YALP' where ('DIGP' = \x85)\n";
    unsigned source=0;
    if(!runQuery(nullptr,get,&source,static_cast<unsigned>(player)) && source==1023u)
        return format(dst,"%s","N/A");
    return format(dst,fmt,AcquisitionHistoryYear(legacy,true));
}

// The Play Week UI command at 2600a3 returns the featured matchup's year
// index, phase, and two team IDs. Rebase only the outgoing UI year.
static std::uintptr_t gotwUiResume=0;
static unsigned __cdecl GotwUiYearIndex() {
    unsigned legacy=0;
    std::memcpy(&legacy,engine+0x9b02e8,sizeof legacy);
    if(legacy>=30u)return legacy;
    const unsigned visible=PresentationYear(2004u+legacy)-2004u;
    if(visible!=legacy) {
        static unsigned attempts=0;
        if(attempts++<12u) {
            Gameplay::LogFormat(L"Schedule","game of the week year legacy=%u display=%u\n",2004u+legacy,2004u+visible);
        }
    }
    return visible;
}
__declspec(naked) static void GotwUiYearThunk() {
    __asm {
        pushfd
        pushad
        call GotwUiYearIndex
        mov dword ptr [esp],eax
        popad
        popfd
        jmp dword ptr [gotwUiResume]
    }
}
static bool InstallGotwYear(const unsigned char* base) {
    constexpr unsigned block=0x2600a3,site=0x2600b2;
    constexpr unsigned char expected[]={
        0x8b,0x44,0x24,0x14,0x8b,0x48,0x0c,0x8b,0x70,0x04,0x8b,0x50,0x08,0x8b,0x00,
        0x8b,0x3d,0xe8,0x02,0xdb,0x00,0x89,0x38,0xa1,0xec,0x02,0xdb,0x00,
        0x89,0x06,0xa1,0xf4,0x02,0xdb,0x00,0x89,0x01};
    if(!Readable(base+block,sizeof expected,base) || std::memcmp(base+block,expected,sizeof expected) ||
       !Readable(base+0x9b02e8,4,base)) {
        PrototypeLog("game of the week year signature mismatch",site);return false;
    }
    auto* dst=const_cast<unsigned char*>(base+site);
    gotwUiResume=reinterpret_cast<std::uintptr_t>(dst+6);
    const auto displacement=static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(GotwUiYearThunk)-
        reinterpret_cast<std::uintptr_t>(dst+5));
    unsigned char patch[]={0xe9,0,0,0,0,0x90};
    std::memcpy(patch+1,&displacement,sizeof displacement);
    DWORD old=0,ignore=0;
    if(!VirtualProtect(dst,sizeof patch,PAGE_EXECUTE_READWRITE,&old)) {
        PrototypeLog("game of the week year protection error",GetLastError());return false;
    }
    std::memcpy(dst,patch,sizeof patch);
    FlushInstructionCache(GetCurrentProcess(),dst,sizeof patch);
    const BOOL restored=VirtualProtect(dst,sizeof patch,old,&ignore);
    PrototypeLog("game of the week year hook installed",restored?1u:0u);
    return restored!=FALSE;
}

// Team Management's actual card renderer uses the unique native "%d Stats"
// literal, not the separate year-base VM command. Intercept formatting only.
static int __cdecl PlayerStatsYearText(char* dst,unsigned size,const char* fmt,unsigned legacy) {
    using Format=int(__cdecl*)(char*,unsigned,const char*,...);
    auto native=reinterpret_cast<Format>(engine+0x28f3d0);
    if(fmt!=reinterpret_cast<const char*>(engine+0x41d884))
        return native(dst,size,fmt,legacy);
    const unsigned visible=PresentationYear(legacy);
    if(visible!=legacy) {
        static unsigned traces=0;
        if(traces++<8u) {
            Gameplay::LogFormat(L"Schedule","player stats card year legacy=%u display=%u\n",legacy,visible);
        }
    }
    return native(dst,size,fmt,visible);
}
// UIS_GRP_ALL 7/9 and 4/20 share bytecode: 0x9BE50 requests VM command
// 0x80000009 and stores the presentation base, then the row label adds its
// ordinal. Keep native 0x24E600 intact; the stats query calls it independently
// at RVA 0x24E790 and must retain the unmodified base for SEYR lookups.
static unsigned __cdecl PlayerCareerGridBaseYear() {
    const unsigned legacy=reinterpret_cast<unsigned(__cdecl*)()>(engine+0x24e600)();
    const unsigned visible=HasPresentedCalendar() ? CareerHistoryDisplayYear(legacy) : legacy;
    if(visible!=legacy) {
        static unsigned traces=0;
        if(traces++<12u) {
            Gameplay::LogFormat(L"Schedule","player career grid base year legacy=%u display=%u\n",legacy,visible);
        }
    }
    return visible;
}
static bool InstallCalendarYearPrototype(const unsigned char* base) {
#if defined(MADDEN_FRANCHISE_CANDIDATE)
#else
    const auto flags=GetFileAttributesW((root+L"FranchiseYear2026Canary.flag").c_str());
    if(flags==INVALID_FILE_ATTRIBUTES || (flags&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT))) return false;
#endif
    struct Site {unsigned offset,native;void* hook;};
    // Exact formatting caller: selected stats season index + 2004; pushes
    // year, unique "%d Stats" format, length and destination, then calls
    // the native bounded formatter. Its output is never a DB query argument.
    constexpr unsigned char playerCard[]={0x0f,0xb6,0x44,0x24,0x13,0x8b,0x4c,0x24,0x38,0x05,0xd4,0x07,0x00,0x00,0x50,0x68,0x84,0xd8,0x81,0x00,0x57,0x51,0xe8,0xf8,0x35,0x13,0x00,0x83,0xc4,0x10};
    constexpr char cardFormat[]="%d Stats";
    if(!Readable(base+0x15bdbd,sizeof playerCard,base) ||
       std::memcmp(base+0x15bdbd,playerCard,sizeof playerCard) ||
       !Readable(base+0x41d884,sizeof cardFormat,base) ||
       std::memcmp(base+0x41d884,cardFormat,sizeof cardFormat)) {
        PrototypeLog("player stats card year signature mismatch",0x15bdd3);return false;
    }
    const unsigned char careerGrid[]={0xe8,0x71,0xf7,0xff,0xff,0x8b,0x4c,0x24,0x1c,0x5f,0x5e,0x89,0x01,0xb0,0x01,0x5b,0xc3};
    if(!Readable(base+0x24ee8a,sizeof careerGrid,base) ||
       std::memcmp(base+0x24ee8a,careerGrid,sizeof careerGrid)) {
        PrototypeLog("player career grid signature mismatch",0x24ee8a);return false;
    }
    const unsigned char acquisitionCard[]={
        0x8b,0x54,0x24,0x1c,0x2b,0x54,0x24,0x20,0x81,0xc2,0xd4,0x07,0,0,
        0x52,0x68,0xb8,0xc6,0x81,0,0x56,0x57,0xe8,0xb0,0x79,0x13,0,
        0x83,0xc4,0x10,0x8b,0x4c,0x24,0x24};
    const unsigned char acquisitionTable[]={
        0x2b,0xf1,0x81,0xc6,0xd4,0x07,0,0,0x56,0x68,0x44,0xab,0x80,0,
        0x52,0xe8,0x25,0,0x1b,0,0x83,0xc4,0x0c,0x5e,0x5b,0xeb,0x0a};
    constexpr char acquiredFormat[]="Acquired in: %d";
    if(!Readable(base+0x157a05,sizeof acquisitionCard,base) ||
       std::memcmp(base+0x157a05,acquisitionCard,sizeof acquisitionCard) ||
       !Readable(base+0x24e16b,sizeof acquisitionTable,base) ||
       std::memcmp(base+0x24e16b,acquisitionTable,sizeof acquisitionTable) ||
       !Readable(base+0x41c6b8,sizeof acquiredFormat,base) ||
       std::memcmp(base+0x41c6b8,acquiredFormat,sizeof acquiredFormat) ||
       !Readable(base+0x4c6bd8,2,base)) {
        PrototypeLog("player acquisition year signature mismatch",0x157a1b);return false;
    }
    // Exact Greatest Players bottom career-season branch; top induction is
    // independent at RVA 270306. Original branch fetches SEYR from db10e0.
    constexpr unsigned char greatestCareerYear[]={
        0x8d,0x44,0x24,0x08,0x50,0x68,0xe0,0x10,0xdb,0x00,0x68,0xb0,0x65,0x81,0x00,0x6a,0x00,
        0x66,0x89,0x0d,0xe4,0x10,0xdb,0x00,0xe8,0x07,0x58,0x04,0x00,0x8b,0x4c,0x24,0x18,
        0x81,0xc1,0xd4,0x07,0x00,0x00,0x51,0x8d,0x54,0x24,0x20,0x68,0x44,0xab,0x80,0x00,
        0x52,0xe8,0xe1,0xda,0x18,0x00,0x56,0x8d,0x44,0x24,0x2c,0x50,0x57,0xe8,0x3d,0xdb,0x18,0x00,
        0x83,0xc4,0x28,0x5f,0x5e,0x83,0xc4,0x18,0xc3
    };
    if(!Readable(base+0x27068c,sizeof greatestCareerYear,base) ||
       std::memcmp(base+0x27068c,greatestCareerYear,sizeof greatestCareerYear)) {
        PrototypeLog("greatest-player career-season signature mismatch",0x2706be);return false;
    }
    const Site sites[]={
        {0x157a1b,0x28f3d0,reinterpret_cast<void*>(PlayerAcquisitionCardYear)},
        {0x24ee8a,0x24e600,reinterpret_cast<void*>(PlayerCareerGridBaseYear)},
        {0x15bdd3,0x28f3d0,reinterpret_cast<void*>(PlayerStatsYearText)},        {0x25dc5e,0x1360,reinterpret_cast<void*>(ScheduleRegularAnchor)},
        {0x25dc72,0x1380,reinterpret_cast<void*>(SchedulePreseasonAnchor)},
        {0x25dcbc,0x10e0,reinterpret_cast<void*>(ScheduleCalendarDate)},
        {0x25f99d,0x1360,reinterpret_cast<void*>(ScheduleRegularAnchor)},
        {0x25f3bb,0x10e0,reinterpret_cast<void*>(ScheduleCalendarDate)},
        {0x270306,0x3fe1a4,reinterpret_cast<void*>(ActiveFranchiseYearText<0x270306>)},
        {0x14886e,0x3fe1a4,reinterpret_cast<void*>(ActiveFranchiseYearText<0x14886e>)},
        {0x145e19,0x3fe1a4,reinterpret_cast<void*>(ActiveFranchiseYearText<0x145e19>)},
        // Play Week title reads active season/phase at 273303 and formats year here.
        {0x27331d,0x3fe1a4,reinterpret_cast<void*>(ActiveFranchiseYearText<0x27331d>)},
        // Front-end season index formatter and season cursor label.
        {0x270ff4,0x3fe1a4,reinterpret_cast<void*>(ActiveFranchiseYearText<0x270ff4>)},
        {0x2706be,0x3fe1a4,reinterpret_cast<void*>(ActiveFranchiseYearText<0x2706be>)},
        // Other native franchise UI year outputs used by composite labels.
        {0x2726ae,0x3fe1a4,reinterpret_cast<void*>(ActiveFranchiseYearText<0x2726ae>)},
        {0x24ecaa,0x3fe1a4,reinterpret_cast<void*>(ActiveFranchiseYearText<0x24ecaa>)},
        {0x25c2a5,0x3fe1a4,reinterpret_cast<void*>(ActiveFranchiseYearText<0x25c2a5>)},
        {0x24e17a,0x3fe1a4,reinterpret_cast<void*>(PlayerAcquisitionTableYear)}
    };
    for(const auto& s:sites) {
        const auto* call=base+s.offset;
        std::int32_t displacement=0;
        if(!Readable(call,5,base) || call[0]!=0xe8) {
            PrototypeLog("calendar year incompatible call",s.offset);return false;
        }
        std::memcpy(&displacement,call+1,4);
        if(static_cast<std::int64_t>(s.offset)+5+displacement!=s.native) {
            PrototypeLog("calendar year incompatible target",s.offset);return false;
        }
    }
    unsigned n=0;
    for(const auto& s:sites) if(RedirectObserver(base,s.offset,s.hook,s.native)) ++n;
    PrototypeLog("calendar year presentation hooks installed",n);
    return n==_countof(sites) && InstallGotwYear(base);
}
