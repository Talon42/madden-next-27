#include <cassert>
#include "../Source/PlayerAwards.h"
#include "PlayerAwardRows.inc"
int main() {
    assert(AwardSlot(0)==0 && AwardSlot(14)==1 && AwardSlot(1,2)==2 && AwardSlot(3,4)==3);
    assert(AwardSlot(7)==-1 && AwardSlot(2,1)==-1);
    assert(AddOpeningAwards(3,2)==5 && AddOpeningAwards(INT_MAX,1)==INT_MAX && AddOpeningAwards(-1,1)==-1);
    const auto* lamar=FindAwardRow(awardRows,12199,"Lamar","Jackson");
    const auto* garrett=FindAwardRow(awardRows,357,"Myles","Garrett");
    const auto* stafford=FindAwardRow(awardRows,12182,"Matthew","Stafford");
    assert(lamar && lamar->counts[0]==2 && garrett && garrett->counts[2]==2 && stafford && stafford->counts[0]==1);
    assert(!FindAwardRow(awardRows,12199,"Lamar","Smith"));
    assert(!FindAwardRow(awardRows,12198,"Lamar","Jackson"));
    assert(!FindAwardRow(awardRows,32767,"",""));
}
