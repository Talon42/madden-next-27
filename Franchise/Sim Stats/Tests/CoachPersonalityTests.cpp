#include "../Source/CoachPersonalityPatch.h"
#include <cstdio>
#include <cstdlib>
int main() {
    using namespace CoachPersonality;
    int counts[18]={};unsigned sum=0;
    int aggressionCounts[46]={};unsigned aggressionSum=0;
    int carryCounts[46]={};unsigned carrySum=0;
    for(std::uint32_t id=0;id<511;++id){
        const int v=PassShare(id,nullptr);
        if(v<48||v>65||v!=PassShare(id,nullptr))return 1;
        ++counts[v-48];sum+=static_cast<unsigned>(v);
        const int ag=Aggression(id,nullptr);
        if(ag<45||ag>90||ag!=Aggression(id,nullptr))return 5;
        ++aggressionCounts[ag-45];aggressionSum+=static_cast<unsigned>(ag);
        const int rb=CarryShare(id,nullptr);
        if(rb<55||rb>100||rb!=CarryShare(id,nullptr))return 7;
        ++carryCounts[rb-55];carrySum+=static_cast<unsigned>(rb);

        for(auto name:{"T.Kelce","G.Van Roten","D.Fowler Jr","A.Jones Sr","01234567890123456"}){
            const int n=PassShare(id,name);if(n<48||n>65||n!=PassShare(id,name))return 2;
            const int rbNamed=CarryShare(id,name);
            if(rbNamed<55||rbNamed>100||rbNamed!=CarryShare(id,name))return 8;
        }
    }
    int carryBins=0;for(int n:carryCounts)carryBins+=n!=0;
    if(carryBins<30||carrySum<511*75u||carrySum>511*81u)return 9;
    if(ArgumentCount(CreatedQueryStock)!=22||ArgumentCount(CreatedQueryCarry)!=23)return 10;
    int aggressionBins=0;for(int n:aggressionCounts)aggressionBins+=n!=0;
    if(aggressionBins<30||aggressionSum<511*65u||aggressionSum>511*70u)return 6;
    int bins=0;for(int n:counts)bins+=n!=0;
    if(bins!=18||sum<511*55u||sum>511*58u||counts[0]>=counts[8]||counts[17]>=counts[9])return 3;
    if(Redirect(0x400000+RetiredRva,0x400000+SqlRva)!=RetiredStock||
       Redirect(0x400000+CreatedRva,0x400000+SqlRva)!=CreatedStock)return 4;
    std::printf("Coach personality: 511 IDs, all 18 bins, mean %.2f, named pass/aggression/RB profiles and both native sites validated.\n",static_cast<double>(sum)/511);
}
