#include "../Source/CoachTeamInfoLayout.h"
#include <vector>
#include <fstream>
#include <iterator>
#include <iostream>
#include <cassert>
using namespace CoachTeamInfoLayout;
std::vector<unsigned char> Read(const char* p){std::ifstream f(p,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};}
int main(int argc,char**argv){assert(argc==3);auto before=Read(argv[1]),expected=Read(argv[2]);assert(before.size()==Size&&expected.size()==Size);auto a=before;
for(unsigned g=0;g<24;++g)for(unsigned s=0;s<60;++s){a=before; if(g==Group&&s==Scene)continue;assert(!Patch(g,s,a.data(),a.size())&&a==before);}
for(size_t i=0;i<sizeof Quad;++i){a=before;a[QuadOffset+i]^=1;auto changed=a;assert(!Patch(Group,Scene,a.data(),a.size())&&a==changed);}
a=before;assert(!Patch(Group,Scene,a.data(),a.size()-1)&&a==before);assert(!Patch(Group,Scene,nullptr,Size));assert(Patch(Group,Scene,a.data(),a.size())&&a==expected);assert(!Patch(Group,Scene,a.data(),a.size())&&a==expected);std::cout<<"Coach Team Information layout tests PASS\n";
}
