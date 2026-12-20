#include "../Source/NextBundleFormat.h"
#include <fstream>
#include <iterator>
#include <vector>
#include <cassert>

using Bytes=std::vector<unsigned char>;
static void WriteWord(Bytes& b,std::size_t i,std::uint32_t x){
    for(unsigned j=0;j<4;++j)b[i+j]=static_cast<unsigned char>(x>>(8*j));
}
static void Stamp(Bytes& b){WriteWord(b,12,NextBundle::Crc(b.data()+16,b.size()-16));}
static Bytes Read(const char* path){
    std::ifstream f(path,std::ios::binary);
    return Bytes(std::istreambuf_iterator<char>(f),{});
}
int main(int argc,char** argv){
    assert(argc==3);
    const auto real=Read(argv[1]);
    const auto old=Read(argv[2]);
    NextBundle::Span s;
    auto parse=[&](const Bytes& b){return NextBundle::Find(b.data(),b.size(),"OUIM",s);};
    assert(parse(real)&&NextBundle::OwnerData(s));
    assert(s.size==old.size()&&!std::memcmp(s.data,old.data(),s.size));
    auto b=real;b.back()^=1;
    assert(!parse(b)&&!s.data);
    b=real;WriteWord(b,4,2);assert(!parse(b));
    b=real;b.pop_back();Stamp(b);assert(!parse(b));
    b=real;b.push_back(0);Stamp(b);assert(!parse(b));
    b=real;WriteWord(b,20,0xffffffffu);Stamp(b);assert(!parse(b));
    b=real;WriteWord(b,8,2);b.insert(b.end(),real.begin()+16,real.end());Stamp(b);assert(!parse(b));
    b=real;b[16]='Z';Stamp(b);assert(parse(b)&&!s.data);
    b=real;WriteWord(b,28,33);Stamp(b);assert(parse(b)&&!NextBundle::OwnerData(s));
}
