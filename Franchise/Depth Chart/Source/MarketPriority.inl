// US Patch 6. This module only observes bids and can take the existing
// unsuccessful resolution branch. No transaction or roster writes here.
#include "MarketPriority.h"
namespace MarketPriority {
using Submit=int(__cdecl*)(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned*);
using Counts=int(__cdecl*)(unsigned,unsigned,unsigned*,void*,void*,void*,void*);
using Minimum=void(__cdecl*)(unsigned,unsigned*);
using Interest=int(__cdecl*)(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned*);
using Threshold=void(__cdecl*)(unsigned,unsigned,unsigned*,unsigned*);
using FirstHit=unsigned(__cdecl*)(unsigned,unsigned,unsigned,unsigned,unsigned);
using Injured=unsigned char(__cdecl*)(unsigned);
Submit submit=nullptr;
void* resolve=nullptr;
void* decline=nullptr;
constexpr unsigned Missing=0x7fff;
Bid observed[Missing]{};
unsigned notes=0,requiredNotes=0;

int __cdecl ObserveBid(unsigned id,unsigned team,unsigned total,unsigned bonus,unsigned years,
                       unsigned score,unsigned kind,unsigned* status) {
    const bool automatic=_ReturnAddress()==image+0x32d57e;
    const int rc=submit(id,team,total,bonus,years,score,kind,status);
    if(id<Missing) {
        // Never infer CPU authorship from CFFA or the team's human flag.
        // Any UI submission invalidates the earlier mark for this player.
        if(!automatic)observed[id]={};
        else if(!rc && status && *status>=1 && *status<=6 && team<32)
            observed[id]={team,total,bonus,years};
    }
    return rc;
}

bool Collect(Coverage& coverage,unsigned team,unsigned group,unsigned room,unsigned exclude=Missing) {
    constexpr char open[]="declare \x8a cursor for select * from 'LPAF' where ('GIFP' = \x83) and ('PRDP' = \x85)\n";
    constexpr char fetch[]="fetch from \x8a 'DIGP' into \x85 and 'RVOP' into \x85 and 'DBAF' into \x85 and 'ASEP' into \x85 and 'OBEP' into \x85 and 'LCEP' into \x85 and 'ASTP' into \x85 and 'OBSP' into \x85 and 'NOCP' into \x85\n";
    constexpr char player[]="select 'DIGT' into \x85 and 'PRYP' into \x85 and 'ROMP' into \x85 and 'ITPP' into \x85 and 'HPCP' into \x85 from 'YALP' where ('DIGP' = \x85)\n";
    Cursor cursor{0,0,0xffffffffu,0};
    int rc=query(nullptr,open,&cursor,0u,group);
    unsigned rows=0;
    while(!rc) {
        unsigned id=Missing,ovr=0,leader=0,total=0,bonus=0,years=0,bid=0,paid=0,term=0;
        rc=query(nullptr,fetch,&cursor,&id,&ovr,&leader,&total,&bonus,&years,&bid,&paid,&term);
        if(rc)break;
        if(++rows>Missing || id>=Missing || ovr>99){rc=-1;break;}
        if(id==exclude)continue;
        // Only count available asks or this club's actual leading terms.
        // Another team's bid would require an uncertain counteroffer.
        if(leader==team){total=bid;bonus=paid;years=term;}
        else if(leader!=1023)continue;
        if(!total||bonus>total||!years||years>7)continue;
        unsigned club=0,pro=0,morale=0,prior=0,personality=0;
        if(query(nullptr,player,&club,&pro,&morale,&prior,&personality,id)){rc=-1;break;}
        if(club!=1009||personality>2||reinterpret_cast<Injured>(image+0x2f62f0)(id))continue;
        const unsigned hit=reinterpret_cast<FirstHit>(image+0x306ec0)(total,bonus,years,1,pro);
        if(!hit||hit>room)continue;
        // Mirror the 72B140 fill gates without opening its shared ranking
        // cursor or recalculating PWRA during the outstanding-bid walk.
        unsigned minMorale=0,minScore=0,score=0;
        reinterpret_cast<Threshold>(image+0x3371a0)(personality,ovr,&minMorale,&minScore);
        if(prior==team && morale<minMorale)continue;
        if(reinterpret_cast<Interest>(image+0x337230)(id,team,total,bonus,years,&score)){rc=-1;break;}
        if(score>=minScore)coverage.Consider(group,hit);
    }
    const int closed=cursor.handle ? reinterpret_cast<CloseCursor>(image+0x2b3750)(&cursor) : 0;
    return !closed && (rc==0x14||rc==0x15||rc==0x17);
}

bool Review(const unsigned* frame,unsigned hit) {
    // ESP at 72D07D. The loop fetched FABD, PGID, PTSA, PSBO, PCON
    // and PDRP from FAPL. EDI still holds PSA0+PSB0 before MOV EDI,1.
    const unsigned team=frame[0x10/4],id=frame[0x18/4],group=frame[0x88/4];
    if(team>=32||id>=Missing||group>=Groups||!hit||frame[0x34/4]!=1||frame[0x6c/4]!=1)return false;
    const Bid actual{team,frame[0x2c/4],frame[0x24/4],frame[0x20/4]};
    const Bid stamp=observed[id];
    observed[id]={};
    if(!stamp.Same(actual))return false;
    const unsigned cap=frame[0x8c/4],payroll=frame[0x84/4];
    if(cap<=payroll || cap>0x7fffffff)return false;
    const unsigned room=cap-payroll;
    unsigned counts[Groups]{},minimum[Groups]{};
    if(reinterpret_cast<Counts>(image+0x2e9420)(team,1,counts,nullptr,nullptr,nullptr,nullptr))return false;
    reinterpret_cast<Minimum>(image+0x31de30)(1,minimum);
    Coverage coverage;
    const bool check=coverage.Check(stamp,actual,group,counts,minimum);
    if(check) {
        if(!*reinterpret_cast<const unsigned*>(image+0xa434d8))return false;
        for(unsigned g=0;g<Groups;++g)if(coverage.need[g]&&!Collect(coverage,team,g,room)) {
            if(notes++<120)Gameplay::LogFormat(L"market-priority","Read failed team=%u group=%u, stock resolution.",team,g);
            return false;
        }
    }
    // Read-only diagnostics for genuine mandatory bids near cap. The current
    // player is excluded from alternate coverage; native acceptance, relief,
    // manual permissions and roster transactions remain untouched. Limit reads
    // to a bounded sample, not a spending threshold or a synthetic reserve.
    if(!check && counts[group]<minimum[group] && requiredNotes<160 && room<=cap/25 &&
       *reinterpret_cast<const unsigned*>(image+0xa434d8)) {
        ++requiredNotes;
        Coverage shadow;
        if(shadow.Check(stamp,actual,group,counts,minimum,true)) {
            bool complete=true;
            for(unsigned g=0;g<Groups;++g)if(shadow.need[g]&&!Collect(shadow,team,g,room,id)) {complete=false;break;}
            if(complete) {
                const auto e=shadow.Required(room,hit,group);
                Gameplay::LogFormat(L"required-bid-shadow","team=%u id=%u group=%u room=%u hit=%u missing=%u alternative_same=%u alternative_slots=%u alternative_cost=%u offered_slots=%u offered_cost=%u cheaper_covers_more=%u native_relief_needed=%u",
                    team,id,group,room,hit,e.missing,e.cheapestSameGroup,e.alternateSlots,e.alternateCost,e.withSlots,e.withCost,unsigned(e.cheaperAlternativePreservesSlots),unsigned(hit>room));
            } else Gameplay::LogFormat(L"required-bid-shadow","team=%u id=%u group=%u read failed; stock resolution",team,id,group);
        }
    }
    const bool skip=check && coverage.Displaces(room,hit);
    if((skip || team==1) && notes++<120)
        Gameplay::LogFormat(L"market-priority","team=%u id=%u group=%u count=%u min=%u room=%u hit=%u T=%u/%u coverage=%u defer=%u",
            team,id,group,counts[group],minimum[group],room,hit,counts[5],minimum[5],coverage.AffordableCost(room),unsigned(skip));
    return skip;
}

int __cdecl Decide(const unsigned* frame,unsigned hit) {
    __try {return Review(frame,hit)?1:0;}
    __except(EXCEPTION_EXECUTE_HANDLER) {return 0;}
}
__declspec(naked) void BeforeResolution() {
    __asm {
        pushad
        lea eax,[esp+32]
        push edi
        push eax
        call Decide
        add esp,8
        test eax,eax
        popad
        jnz deferred
        jmp dword ptr [resolve]
    deferred:
        mov edi,1
        mov eax,01ch
        jmp dword ptr [decline]
    }
}

#ifdef MADDEN_MARKET_DEADLINE_TRIAL
#include "MarketDeadline.inl"
#endif
bool Install() {
    static_assert(sizeof(void*)==4,"Patch 6 x86 only");
    struct Pin {unsigned rva; unsigned char bytes[12];};
    static constexpr Pin pins[]={
#ifdef MADDEN_MARKET_DEADLINE_TRIAL
        {0x32ce2f,{0x6a,1,0x6a,1,0x68,0xa4,0x8b,0x86,0,0x57,0xe8,0x72}},
        {0x32ce58,{0x53,0x55,0x8d,0x4c,0x24,0x44,0x51,0x68,0x78,0x8b,0x86,0}},
        {0x32d1f9,{0x8d,0x54,0x24,0x44,0x52,0xe8,0x4d,0x65,0xf8,0xff,0x8b,0xf0}},
        {0x32d224,{0x8b,0x44,0x24,0x68,0x85,0xc0,0x0f,0x8e,0xc2,3,0,0}},
        {0x32d19e,{0xe8,0xed,0xee,0xff,0xff,0x8b,0xf0,0x83,0xc4,0x0c,0x85,0xf6}},
        {0x32c12d,{0xe8,0x4e,0xdb,0xff,0xff,0x83,0xc4,4,0x5f,0x5e,0x5b,0x83}},
        {0x32d5f2,{0x8b,0xb4,0x24,0x5c,1,0,0,0xe8,0xa2,0xd4,0xff,0xff}},
#endif
        {0x32ba40,{0x83,0xec,0x1c,0x8d,0x44,0x24,0x03,0x50,0x68,0x94,0x7c,0x86}},
        {0x32d579,{0xe8,0xc2,0xe4,0xff,0xff,0x8b,0xf0,0x83,0xc4,0x20,0x3b,0xf7}},
        {0x32d03a,{0x8b,0xac,0x24,0x84,0,0,0,0x2b,0xac,0x24,0x8c,0}},
        {0x32d07d,{0x8b,0x44,0x24,0x34,0xbf,1,0,0,0,0x3b,0xc7,0x0f}},
        {0x32d08e,{0x85,0xed,0x7e,0x2b,0x8b,0x84,0x24,0x88,0,0,0,0x8b}},
        {0x32d193,{0x8b,0x4c,0x24,0x10,0x8b,0x54,0x24,0x18,0x50,0x51,0x52,0xe8}},
        {0x2e9420,{0x81,0xec,0xb4,1,0,0,0x8b,0x84,0x24,0xbc,1,0}},
        {0x31de30,{0x8b,0x44,0x24,4,0x83,0xe8,0,0x56,0x74,0x46,0x48,0x74}},
        {0x3371a0,{0x8b,0x44,0x24,8,0x83,0xf8,0x3c,0x73,7,0xb9,5,0}},
        {0x337230,{0x81,0xec,0x5c,1,0,0,0xa1,0xdc,0x34,0xe4,0,0x55}},
        {0x2f62f0,{0x51,0x8b,0x44,0x24,8,0x53,0x50,0x8d,0x4c,0x24,8,0x51}},
        {0x306ec0,{0x8b,0x4c,0x24,0x14,0x8b,0x54,0x24,4,0x83,0xec,0x38,0x56}},
        {0x2b3750,{0x8b,0x54,0x24,4,0x8b,0x42,0x0c,0x85,0xc0,0x74,0x7a,0xc7}}
    };
    if(reinterpret_cast<std::uintptr_t>(image)!=0x400000)return false;
    for(const auto& p:pins)if(!Match(image+p.rva,p.bytes,sizeof p.bytes))return false;
    submit=reinterpret_cast<Submit>(image+0x32ba40);
    resolve=const_cast<unsigned char*>(image+0x32d07d);
    decline=const_cast<unsigned char*>(image+0x32d193);
#ifdef MADDEN_MARKET_DEADLINE_TRIAL
    Deadline::clamp=const_cast<unsigned char*>(image+0x32ce2f);
    Deadline::finish=const_cast<unsigned char*>(image+0x32d224);
#endif
    if(DetourTransactionBegin()!=NO_ERROR)return false;
    if(DetourUpdateThread(GetCurrentThread())!=NO_ERROR ||
#ifdef MADDEN_MARKET_DEADLINE_TRIAL
       DetourAttach(&Deadline::clamp,reinterpret_cast<void*>(&Deadline::Start))!=NO_ERROR ||
       DetourAttach(&Deadline::finish,reinterpret_cast<void*>(&Deadline::Closed))!=NO_ERROR ||
#endif
       DetourAttach(reinterpret_cast<void**>(&submit),reinterpret_cast<void*>(&ObserveBid))!=NO_ERROR ||
       DetourAttach(&resolve,reinterpret_cast<void*>(&BeforeResolution))!=NO_ERROR) {
        DetourTransactionAbort();
        return false;
    }
    return DetourTransactionCommit()==NO_ERROR;
}
}
