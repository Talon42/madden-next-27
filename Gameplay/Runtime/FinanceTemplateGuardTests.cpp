#include "FinanceTemplateGuard.h"
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iterator>
int wmain(int argc,wchar_t** argv) {
    auto check=[](bool b){if(!b)std::abort();};
    check(argc==5);
    for(int i=1;i<=3;++i)check(FinanceTemplateGuard::MatchesFile(argv[i]));
    check(!FinanceTemplateGuard::MatchesFile(argv[4]));
    std::ifstream f(argv[1],std::ios::binary);
    std::vector<unsigned char> b((std::istreambuf_iterator<char>(f)),std::istreambuf_iterator<char>());
    std::array<FinanceTemplateGuard::Span,FinanceTemplateGuard::names.size()> spans{};
    check(FinanceTemplateGuard::Collect(b.data(),b.size(),spans));
    // Any change to the protected table bytes must fail; outside bytes are independent.
    for(auto s:spans){auto at=static_cast<size_t>(s.data-b.data());b[at+8]^=1;check(!FinanceTemplateGuard::Matches(b.data(),b.size()));b[at+8]^=1;}
    auto end=b.size()-1;b[end]^=1;check(FinanceTemplateGuard::Matches(b.data(),b.size()));b[end]^=1;
    check(!FinanceTemplateGuard::Matches(b.data(),b.size()-1));
    b[4]=0xff;check(!FinanceTemplateGuard::Matches(b.data(),b.size()));
    std::puts("Finance template guard tests passed: prior release, staged, current, narrow and mutations");
}
