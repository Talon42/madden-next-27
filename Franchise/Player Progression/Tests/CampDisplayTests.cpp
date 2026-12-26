#include "../Source/CampDisplay.h"
#include <sstream>
#include <cassert>
#include <cstdio>
using namespace CampDisplay;
int main(){
    static_assert(Index(0x52564f50)==0);
    for(unsigned i=0;i<Fields;++i)assert(Index(Codes[i])==static_cast<int>(i));
    assert(Index(0)==-1&&Index(Four('P','K','R','T'))==-1);
    Tape t{};t.year=1;t.seed=99;t.kind=Opening::Camp;
    for(int i=0;i<1200;++i){Identity k{i,i,1-25,1-3};Ratings r{};r.fill(75);t.rows.emplace(k,r);}
    assert(t.Complete());
    Identity same{10,10,-24,-2},reuse{10,11,-24,-2};assert(t.Value(same,0)==75&&t.Value(reuse,0)==-1);
    Ratings newR{};newR.fill(80);assert(!t.rows.emplace(same,newR).second&&t.Value(same,0)==75);
    assert(t.rows.emplace(reuse,newR).second&&t.Value(reuse,0)==80);
    std::ostringstream encoded(std::ios::binary);assert(EncodeSection(encoded,&t,1234,99));
    auto bytes=encoded.str();Tape loaded{};
    std::istringstream good(bytes,std::ios::binary);assert(DecodeSection(good,1234,99,loaded)&&loaded.rows==t.rows);
    for(std::size_t pos:{0u,8u,16u,24u,32u,40u,100u,static_cast<unsigned>(bytes.size()-1)}){
        auto bad=bytes;bad[pos]^=1;std::istringstream in(bad,std::ios::binary);Tape r{};assert(!DecodeSection(in,1234,99,r));
    }
    for(auto bad:{bytes.substr(0,bytes.size()-1),bytes+"x"}){
        std::istringstream in(bad,std::ios::binary);Tape r{};assert(!DecodeSection(in,1234,99,r));
    }
    std::ostringstream empty(std::ios::binary);assert(EncodeSection(empty,nullptr,1234,99)&&empty.str().size()==48);
    std::istringstream emptyIn(empty.str(),std::ios::binary);Tape absent=t;assert(DecodeSection(emptyIn,1234,99,absent)&&!absent.Complete()&&absent.year==-1&&absent.rows.empty());
    std::istringstream wrongHash(bytes,std::ios::binary),wrongSeed(bytes,std::ios::binary);assert(!DecodeSection(wrongHash,1235,99,absent)&&!DecodeSection(wrongSeed,1234,98,absent));
    t.seed=98;std::ostringstream stale(std::ios::binary);assert(EncodeSection(stale,&t,1234,99)&&stale.str()==empty.str());
    t.seed=99;t.rows.begin()->second[0]=100;std::ostringstream invalid(std::ios::binary);assert(EncodeSection(invalid,&t,1234,99)&&invalid.str()==empty.str());
    assert(!Tape{}.Complete());
    assert(OpeningPhase(0,10,200,0,1)==Opening::Camp&&OpeningPhase(1,9,0,0,0)==Opening::PreseasonNoCamp);
    unsigned cases=0;
    for(int y=-1;y<=30;++y)for(int phase=0;phase<=11;++phase)for(int kind=0;kind<=200;++kind)for(int week=0;week<24;++week)for(unsigned option=0;option<=2;++option){
        const bool yes=y>=0&&y<30&&week==0&&((option==1&&phase==10&&kind==200)||(option==0&&phase==9&&kind==0));
        assert((OpeningPhase(y,phase,kind,week,option)!=Opening::None)==yes);++cases;
    }
    assert(!ActiveView(0,175,22)&&ActiveView(0,150,22)&&ActiveView(10,200,0));
    std::printf("PASS %u opening phase cases, all 20 native fields, wire checksum/truncation, exact identity/reuse and no overwrite.\n",cases);
}
