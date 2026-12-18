// Local-only Owner Mode cash comparison. Stock-format amounts still use Madden's formatter.
#include "../../../Gameplay/Runtime/ModuleRegistry.h"
#include "OwnerCashMath.h"
#include <detours.h>
#include <cstring>
#include <cwchar>

namespace OwnerCashTrial {
namespace {
constexpr std::uintptr_t kBase=0x400000;
constexpr unsigned kCashRva=0x3163e8, kFormatRva=0x27cd00, kCopyRva=0x28ead0;
constexpr unsigned kIncomeUnit=0xa42f80, kExpenseUnit=0xa42f90;
constexpr unsigned char kCashBefore[]={
    0x8b,0x35,0x80,0x2f,0xe4,0x00,0x8b,0x0d,0x90,0x2f,0xe4,0x00,
    0x0f,0xaf,0x4c,0x24,0x14,0x8b,0xc6,0x0f,0xaf,0x44,0x24,0x10,
    0x89,0x44,0x24,0x10,0x2b,0xc1,0x99,0xf7,0xfe,0x89,0x4c,0x24,0x14,0x03,0xf8
};
constexpr unsigned char kFormatBefore[]={
    0x83,0xec,0x2c,0x56,0x6a,0x01,0x6a,0x00,0x8d,0x44,0x24,0x10,0x6a,0x28,0x50
};
constexpr unsigned char kCopyBefore[]={0x8b,0x44,0x24,0x04,0x57,0x8b,0x7c,0x24,0x10};
using Formatter=char* (__cdecl*)(std::int32_t,char*,unsigned,unsigned);
using Copy=char* (__cdecl*)(char*,const char*,unsigned);
Formatter stockFormat=nullptr;
Copy gameCopy=nullptr;
const volatile std::uint32_t* incomeUnit=nullptr;
const volatile std::uint32_t* expenseUnit=nullptr;

bool Within(const void* where,std::size_t length,const void* image) {
    MEMORY_BASIC_INFORMATION m{};
    if(!VirtualQuery(where,&m,sizeof m)||m.AllocationBase!=image||m.State!=MEM_COMMIT||
       (m.Protect&(PAGE_GUARD|PAGE_NOACCESS))) return false;
    const auto off=reinterpret_cast<std::uintptr_t>(where)-reinterpret_cast<std::uintptr_t>(m.BaseAddress);
    return off<=m.RegionSize&&length<=m.RegionSize-off;
}
template<std::size_t N> bool Match(const unsigned char* where,const unsigned char (&expected)[N],const void* image){
    return Within(where,N,image)&&std::memcmp(where,expected,N)==0;
}
std::int32_t __cdecl CashSeason(std::uint32_t income,std::uint32_t expense) {
    return OwnerCashMath::SeasonNet(income,expense,*incomeUnit,*expenseUnit);
}
char* __cdecl FormatCash(std::int32_t amount,char* dest,unsigned size,unsigned kind) {
    if(dest){
        char text[40]{};
        const auto unit=(kind&0xffu)?*incomeUnit:*expenseUnit;
        if(OwnerCashMath::FormatWide(text,amount,unit)) return gameCopy(dest,text,size);
    }
    return stockFormat(amount,dest,size,kind);
}
}
Gameplay::ModuleResult Tick(const Gameplay::ModuleContext& context) {
    using S=Gameplay::ModuleStatus;
    static bool active=false;
    if(active) return {S::Active};
    auto* base=context.image;
    if(context.version!=Gameplay::GameVersion::UsPatch6||
       reinterpret_cast<std::uintptr_t>(base)!=kBase) return {S::Unsupported};
#ifdef MADDEN_FINANCE_CANDIDATE
    if(!Gameplay::HasFinanceTemplate())return {S::Stock,L"Matching finance template not installed"};
#else
    wchar_t path[MAX_PATH]{};
    const auto n=GetModuleFileNameW(nullptr,path,_countof(path));
    if(!n||n>=_countof(path)) return {S::Failed,L"Game directory unavailable"};
    auto* slash=std::wcsrchr(path,L'\\');
    if(!slash||wcscpy_s(slash+1,_countof(path)-(slash+1-path),L"OwnerCashTrial.enabled"))
        return {S::Failed,L"Cash trial marker path unavailable"};
    const auto attrs=GetFileAttributesW(path);
    if(attrs==INVALID_FILE_ATTRIBUTES||(attrs&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT)))
        return {S::Stock};
#endif

    auto* cash=base+kCashRva;
    auto* fmt=base+kFormatRva;
    constexpr unsigned char next[]={0xeb,0xaf}; // stock jump back to the next DB row
    if(!Match(cash,kCashBefore,base)||!Match(cash+sizeof kCashBefore,next,base)||
       !Match(fmt,kFormatBefore,base)||!Match(base+kCopyRva,kCopyBefore,base)||
       !Within(base+kIncomeUnit,4,base)||!Within(base+kExpenseUnit,4,base))
        return {context.startup?S::Pending:S::Failed,L"Stock cash calculation or formatter did not match"};

    // Original stack holds income [esp+10h] and expenses [esp+14h].
    // cdecl arguments right-to-left; both pushes encode the same displacement.
    // EDI remains the accumulator in native units. The following fetch overwrites
    // caller-saved registers. Row inputs are overwritten by the next DB fetch.
    unsigned char patch[sizeof kCashBefore]{};
    std::memset(patch,0x90,sizeof patch);
    constexpr unsigned char sequence[]={0xff,0x74,0x24,0x14,0xff,0x74,0x24,0x14,
        0xe8,0,0,0,0,0x83,0xc4,0x08,0x03,0xf8};
    std::memcpy(patch,sequence,sizeof sequence);
    const auto delta=static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&CashSeason)-
                                               reinterpret_cast<std::uintptr_t>(cash+13));
    std::memcpy(patch+9,&delta,sizeof delta);

    incomeUnit=reinterpret_cast<const volatile std::uint32_t*>(base+kIncomeUnit);
    expenseUnit=reinterpret_cast<const volatile std::uint32_t*>(base+kExpenseUnit);
    stockFormat=reinterpret_cast<Formatter>(fmt);
    gameCopy=reinterpret_cast<Copy>(base+kCopyRva);
    DWORD old=0;
    if(!VirtualProtect(cash,sizeof patch,PAGE_EXECUTE_READWRITE,&old))
        return {S::Failed,L"Cash conversion unchanged"};
    // Install the formatter first; the annual arithmetic is untouched if it fails.
    const bool began=DetourTransactionBegin()==NO_ERROR;
    bool attached=false;
    if(began){
        if(DetourUpdateThread(GetCurrentThread())==NO_ERROR&&
           DetourAttach(&(PVOID&)stockFormat,FormatCash)==NO_ERROR)
            attached=DetourTransactionCommit()==NO_ERROR;
        else DetourTransactionAbort();
    }
    if(attached) std::memcpy(cash,patch,sizeof patch);
    const bool flushed=!attached||FlushInstructionCache(GetCurrentProcess(),cash,sizeof patch);
    DWORD unused=0;
    const bool restored=VirtualProtect(cash,sizeof patch,old,&unused)!=0;
    active=attached;
    if(!attached||!flushed||!restored)
        return {S::Failed,L"Cash trial hook, page protection or cache check failed"};
    return {S::Active,L"Owner annual cash arithmetic and large-amount formatter use wide dollars"};
}
}
