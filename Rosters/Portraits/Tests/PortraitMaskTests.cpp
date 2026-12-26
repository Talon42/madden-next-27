#include "../Source/PortraitArchiveGuard.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
using namespace PortraitBound;
bool VerifyFile(const char* path,const std::vector<unsigned>& flips={},std::uint64_t size=ArchiveBytes){
    std::ifstream f(path,std::ios::binary);assert(f);
    unsigned pos=0;
    return VerifyMaskedArchive(size,[&](unsigned char* out,DWORD capacity,DWORD* got){
        // Small varying reads also exercise partial prefix reads.
        const DWORD request=capacity>32749?32749:capacity;
        f.read(reinterpret_cast<char*>(out),request);
        *got=static_cast<DWORD>(f.gcount());
        if(f.bad())return false;
        for(unsigned at:flips)if(at>=pos&&at-pos<*got)out[at-pos]^=1;
        pos+=*got;return true;
    });
}
int main(int argc,char** argv){
    assert(argc==2);std::ifstream f(argv[1],std::ios::binary);assert(f);
    unsigned char prefix[PrefixBytes]{};f.read(reinterpret_cast<char*>(prefix),sizeof prefix);assert(f.gcount()==sizeof prefix);
    Spans spans{};assert(Layout(prefix,sizeof prefix,spans));
    unsigned n=0,bytes=0,prior=PrefixBytes;
    for(unsigned i=0;i<Count;++i)if(Editable(i))++n;
    for(const auto& s:spans){assert(s.begin>=prior&&s.end>s.begin);prior=s.end;bytes+=s.end-s.begin;}
    assert(n==EditableCount&&bytes==MaskedBytes&&!Editable(0)&&!Editable(1)&&!Editable(1916)&&Editable(2654)&&!Editable(2655));
    assert(VerifyFile(argv[1]));
    // Real modern bitmap pixel/palette edits, both ends of authorized spans.
    assert(VerifyFile(argv[1],{spans[0].begin,spans[0].end-1,spans[1].begin,spans[1].end-1,
       spans[SpanCount-2].begin,spans[SpanCount-1].end-1}));
    const unsigned raw1=DataOffset+U32(prefix+24+8),filler=DataOffset+U32(prefix+24+8*1916);
    // Immutable metadata, raw blank/historical structure, and tail/prefix all fail.
    assert(!VerifyFile(argv[1],{raw1+64}));
    assert(!VerifyFile(argv[1],{filler+64}));
    assert(!VerifyFile(argv[1],{spans[0].begin-1}));
    assert(!VerifyFile(argv[1],{spans[0].end+1}));
    assert(!VerifyFile(argv[1],{ArchiveBytes-1}));
    assert(!VerifyFile(argv[1],{14}));
    assert(!VerifyFile(argv[1],{24}));
    assert(!VerifyFile(argv[1],{},ArchiveBytes-1));
    std::array<unsigned char,16> buf{};buf.fill(0xff);
    unsigned cursor=0;
    assert(MaskChunk(buf.data(),16,spans[0].begin-8,spans,cursor)==8);
    for(unsigned i=0;i<16;++i)assert(buf[i]==(i<8?0xff:0));
    std::puts("PASS real masked archive guard: authorized modern pixel/palette mutations accepted; immutable raw1/filler/metadata/tail/prefix/size mutations rejected; exact 2381 slots/4762 spans/158479360 masked bytes.");
}
