#include "../Source/PacePatch.h"
#include <cassert>
#include <cstdio>
int main() {
    const auto trial=SimPace::Candidate();
    unsigned differences=0;
    for(std::size_t i=0;i<trial.size();++i) {
        const bool edited=std::find(SimPace::Centers.begin(),SimPace::Centers.end(),i)!=SimPace::Centers.end();
        if(edited){assert(SimPace::Stock[i]==5 && trial[i]==6);++differences;}
        else if(std::find(SimPace::DrawLimits.begin(),SimPace::DrawLimits.end(),i)!=SimPace::DrawLimits.end()){assert(SimPace::Stock[i]==10&&trial[i]==11);++differences;}
        else assert(trial[i]==SimPace::Stock[i]);
    }
    assert(differences==6 && SimPace::Candidate(5,10)==SimPace::Stock);
    assert(SimPace::Duration(0,0,0,0,5,false)==0);
    assert(SimPace::Duration(25,4,4,4,5,false)==26);
    assert(SimPace::Duration(25,4,4,4,6,false)==27);
    assert(SimPace::Duration(25,4,4,4,5,true)==13);
    assert(SimPace::Duration(25,4,4,4,6,true)==13);
    assert(SimPace::Duration(59,0,0,0,6,false)==60);
    unsigned cases=0;
    for(int base=15;base<=50;++base)
      for(int a=0;a<10;++a)for(int b=0;b<10;++b)for(int c=0;c<10;++c) {
        assert(SimPace::Duration(base,a,b,c,6,false)==SimPace::Duration(base,a,b,c,5,false)+1);
        ++cases;
      }
    for(int base=15;base<=50;++base){
        int total=0;
        for(int a=0;a<11;++a)for(int b=0;b<11;++b)for(int c=0;c<11;++c)
            total+=SimPace::Duration(base,a,b,c,6,false);
        assert(total==1331*(base+1));
    }
    std::printf("Verified six immediate operands, %u ordinary clock cases and exact half-step mean.\n",cases);
}
