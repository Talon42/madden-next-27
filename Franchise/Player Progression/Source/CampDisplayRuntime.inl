// Optional display-only baseline support. Included inside ReplacementProgression
// anonymous namespace; never changes the native PROR table or mechanical State.
constexpr std::array<const char*,25> DisplayFields={
 "DIGP","DIOP","DIGT","EGAP","PRYP",
 "RVOP","DPSP","RTSP","RWAP","IGAP","CCAP","HTCP","RACP","PMJP","KTBP","KATP","PHTP","AHTP","KBPP","KBRP","RPKP","CAKP","ATSP","JNIP","HGTP"};
bool DisplayMake(const std::array<int,25>& v,int year,CampDisplay::Row& row){
    if((v[2]<0||v[2]>=32)&&v[2]!=1009)return false;
    row.key={v[0],v[1],year-v[3],year-v[4]};
    for(unsigned i=0;i<CampDisplay::Fields;++i){if(v[i+5]<0||v[i+5]>99)return false;row.ratings[i]=static_cast<unsigned char>(v[i+5]);}
    return CampDisplay::ValidRow(row,year);
}
bool DisplayRoster(int year,std::map<CampDisplay::Identity,CampDisplay::Ratings>& rows){
    std::vector<std::array<int,25>> native;
    if(!ReadRows("YALP",DisplayFields,native,"where (('DIGT' < \x85) or ('DIGT' = \x85))",32,1009)||
       native.size()<CampDisplay::Minimum||native.size()>CampDisplay::Limit)return false;
    for(const auto& v:native){CampDisplay::Row row{};if(!DisplayMake(v,year,row)||!rows.emplace(row.key,row.ratings).second)return false;}
    return rows.size()==native.size();
}
bool DisplayIdentityRead(int id,int year,CampDisplay::Identity& key){
    int poid=-1,team=-1,age=-1,exp=-1;
    if(id<0||id>=32767||query(nullptr,"select 'DIOP' into \x85 and 'DIGT' into \x85 and 'EGAP' into \x85 and 'PRYP' into \x85 from 'YALP' where ('DIGP' = \x85)\n",
       &poid,&team,&age,&exp,id)||(team<0||(team>=32&&team!=1009)))return false;
    key={id,poid,year-age,year-exp};return CampDisplay::ValidIdentity(key,year);
}
void DisplayBindFresh() noexcept {
    try {
        if(displayTape.Complete()&&displayTape.year==0&&(!displayTape.seed||displayExactRebind))displayTape.seed=seed;
        else displayTape={};
        displayExactRebind=false;
    }catch(...){displayTape={};}
}
void DisplayCaptureOpening() noexcept {
    if(!displayHooksReady)return;
    try{
        std::lock_guard<std::recursive_mutex> lock(storageLock);
        Calendar c{};unsigned option=999;
        if(!CalendarRead(c)||c.mode!=2||c.oplp!=1||
           query(nullptr,"select 'ACTO' into \x85 from 'TPOM'\n",&option))return;
        const auto kind=CampDisplay::OpeningPhase(c.year,c.phase,c.kind,c.week,option);
        if(kind==CampDisplay::Opening::None)return;
        // Only exact native entry callbacks invoke this function. A failed
        // attempt is still an attempt: never take a later drilled snapshot.
        if(displayOpeningAttempt==999)return; // calendar unknown after load
        if(displayOpeningAttempt==c.year){
            // Year0 may be a fresh franchise without process restart. A
            // duplicate or prior-franchise baseline is usable only when
            // the entire actual census remains identical. Otherwise fail
            // closed, not a reset to potentially post-drill ratings.
            if(c.year==0&&displayTape.Complete()){
                std::map<CampDisplay::Identity,CampDisplay::Ratings> observed;
                displayExactRebind=DisplayRoster(c.year,observed)&&observed==displayTape.rows;
                if(!displayExactRebind){
                    displayTape={};
                    Gameplay::LogComponent(L"camp-display",L"Ambiguous repeated year-zero entry; baseline unavailable.");
                }
            }
            return;
        }
        displayOpeningAttempt=c.year;displayExactRebind=false;
        CampDisplay::Tape t{};t.year=c.year;t.kind=kind;t.seed=c.year==0?0:seed;
        if(!DisplayRoster(c.year,t.rows)||!t.Complete()){
            displayTape={};Gameplay::LogComponent(L"camp-display",L"Opening baseline unavailable; no history inferred.");return;
        }
        displayTape=std::move(t);
        Gameplay::LogFormat(L"camp-display","captured opening year=%d kind=%u players=%u",c.year,
          static_cast<unsigned>(kind),static_cast<unsigned>(displayTape.rows.size()));
    }catch(...){displayTape={};}
}
void DisplayLateFirstSeen() noexcept {
    if(!displayHooksReady||!displayTape.Complete())return;
    try{
        std::lock_guard<std::recursive_mutex> lock(storageLock);Calendar c{};
        if(!CalendarRead(c)||c.mode!=2||c.oplp!=1||c.year!=displayTape.year||
           !CampDisplay::ActiveView(c.phase,c.kind,c.week)||(displayTape.seed&&displayTape.seed!=seed))return;
        std::map<CampDisplay::Identity,CampDisplay::Ratings> now;
        if(!DisplayRoster(c.year,now))return;
        for(const auto& row:now)if(displayTape.rows.size()<CampDisplay::Limit)displayTape.rows.emplace(row);
    }catch(...){}
}
int __cdecl DisplayBaselineQuery(void* context,const char* sql,unsigned field,int* dest,unsigned pgid){
    const auto stock=[&](){return query(context,sql,field,dest,pgid);};
    if(!displayHooksReady||context||reinterpret_cast<std::uintptr_t>(sql)!=0x836be8||!dest)return stock();
    const int index=CampDisplay::Index(field);if(index<0)return stock();
    try{
        std::lock_guard<std::recursive_mutex> lock(storageLock);
        Calendar c{};
        if(!CalendarRead(c)){
            if(!enabled)return stock();
            *dest=0;return 23;
        }
        if(c.mode!=2||c.oplp!=1||!CampDisplay::ActiveView(c.phase,c.kind,c.week))return stock();
        *dest=0;
        if(!displayTape.Complete()||displayTape.year!=c.year||
           (displayTape.seed&&displayTape.seed!=seed))return 23;
        CampDisplay::Identity key{};
        if(!DisplayIdentityRead(static_cast<int>(pgid),c.year,key))return 23;
        int value=displayTape.Value(key,index);
        if(value<0&&displayTape.rows.size()<CampDisplay::Limit){
            // Genuine new identity observed after a complete Camp census.
            // Existing identities cannot be reset by trades or positions.
            std::vector<std::array<int,25>> one;
            if(ReadRows("YALP",DisplayFields,one,"where ('DIGP' = \x85)",pgid)&&one.size()==1){
                CampDisplay::Row row{};
                if(DisplayMake(one[0],c.year,row)&&row.key==key){displayTape.rows.emplace(row.key,row.ratings);value=displayTape.Value(key,index);}
            }
        }
        if(value<0)return 23;
        *dest=value;return 0;
    }catch(...){*dest=0;return 23;}
}

