#pragma once
#include <cstdint>
namespace LogoFilterPolicy {
enum Key : unsigned { Min,Mag,Mip,MaxMip,LodBias,AlphaTest,Count };
struct Desired { bool set[Count]{}; std::uint32_t value[Count]{}; };
template<class Ops> class StateScope {
    Ops& ops; std::uint32_t old[Count]{}; bool changed[Count]{}; bool valid=false,restored=true;
public:
    explicit StateScope(Ops& o):ops(o) {}
    StateScope(Ops& o,const Desired& desired):ops(o) {Apply(desired);}
    void Apply(const Desired& desired) {
        for(unsigned k=0;k<Count;++k)if(desired.set[k]&&!ops.Get(k,old[k]))return;
        for(unsigned k=0;k<Count;++k)if(desired.set[k]&&old[k]!=desired.value[k]){
            if(!ops.Set(k,desired.value[k])){Restore();return;}changed[k]=true;
        }
        valid=true;
    }
    bool Active()const{return valid;}
    bool Restore(){
        for(unsigned k=Count;k>0;--k)if(changed[k-1]){
            if(!ops.Set(k-1,old[k-1]))restored=false;changed[k-1]=false;
        }valid=false;return restored;
    }
    ~StateScope(){Restore();}
    StateScope(const StateScope&)=delete;StateScope& operator=(const StateScope&)=delete;
};
}
