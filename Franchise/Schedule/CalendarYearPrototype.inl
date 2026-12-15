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
template<unsigned Site>
static int __cdecl ActiveFranchiseYearText(char* dst,const char* fmt,unsigned legacy) {
    using Format=int(__cdecl*)(char*,const char*,...);
    // These callsites pass the native %d literal and only one number.
    constexpr unsigned kFormatRva = Site==0x25c2a5 ? 0x43ed58u : 0x40ab44u;
    if(fmt!=reinterpret_cast<const char*>(engine+kFormatRva))
        return reinterpret_cast<Format>(engine+0x3fe1a4)(dst,fmt,legacy);
    const unsigned visible=PresentationYear(legacy);
    static unsigned traces=0;
    if(traces<8) {
        ++traces;
        std::fprintf(queryLog,"calendar year label site=%06x legacy=%u display=%u\n",Site,legacy,visible);
        std::fflush(queryLog);
    }
    return reinterpret_cast<Format>(engine+0x3fe1a4)(dst,fmt,visible);
}



// The Play Week UI command at 2600a3 returns the featured matchup's year
// index, phase, and two team IDs. Rebase only the outgoing UI year.
static std::uintptr_t gotwUiResume=0;
static unsigned __cdecl GotwUiYearIndex() {
    unsigned legacy=0;
    std::memcpy(&legacy,engine+0x9b02e8,sizeof legacy);
    if(legacy>=30u)return legacy;
    const unsigned visible=PresentationYear(2004u+legacy)-2004u;
    if(queryLog && visible!=legacy) {
        static unsigned attempts=0;
        if(attempts++<12u) {
            std::fprintf(queryLog,"game of the week year legacy=%u display=%u\n",2004u+legacy,2004u+visible);
            std::fflush(queryLog);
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

static bool InstallCalendarYearPrototype(const unsigned char* base) {
#if defined(MADDEN_FRANCHISE_CANDIDATE)
#else
    const auto flags=GetFileAttributesW((root+L"FranchiseYear2026Canary.flag").c_str());
    if(flags==INVALID_FILE_ATTRIBUTES || (flags&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT))) return false;
#endif
    struct Site {unsigned offset,native;void* hook;};
    const Site sites[]={
        {0x25dc5e,0x1360,reinterpret_cast<void*>(ScheduleRegularAnchor)},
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
        {0x24e17a,0x3fe1a4,reinterpret_cast<void*>(ActiveFranchiseYearText<0x24e17a>)}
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
