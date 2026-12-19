// Verified Owner Mode arithmetic, plus the native finance UI display functions.
// Values below one billion keep the exact stock renderer.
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
constexpr unsigned kSalaryFormatRva=0x27b4d0,kDollarFormatRva=0x27b5c0,kTokenFormatRva=0x327c60;
constexpr unsigned kQueryRva=0x2b5eb0,kSalaryUnitQueryRva=0x45d8cc,kBoundedFormatRva=0x28f3d0;
constexpr char kSalaryUnitQuery[]="select 'UMAS' into \x85 from 'IRLS'\n";
constexpr unsigned char kSalaryFormatBefore[]={0x51,0x56,0x8b,0x74,0x24,0x0c,0x85,0xf6,0xc7,0x44,0x24,0x04,0x00,0x00,0x00,0x00};
constexpr unsigned char kDollarFormatBefore[]={0x8b,0x4c,0x24,0x04,0x83,0xec,0x50,0x81,0xf9,0x40,0x42,0x0f,0x00};
constexpr unsigned char kTokenFormatBefore[]={0x83,0xec,0x54,0xa1,0x00,0x61,0x8e,0x00,0x89,0x44,0x24,0x50,0x8b,0x44,0x24,0x5c};
constexpr unsigned char kBoundedFormatBefore[]={0x8b,0x4c,0x24,0x0c,0x8b,0x54,0x24,0x08,0x8d,0x44,0x24,0x10};
constexpr unsigned char kQueryBefore[]={0xa1,0x00,0xa6,0xe1,0x00,0x8b,0x15,0x04,0xa6,0xe1,0x00};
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
using SalaryFormatter=std::uintptr_t (__cdecl*)(std::int32_t,char*,unsigned);
using DollarFormatter=char* (__cdecl*)(std::int32_t,char*,unsigned);
using TokenFormatter=int (__cdecl*)(void*,std::uint32_t,char*);
using Query=int (__cdecl*)(int,const char*,...);
using BoundedFormatter=int (__cdecl*)(char*,unsigned,const char*,...);
SalaryFormatter stockSalary=nullptr;
DollarFormatter stockDollars=nullptr;
TokenFormatter stockToken=nullptr;
Query gameQuery=nullptr;
BoundedFormatter gameBounded=nullptr;
const char* salaryUnitQuery=nullptr;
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
#include "FinanceNewsBillions.inl"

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
// Salary and cap inputs are signed SAMU units, not raw dollars. Use the
// identical native unit query to preserve franchise-specific monetary scales.
std::uintptr_t __cdecl FormatSalary(std::int32_t amount,char* dest,unsigned size) {
    if(dest&&size) {
        std::uint32_t unit=0;
        if(!gameQuery(0,salaryUnitQuery,&unit)) {
            char text[40]{};
            if(OwnerCashMath::FormatWide(text,amount,unit))
                return static_cast<std::uintptr_t>(gameBounded(dest,size,"%s",text));
        }
    }
    return stockSalary(amount,dest,size);
}
// Both direct raw-dollar callers are nonnegative city-asset values. Keep
// stock behavior for other values and preserve the native string-copy ABI.
char* __cdecl FormatDollars(std::int32_t amount,char* dest,unsigned size) {
    char text[40]{};
    if(dest&&size&&amount>=0&&OwnerCashMath::FormatBillions(text,static_cast<std::uint32_t>(amount)))
        return gameCopy(dest,text,size);
    return stockDollars(amount,dest,size);
}
// News/text token receives unsigned raw dollars and appends a compact value
// to a preexisting buffer. B form is shorter than the stock >=1B M form;
// keep the same append and return semantics, without touching other tokens.
int __cdecl FormatToken(void* context,std::uint32_t amount,char* dest) {
    char text[40]{};
    if(dest&&OwnerCashMath::FormatBillions(text,amount)) {
        std::memcpy(dest+std::strlen(dest),text,std::strlen(text)+1);
        return 0;
    }
    return stockToken(context,amount,dest);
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
       !Match(base+kSalaryFormatRva,kSalaryFormatBefore,base)||
       !Match(base+kDollarFormatRva,kDollarFormatBefore,base)||
       !Match(base+kTokenFormatRva,kTokenFormatBefore,base)||
       !Match(base+kBoundedFormatRva,kBoundedFormatBefore,base)||
       !Match(base+kQueryRva,kQueryBefore,base)||
       !Within(base+kSalaryUnitQueryRva,sizeof kSalaryUnitQuery,base)||
       std::memcmp(base+kSalaryUnitQueryRva,kSalaryUnitQuery,sizeof kSalaryUnitQuery)||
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
    stockSalary=reinterpret_cast<SalaryFormatter>(base+kSalaryFormatRva);
    stockDollars=reinterpret_cast<DollarFormatter>(base+kDollarFormatRva);
    stockToken=reinterpret_cast<TokenFormatter>(base+kTokenFormatRva);
    gameQuery=reinterpret_cast<Query>(base+kQueryRva);
    gameBounded=reinterpret_cast<BoundedFormatter>(base+kBoundedFormatRva);
    salaryUnitQuery=reinterpret_cast<const char*>(base+kSalaryUnitQueryRva);
    FinanceNewsBillions::Transaction news;
    if(!news.Prepare(base)) return {context.startup?S::Pending:S::Failed,L"Stock signing news formats did not match"};
    DWORD old=0;
    if(!VirtualProtect(cash,sizeof patch,PAGE_EXECUTE_READWRITE,&old))
        return {S::Failed,L"Cash conversion unchanged"};
    // Install the formatter first; the annual arithmetic is untouched if it fails.
    const bool began=DetourTransactionBegin()==NO_ERROR;
    bool attached=false;
    if(began){
        if(DetourUpdateThread(GetCurrentThread())==NO_ERROR&&
           DetourAttach(&(PVOID&)stockFormat,FormatCash)==NO_ERROR&&
           DetourAttach(&(PVOID&)stockSalary,FormatSalary)==NO_ERROR&&
           DetourAttach(&(PVOID&)stockDollars,FormatDollars)==NO_ERROR&&
           DetourAttach(&(PVOID&)stockToken,FormatToken)==NO_ERROR)
            attached=DetourTransactionCommit()==NO_ERROR;
        else DetourTransactionAbort();
    }
    const bool newsCommitted=attached&&news.Commit();
    if(attached) std::memcpy(cash,patch,sizeof patch);
    const bool flushed=!attached||FlushInstructionCache(GetCurrentProcess(),cash,sizeof patch);
    DWORD unused=0;
    const bool restored=VirtualProtect(cash,sizeof patch,old,&unused)!=0;
    active=attached;
    if(!attached||!newsCommitted||!flushed||!restored)
        return {S::Failed,L"Cash trial hook, page protection or cache check failed"};
    return {S::Active,L"Owner annual cash arithmetic and shared finance display use wide dollars and billions"};
}
}
