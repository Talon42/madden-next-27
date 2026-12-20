#include "../Source/HistoryMath.h"
using FranchiseHistory::Add;
using FranchiseHistory::Baseline;
constexpr FranchiseHistory::Baseline baltimore{276,208,1,18};
static_assert(Add({},baltimore).wins==276 && Add({},baltimore).percentage==570);
static_assert(Add({1,0,0,1000},baltimore).wins==277 && Add({1,0,0,1000},baltimore).losses==208);
static_assert(Add({0,0,1,500},baltimore).ties==2 && Add({0,0,1,500},baltimore).percentage==569);
static_assert(Add({},{}).percentage==0);
#include "HistoryRows.inc"
int main(){
    static_assert(sizeof(history)/sizeof(history[0])==32);
    static_assert(history[24].winningSeasons==18 && history[19].winningSeasons==67);
    return 0;
}
