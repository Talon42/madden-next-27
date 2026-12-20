// Include after the Patch 6 Match/Within helpers in OwnerCashTrial's anonymous namespace.
namespace FinanceNewsBillions {
constexpr unsigned kPrintRva = 0x3fe1a4;
constexpr unsigned kSignedLiteral = 0x454800, kResignedLiteral = 0x454784;
constexpr unsigned kSignedBlockRva = 0x2fdf8c, kResignedBlockRva = 0x2fe007;
constexpr unsigned kCallOffset = 6;
constexpr char kSignedM[] = "The %s have signed %s (%s) to a %d year deal worth $%.2fM.";
constexpr char kResignedM[] = "The %s have re-signed %s (%s) to a %d year deal worth $%.2fM.";
constexpr char kSignedB[] = "The %s have signed %s (%s) to a %d year deal worth $%.2fB.";
constexpr char kResignedB[] = "The %s have re-signed %s (%s) to a %d year deal worth $%.2fB.";
constexpr unsigned char kSignedBlock[] = {
    0x68,0x00,0x48,0x85,0x00,0x51,0xe8,0x0d,0x02,0x10,0x00,0x83,0xc4,0x20,
    0xe9,0xfc,0xfe,0xff,0xff
};
constexpr unsigned char kResignedBlock[] = {
    0x68,0x84,0x47,0x85,0x00,0x50,0xe8,0x92,0x01,0x10,0x00,0x83,0xc4,0x20,
    0xe9,0x81,0xfe,0xff,0xff
};

using Print = int (__cdecl*)(char*,const char*,...);
static Print nativePrint = nullptr;
static const char* nativeSigned = nullptr;
static const char* nativeResigned = nullptr;
static int __cdecl PrintStory(char* dest,const char* fmt,const char* team,
                              const char* player,const char* position,int years,double millions) {
    // These are the two original variadic calls with the same argument shape.
    // Pass the original pointer and double unchanged for all sub-billion amounts.
    if(millions >= 1000.0) {
        if(fmt==nativeSigned)
            return nativePrint(dest,kSignedB,team,player,position,years,millions/1000.0);
        if(fmt==nativeResigned)
            return nativePrint(dest,kResignedB,team,player,position,years,millions/1000.0);
    }
    return nativePrint(dest,fmt,team,player,position,years,millions);
}

struct Transaction {
    unsigned char* sites[2]{};
    DWORD old[2]{};
    unsigned unlocked=0;

    Transaction()=default;
    Transaction(const Transaction&)=delete;
    Transaction& operator=(const Transaction&)=delete;
    ~Transaction(){ Finish(); }

    static bool Validate(const unsigned char* base) {
        return Match(base+kSignedBlockRva,kSignedBlock,base)
            && Match(base+kResignedBlockRva,kResignedBlock,base)
            && Within(base+kSignedLiteral,sizeof kSignedM,base)
            && std::memcmp(base+kSignedLiteral,kSignedM,sizeof kSignedM)==0
            && Within(base+kResignedLiteral,sizeof kResignedM,base)
            && std::memcmp(base+kResignedLiteral,kResignedM,sizeof kResignedM)==0
            && Within(base+kPrintRva,1,base);
    }

    bool Prepare(unsigned char* base) {
        if(unlocked || !Validate(base))return false;
        sites[0]=base+kSignedBlockRva+kCallOffset;
        sites[1]=base+kResignedBlockRva+kCallOffset;
        // The two callsites straddle a page boundary: acquire both before
        // writing either, and retain each page's original protection.
        for(unsigned i=0;i<2;++i) {
            if(!VirtualProtect(sites[i],5,PAGE_EXECUTE_READWRITE,&old[i])){
                Finish();
                return false;
            }
            ++unlocked;
        }
        nativePrint=reinterpret_cast<Print>(base+kPrintRva);
        nativeSigned=reinterpret_cast<const char*>(base+kSignedLiteral);
        nativeResigned=reinterpret_cast<const char*>(base+kResignedLiteral);
        return true;
    }

    bool Commit() {
        if(unlocked!=2)return false;
        for(unsigned i=0;i<2;++i) {
            // Replace only rel32. The call opcode and all arguments stay native.
            const auto delta=static_cast<std::uint32_t>(
                reinterpret_cast<std::uintptr_t>(&PrintStory)-
                reinterpret_cast<std::uintptr_t>(sites[i]+5));
            std::memcpy(sites[i]+1,&delta,sizeof delta);
        }
        bool flushed=true;
        for(unsigned i=0;i<2;++i)
            if(!FlushInstructionCache(GetCurrentProcess(),sites[i],5))flushed=false;
        if(!flushed) {
            // Both guarded writes can still roll back while both pages are open.
            std::memcpy(sites[0]+1,kSignedBlock+kCallOffset+1,4);
            std::memcpy(sites[1]+1,kResignedBlock+kCallOffset+1,4);
            for(unsigned i=0;i<2;++i)
                FlushInstructionCache(GetCurrentProcess(),sites[i],5);
        }
        const bool restored=Finish();
        return flushed&&restored;
    }

    bool Finish() {
        bool restored=true;
        while(unlocked){
            const auto i=--unlocked;
            DWORD unused=0;
            if(!VirtualProtect(sites[i],5,old[i],&unused))restored=false;
        }
        return restored;
    }
};
}