// The display tape is part of the same already verified mechanical pair.
// No independent lookup, write, backup, rename or delete operation exists.
void DisplayRestore(CampDisplay::Tape&& next,const Header& mechanical) noexcept {
    displayTape={};displayOpeningAttempt=999;displayExactRebind=false;
    if(!displayHooksReady)return;
    try{
        Calendar c{};if(!CalendarRead(c)||c.mode!=2||c.oplp!=1)return;
        // Legacy or empty history is not proof of a pristine Camp opening.
        displayOpeningAttempt=c.year;
        if(next.year==c.year&&CampDisplay::Packable(next,mechanical.seed)){
            displayTape=std::move(next);Gameplay::LogComponent(L"camp-display",L"Embedded display baseline restored.");
        }
    }catch(...){displayTape={};}
}

// Exact two PROR query callsites and verified season-entry callbacks only.
void* displayOldQueryStock=nullptr;
void* displayDeltaQueryStock=nullptr;
void* displayOldContinue=reinterpret_cast<void*>(0x63d2d8);
void* displayDeltaContinue=reinterpret_cast<void*>(0x63d3cb);
void* displayCampStock=nullptr;
void* displayCampOuterStock=nullptr;
__declspec(naked) void DisplayOldBridge(){
    __asm {
        call DisplayBaselineQuery
        jmp dword ptr [displayOldContinue]
    }
}
__declspec(naked) void DisplayDeltaBridge(){
    __asm {
        call DisplayBaselineQuery
        jmp dword ptr [displayDeltaContinue]
    }
}
void __cdecl DisplayAfterCommon(unsigned caller,int rc){
    if(!rc&&caller!=0x779c69)DisplayCaptureOpening();
}
void __cdecl DisplayAfterOuter(int rc){if(!rc)DisplayCaptureOpening();}
__declspec(naked) void DisplayCampBridge(){
    __asm {
        call dword ptr [displayCampStock]
        pushfd
        pushad
        push dword ptr [esp+28]
        push dword ptr [esp+40]
        call DisplayAfterCommon
        add esp,8
        popad
        popfd
        ret
    }
}
__declspec(naked) void DisplayCampOuterBridge(){
    __asm {
        call dword ptr [displayCampOuterStock]
        pushfd
        pushad
        push dword ptr [esp+28]
        call DisplayAfterOuter
        add esp,4
        popad
        popfd
        ret
    }
}
