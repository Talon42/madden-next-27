#include "../Source/MappedEdits.h"
#include <cstdio>
using namespace FranchiseEdit;
constexpr bool Verify() {
    Stage original{};
    original[0xAC] = 2;
    original[0x194] = 5;
    Stage done = original;
    done[0xCC] = done[0x1FC] = 1;
    if (PlanEdits(original,done).result != Result::NoChanges) return false;
    done[0xAC] = 1;
    done[0xB5] = 1; // 256 in the 10-bit face ID field.
    done[0x194] = 0;
    auto plan=PlanEdits(original,done);
    if (plan.count!=3 || plan.changes[1].field->offset!=0xB4 || plan.changes[1].after!=256 ||
        plan.changes[2].before!=5 || plan.changes[2].after!=0) return false;
    auto withFace=plan;
    if (!withFace.ResolveFace(3,2,10,0) || withFace.count!=4 ||
        withFace.changes[withFace.count-1].after!=10) return false;
    done[PreviewTendency] = 2;
    done[DerivedOverall.offset] = 87;
    if (PlanEdits(original,done).result!=Result::Unmapped) return false;
    done[0x98] = 95;
    plan=PlanEdits(original,done);
    if(plan.result!=Result::Ready || plan.count!=4 || !plan.NeedsOverall()) return false;
    if(!plan.AddOverall(92,93) || plan.count!=5 || plan.changes[4].field->offset!=0x38) return false;
    done[PositionOffset] = 2;
    if(!PlanEdits(original,done).PositionChange()) return false;
    done[PositionOffset] = 0;
    if(!CanMovePosition(1,2,4) || CanMovePosition(1,2,3) ||
       CanMovePosition(19,20,1) || !CanMovePosition(13,15,4) ||
       CanMovePosition(22,4,9)) return false;
    done[0x98] = 0;
    done[PreviewTendency] = done[DerivedOverall.offset] = 0;
    done[0x194] = 22;
    if (PlanEdits(original,done).result != Result::Invalid) return false;
    done = original;
    done[0xCC] = 2;
    if (PlanEdits(original,done).result != Result::Unmapped) return false;
    for(std::size_t i=0;i<MaxBatch+1;++i) done[Fields[i].offset]=1;
    done[0xCC]=0;
    return PlanEdits(original,done).result==Result::BatchTooLarge;
}
static_assert(Verify());
int main() { std::puts("Mapped editor: no-op, mixed edits, wide fields and atomic rejection passed."); }
