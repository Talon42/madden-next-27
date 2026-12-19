// Included inside FranchiseHistory's anonymous namespace. Only presentation callsites, no AYPL writes.
#include "PlayerAwardRows.inc"
constexpr unsigned AwardCalls[]={0x156d0d,0x156d38,0x156d62,0x156d92};

unsigned OpeningAwards(unsigned pgid,int slot) {
    if(pgid>=32767 || slot<0 || slot>3) return 0;
    // Native SQL token 0x88 writes a NUL-terminated ASCII db field.
    constexpr char find[]="select 'DIOP' into \x85 and 'ANFP' into \x88 and 'ANLP' into \x88 from 'YALP' where 'DIGP' = \x85\n";
    unsigned poid=32767;
    char first[64]{},last[64]{};
    __try {
        if(query(0,find,&poid,first,last,pgid)||poid>=32767||!std::memchr(first,0,sizeof first)||!std::memchr(last,0,sizeof last)) return 0;
        const auto* row=FindAwardRow(awardRows,poid,first,last);
        return row && row->counts[slot] && IsModernFranchise() ? row->counts[slot] : 0;
    } __except(EXCEPTION_EXECUTE_HANDLER) {return 0;}
}
int __cdecl AwardSingleHook(int db,const char* statement,int* out,unsigned pgid,unsigned a) {
    const int rc=query(db,statement,out,pgid,a);
    if(!rc && db==0 && out) *out=AddOpeningAwards(*out,OpeningAwards(pgid,AwardSlot(a)));
    return rc;
}
int __cdecl AwardPairHook(int db,const char* statement,int* out,unsigned pgid,unsigned a,unsigned b) {
    const int rc=query(db,statement,out,pgid,a,b);
    if(!rc && db==0 && out) *out=AddOpeningAwards(*out,OpeningAwards(pgid,AwardSlot(a,b)));
    return rc;
}
bool InstallAwardDisplay(unsigned char* base) {
    // Match each complete native argument sequence and CALL, not merely a five-byte opcode.
    constexpr unsigned char mvp[]={0x53,0x57,0x8d,0x4c,0x24,0x44,0x51,0x68,0xd0,0xc1,0x81,0,0x53,0xe8,0x9e,0xf1,0x15,0};
    constexpr unsigned char pb[]={0x6a,0x0e,0x57,0x8d,0x4c,0x24,0x28,0x51,0x68,0xd0,0xc1,0x81,0,0x53,0xe8,0x73,0xf1,0x15,0};
    constexpr unsigned char py[]={0x6a,2,0x6a,1,0x57,0x8d,0x4c,0x24,0x54,0x51,0x68,0x58,0xc1,0x81,0,0x53,0xe8,0x49,0xf1,0x15,0};
    constexpr unsigned char ry[]={0x6a,4,0x6a,3,0x57,0x8d,0x4c,0x24,0x34,0x51,0x68,0x58,0xc1,0x81,0,0x53,0xe8,0x19,0xf1,0x15,0};
    const auto matches=[&](unsigned site,const unsigned char* bytes,size_t count) {
        const auto* p=base+site+5-count;
        return Readable(p,count,base)&&!std::memcmp(p,bytes,count);
    };
    if(!matches(AwardCalls[0],mvp,sizeof mvp)||!matches(AwardCalls[1],pb,sizeof pb)||
       !matches(AwardCalls[2],py,sizeof py)||!matches(AwardCalls[3],ry,sizeof ry)) return false;
    const auto queryCode=base+0x2b5eb0;
    constexpr unsigned char querySig[]={0xa1,0,0xa6,0xe1,0,0x8b,0x15,4,0xa6,0xe1,0};
    if(!Readable(queryCode,sizeof querySig,base)||std::memcmp(queryCode,querySig,sizeof querySig)) return false;
    constexpr unsigned length=AwardCalls[3]+5-AwardCalls[0];
    DWORD protection=0;
    auto* start=base+AwardCalls[0];
    if(!VirtualProtect(start,length,PAGE_EXECUTE_READWRITE,&protection)) return false;
    for(unsigned i=0;i<_countof(AwardCalls);++i) {
        auto* call=base+AwardCalls[i];
        const auto replacement=i<2?reinterpret_cast<std::uintptr_t>(&AwardSingleHook):reinterpret_cast<std::uintptr_t>(&AwardPairHook);
        const auto delta=static_cast<std::uint32_t>(replacement-reinterpret_cast<std::uintptr_t>(call+5));
        std::memcpy(call+1,&delta,4);
    }
    FlushInstructionCache(GetCurrentProcess(),start,length);
    DWORD ignored=0;
    VirtualProtect(start,length,protection,&ignored);
    return true;
}
