#include "Diagnostics.h"
#include <cassert>
#include <fstream>
#include <string>
#include <thread>
#include <vector>
#include <cwchar>

int main() {
    wchar_t exe[MAX_PATH]{};
    const auto len=GetModuleFileNameW(nullptr,exe,_countof(exe));
    assert(len && len<_countof(exe));
    auto* leaf=std::wcsrchr(exe,L'\\')+1;
    const auto capacity=_countof(exe)-(leaf-exe);
    assert(!wcscpy_s(leaf,capacity,L"MaddenMods.log"));
    { std::ofstream stale(exe); stale<<"previous session"; }
    assert(!wcscpy_s(leaf,capacity,L"mainapp.exe"));
    Gameplay::StartLog(exe);
    Gameplay::LogComponent(L"Display",L"Before second initializer");
    Gameplay::StartLog(exe);
    Gameplay::LogFormat(L"Schedule","Year %u\n",2026u);
    std::vector<std::thread> threads;
    for(unsigned n=0;n<3;++n) threads.emplace_back([n]{
        for(unsigned i=0;i<100;++i) Gameplay::LogFormat(L"Test","record %u:%u",n,i);
    });
    for(auto& t:threads) t.join();
    assert(!wcscpy_s(leaf,capacity,L"MaddenMods.log"));
    std::ifstream in(exe);
    std::string line;
    unsigned header=0,display=0,schedule=0,records=0;
    bool seen[3][100]{};
    while(std::getline(in,line)) {
        if(line.find("[Runtime] Madden NEXT 27 Mods")!=std::string::npos){++header;continue;}
        if(line.find("[Display] Before second initializer")!=std::string::npos){++display;continue;}
        if(line.find("[Schedule] Year 2026")!=std::string::npos){++schedule;continue;}
        const auto at=line.find("[Test] record ");
        assert(at!=std::string::npos);
        unsigned n=0,i=0;
        assert(sscanf_s(line.c_str()+at,"[Test] record %u:%u",&n,&i)==2);
        assert(n<3 && i<100 && !seen[n][i]);
        seen[n][i]=true; ++records;
    }
    assert(header==1 && display==1 && schedule==1 && records==300);
    puts("Unified log passed: session reset, non-destructive repeated initialization, 300 concurrent writes.");
}
