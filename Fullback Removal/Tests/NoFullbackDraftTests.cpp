#include "../Source/NoFullbackDraft.h"
#include <array>
#include <cstdio>

using namespace NoFullbackDraft;
static_assert(NativePosition(0) == 0 && NativePosition(1) == 1);
static_assert(NativePosition(2) == 3 && NativePosition(19) == 20);
constexpr auto stockCall = Call(FillCallRva, RangeRva);
static_assert(stockCall[0] == 0xe8 && stockCall[1] == 0x77 && stockCall[2] == 0x12 &&
              stockCall[3] == 0xfc && stockCall[4] == 0xff);

int main() {
    // All stock draws other than FB are untouched and do not use a second draw.
    bool boundsCorrect = true;
    unsigned reports = 0;
    for (unsigned stock = 0; stock < StockPositionCount; ++stock) {
        if (stock == Fullback) continue;
        unsigned draws = 0;
        const auto position = Pick([&](unsigned lower, unsigned upper) {
            boundsCorrect = boundsCorrect && lower == 0 && upper == 21;
            ++draws;
            return stock;
        }, [&](unsigned) { ++reports; });
        if (position != stock || draws != 1 || reports != 0) return 1;
    }

    // Each possible replacement is tested, including both neighbors and the upper edge.
    std::array<unsigned, StockPositionCount> occurrences{};
    for (unsigned ordinal = 0; ordinal < EligiblePositionCount; ++ordinal) {
        unsigned draws = 0;
        unsigned report = StockPositionCount;
        const auto position = Pick([&](unsigned lower, unsigned upper) {
            boundsCorrect = boundsCorrect && lower == 0 && upper == (draws == 0 ? 21u : 20u);
            return draws++ == 0 ? Fullback : ordinal;
        }, [&](unsigned replacement) { ++reports; report = replacement; });
        if (position >= occurrences.size() || draws != 2 || position != report) return 2;
        ++occurrences[position];
    }
    if (!boundsCorrect || reports != EligiblePositionCount) return 3;
    for (unsigned position = 0; position < StockPositionCount; ++position) {
        if (occurrences[position] != (position == Fullback ? 0u : 1u)) return 4;
    }

    // Existing nominal quotas remain, one leftover prospect is added per slot.
    for (const unsigned quota : {0u, 1u, 5u, 10u, 21u, 257u}) {
        std::array<unsigned, StockPositionCount> positions{};
        positions[0] = 12;
        positions[1] = 17;
        positions[3] = 23;
        for (unsigned i = 0; i < quota; ++i)
            ++positions[Pick([i](unsigned, unsigned upper) { return i % upper; }, [](unsigned) {})];
        unsigned total = 0;
        for (const auto v : positions) total += v;
        if (positions[Fullback] != 0 || total != 52 + quota) return 5;
    }
    if (NativePosition(EligiblePositionCount) == Fullback ||
        NativePosition(0xffffffffu) == Fullback) return 6;
    std::puts("Generated draft leftover coverage and count passed.");
}
