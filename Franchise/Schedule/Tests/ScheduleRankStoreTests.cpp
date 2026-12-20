#include "../Source/ScheduleRankStore.h"
#include <cstdio>

#define CHECK(condition) do {if(!(condition)) {std::fprintf(stderr,"Failed line %d\n",__LINE__);return 1;}} while(0)
int wmain(int argc,wchar_t** argv) {
    using namespace ScheduleRanks;
    CHECK(argc>=3);
    const std::wstring root=std::wstring(argv[1])+L"\\";
    Ranks a{},b{},out{};
    for(unsigned i=0;i<32;++i){a.clubs[i/4][i%4]=i;b.clubs[i/4][i%4]=31-i;}
    CHECK(Capture(root,42,a));
    CHECK(Capture(root,42,a));
    CHECK(!Capture(root,42,b));
    CHECK(Lookup(root,42,out)&&Same(a,out));
    CHECK(!Lookup(root,12,out));
    if(std::wcscmp(argv[2],L"partial")==0) {
        Handle writer(CreateFileW(StorePath(root).c_str(),FILE_APPEND_DATA,FILE_SHARE_READ,nullptr,OPEN_EXISTING,0,nullptr));
        CHECK(writer.ok());
        DWORD wrote=0; const unsigned char incomplete[]={1,2,3};
        CHECK(WriteFile(writer.value,incomplete,sizeof incomplete,&wrote,nullptr)&&wrote==sizeof incomplete);
        return 0;
    }
    if(std::wcscmp(argv[2],L"recover")==0) {
        CHECK(Capture(root,99,b));
        CHECK(Lookup(root,42,out)&&Same(a,out));
        CHECK(Lookup(root,99,out)&&Same(b,out));
    }
    return 0;
}
