#pragma once
#include <array>
#include <cstddef>
#include <cstdint>

namespace FranchiseEdit {
constexpr std::size_t StageSize = 0x204;
constexpr std::size_t MaxBatch = 12;
constexpr std::size_t MaxWrites = MaxBatch+2; // one paired face field and derived overall
constexpr std::size_t PositionOffset=0x004;
constexpr std::size_t FaceCategoryOffset=0x0A4, FaceIndexOffset=0x0B4;
using Stage = std::array<std::uint8_t, StageSize>;
struct Field {
    std::size_t offset;
    const char* key; // Four-character name as encoded for the native query engine.
    unsigned maxValue;
    bool rating = false;
};
// Patch 6 native editor ordinals cross-checked against the franchise PLAY
// schema. Keep distinct from controls that need translation, refit, or
// recalculation. In particular do not enable the native bulk writer.
constexpr std::size_t PreviewTendency=0x034; // PTEN, refreshed by the stock editor.
constexpr Field DerivedOverall{0x038, "RVOP", 99};
// Conservative floors shared with Rosters/balance_builtin_roster.py.
// Left/right counterparts compete in the same roster group.
constexpr unsigned PositionCount=21;
constexpr unsigned PositionGroup(unsigned pos) {
    switch(pos) { case 9:return 5; case 8:return 6; case 11:return 10; case 15:return 13; default:return pos; }
}
constexpr unsigned MinimumForPosition(unsigned pos) {
    constexpr unsigned minimum[]={2,3,0,4,2,4,4,2,4,4,4,4,3,4,2,4,4,2,2,1,1};
    return pos<PositionCount ? minimum[pos] : 1;
}
constexpr bool CanMovePosition(unsigned source,unsigned destination,unsigned groupCount) {
    return source<PositionCount && destination<PositionCount && groupCount>=1 &&
        (PositionGroup(source)==PositionGroup(destination) || groupCount>MinimumForPosition(source));
}
constexpr auto Fields = std::array{
    Field{PositionOffset, "SOPP", 20, true}, // PPOS, guarded against roster minima before writing
    Field{0x028, "LCHP", 5}, // PHCL
    Field{0x048, "CCAP", 99, true}, // PACC
    Field{0x04C, "IGAP", 99, true}, // PAGI
    Field{0x050, "RWAP", 99, true}, // PAWR
    Field{0x054, "KTBP", 99, true}, // PBTK
    Field{0x058, "RACP", 99, true}, // PCAR
    Field{0x05C, "HTCP", 99, true}, // PCTH
    Field{0x060, "TRKP", 99, true}, // PKRT
    Field{0x068, "CAKP", 99, true}, // PKAC
    Field{0x06C, "RPKP", 99, true}, // PKPR
    Field{0x074, "KBPP", 99, true}, // PPBK
    Field{0x07C, "KBRP", 99, true}, // PRBK
    Field{0x080, "ATSP", 99, true}, // PSTA
    Field{0x084, "RTSP", 99, true}, // PSTR
    Field{0x088, "KATP", 99, true}, // PTAK
    Field{0x08C, "AHTP", 99, true}, // PTHA
    Field{0x090, "PHTP", 99, true}, // PTHP
    Field{0x094, "PMJP", 99, true}, // PJMP
    Field{0x098, "DPSP", 99, true}, // PSPD
    Field{0x09C, "HGTP", 99, true}, // PTGH
    Field{FaceCategoryOffset, "IKSP", 2}, // category selector, not saved directly
    Field{0x0AC, "SIVP", 3}, // PVIS
    Field{0x0B0, "EYEP", 1}, // PEYE
    Field{FaceIndexOffset, "xEFP", 434}, // zero-based face row, not saved directly
    Field{0x0B8, "NEJP", 127}, // PJEN
    Field{0x0BC, "REJP", 1}, // PJER
    Field{0x0D0, "KMFP", 15}, // PFMK
    Field{0x0D4, "KENP", 3}, // PNEK
    Field{0x0D8, "ERBP", 3}, // PBRE
    Field{0x0DC, "LSTP", 7}, // PTSL
    Field{0x0E0, "LELT", 15}, // TLEL
    Field{0x0E4, "AHLT", 7}, // TLHA
    Field{0x0E8, "RWLT", 15}, // TLWR
    Field{0x0EC, "LERT", 15}, // TREL
    Field{0x0F0, "AHRT", 7}, // TRHA
    Field{0x0F4, "RWRT", 15}, // TRWR
    Field{0x0F8, "LSGP", 7}, // PGSL
    Field{0x0FC, "LELP", 15}, // PLEL
    Field{0x100, "LERP", 15}, // PREL
    Field{0x104, "RWLP", 15}, // PLWR
    Field{0x108, "AHLP", 7}, // PLHA
    Field{0x10C, "AHRP", 7}, // PRHA
    Field{0x110, "RWRP", 15}, // PRWR
    Field{0x13C, "CPMP", 3}, // PMPC
    Field{0x140, "HTLP", 1}, // PLTH
    Field{0x144, "HTRP", 1}, // PRTH
    Field{0x148, "SBSP", 127}, // PSBS
    Field{0x14C, "STMP", 127}, // PMTS
    Field{0x150, "STUP", 127}, // PUTS
    Field{0x154, "STFP", 127}, // PFTS
    Field{0x158, "SAMP", 127}, // PMAS
    Field{0x15C, "SAFP", 127}, // PFAS
    Field{0x168, "SGQP", 127}, // PQGS
    Field{0x16C, "SHMP", 127}, // PMHS
    Field{0x170, "SHFP", 127}, // PFHS
    Field{0x174, "SCMP", 127}, // PMCS
    Field{0x178, "SCFP", 127}, // PFCS
    Field{0x17C, "SSLP", 127}, // PLSS
    Field{0x180, "SPTP", 127}, // PTPS
    Field{0x184, "SSTP", 127}, // PTSS
    Field{0x188, "SSWP", 127}, // PWSS
    Field{0x18C, "SHCP", 127}, // PCHS
    Field{0x190, "STQP", 127}, // PQTS
    Field{0x194, "EGFP", 21}, // PFGE
    Field{0x19C, "YTJP", 7}, // PJTY
    Field{0x1AC, "YTSP", 3}, // PSTY
    Field{0x1B0, "MLHP", 3}, // PHLM
    Field{0x1B4, "LATP", 15}, // PTAL
    Field{0x1B8, "RATP", 15}, // PTAR
};
enum class Result { NoChanges, Ready, Unmapped, Invalid, BatchTooLarge };
struct Change {
    const Field* field{};
    unsigned before{};
    unsigned after{};
};
struct Plan {
    Result result = Result::NoChanges;
    std::array<Change, MaxWrites> changes{};
    std::size_t count = 0;
    std::size_t rejectedOffset = 0;
    constexpr bool NeedsOverall() const {
        if (result != Result::Ready) return false;
        for (std::size_t i=0; i<count; ++i) if (changes[i].field->rating) return true;
        return false;
    }
    constexpr const Change* PositionChange() const {
        if(result!=Result::Ready) return nullptr;
        for(std::size_t i=0;i<count;++i) if(changes[i].field->offset==PositionOffset) return &changes[i];
        return nullptr;
    }
    constexpr bool HasFaceSelection() const {
        if (result!=Result::Ready) return false;
        for (std::size_t i=0;i<count;++i)
            if (changes[i].field->offset==FaceCategoryOffset || changes[i].field->offset==FaceIndexOffset) return true;
        return false;
    }
    constexpr bool ResolveFace(unsigned oldFace,unsigned oldTone,unsigned newFace,unsigned newTone) {
        if (!HasFaceSelection() || oldFace>1023 || newFace>1023 || oldTone>7 || newTone>7) return false;
        std::size_t kept=0;
        for(std::size_t i=0;i<count;++i) {
            const auto offset=changes[i].field->offset;
            if(offset!=FaceCategoryOffset && offset!=FaceIndexOffset) changes[kept++]=changes[i];
        }
        count=kept;
        if(oldFace!=newFace || oldTone!=newTone) {
            // Compare both fields even if only one value changes, to guard the live pair.
            for(const auto& f:Fields) {
                if(f.offset==FaceIndexOffset) changes[count++]={&f,oldFace,newFace};
                if(f.offset==FaceCategoryOffset) changes[count++]={&f,oldTone,newTone};
            }
        }
        return true;
    }
    constexpr bool AddOverall(unsigned before,unsigned after) {
        if (!NeedsOverall() || count>=MaxWrites || before>99 || after>99) return false;
        if (before!=after) changes[count++]={&DerivedOverall,before,after};
        return true;
    }
};
constexpr unsigned Value(const Stage& stage,std::size_t i) {
    unsigned value=0;
    for(unsigned n=0;n<4;++n) value|=static_cast<unsigned>(stage[i+n])<<(8*n);
    return value;
}
constexpr Plan PlanEdits(const Stage& initial, const Stage& staged) {
    Plan plan;
    std::size_t firstDerived = StageSize;
    for (std::size_t i = 0; i < StageSize; ++i) {
        if (initial[i] == staged[i]) continue;
        if ((i == 0xCC || i == 0x1FC) && initial[i] == 0 && staged[i] == 1) continue;
        const Field* mapped = nullptr;
        const auto offset = i & ~std::size_t{3};
        if (offset==PreviewTendency || offset==DerivedOverall.offset) {
            if (firstDerived==StageSize) firstDerived=offset;
            i=offset+3;
            continue;
        }
        for (const auto& field : Fields)
            if (field.offset == offset) { mapped = &field; break; }
        if (!mapped) return {Result::Unmapped, {}, 0, i};
        const auto before=Value(initial,offset), after=Value(staged,offset);
        if (after > mapped->maxValue) return {Result::Invalid, {}, 0, offset};
        if (plan.count == MaxBatch) return {Result::BatchTooLarge, {}, 0, offset};
        plan.changes[plan.count++] = {mapped,before,after};
        i = offset + 3;
    }
    if (plan.count) plan.result = Result::Ready;
    if (firstDerived!=StageSize && !plan.NeedsOverall())
        return {Result::Unmapped, {}, 0, firstDerived};
    return plan;
}
}
