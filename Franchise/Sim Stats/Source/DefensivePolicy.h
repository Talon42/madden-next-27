#pragma once
#include <cstdint>

namespace DefensivePolicy {
constexpr int Decode(int encoded) {
    if (encoded < 0 || encoded > 255) return 50;
    const int raw = (encoded * 100 + 127) / 255;
    return (255 * raw + 99) / 100 == encoded ? raw : 50;
}

constexpr int Shift(int raw, int size, int slider, int divisor, int cap, int numeratorScale = 1) {
    if (raw <= 0 || raw >= size || slider == 50 || slider < 0 || slider > 100) return 0;
    const int strength = slider > 50 ? slider - 50 : 50 - slider;
    const int numerator = numeratorScale * strength * raw * (size - raw);
    const int denominator = 50 * divisor * size;
    const int rounded = (2 * numerator + denominator) / (2 * denominator);
    const int ticks = rounded > cap ? cap : rounded;
    return slider > 50 ? ticks : -ticks;
}

// First ordinary non-QB run continuation threshold; initial stuffed-run gate is stock.
constexpr int Run(int raw, int slider) { return raw + Shift(raw, 256, slider, 2, 20); }
constexpr int Complete(int raw, int slider) { return raw - Shift(100 - raw, 100, slider, 5, 4, 2); }
constexpr int Pocket(int raw, int slider) { return raw - Shift(256 - raw, 256, slider, 8, 8); }
constexpr int Turnover(int raw, int slider) { return raw + Shift(raw, 256, slider, 8, 2); }

constexpr int LongGain(int gain, int field, int pressureShift) {
    if (gain <= 15 || field <= -30 || pressureShift == 0) return gain;
    int yards = ((pressureShift < 0 ? -pressureShift : pressureShift) + 1) / 2;
    if (yards > 2) yards = 2;
    const int adjusted = gain + (pressureShift < 0 ? -yards : yards);
    return adjusted < 15 ? 15 : adjusted;
}

constexpr std::uint32_t Mix(std::uint32_t key) {
    key = (key ^ (key >> 16)) * 0x7feb352du;
    key = (key ^ (key >> 15)) * 0x846ca68bu;
    return key ^ (key >> 16);
}

constexpr std::uint32_t Seed(std::uint32_t id, const char* name) {
    std::uint32_t key = 0x4e455854u ^ id;
    if (name) {
        for (unsigned i = 0; i < 17 && name[i]; ++i)
            key = (key ^ static_cast<unsigned char>(name[i])) * 16777619u;
    }
    return key;
}

constexpr std::uint32_t NewCoach(std::uint32_t id, const char* name) {
    const auto key = Seed(id, name);
    const int runPass = 50 + static_cast<int>(Mix(key ^ 0xa6c13ec1u) % 14)
                           - static_cast<int>(Mix(key ^ 0x74d29b8fu) % 14);
    const int pressure = 50 + static_cast<int>(Mix(key ^ 0x8f53be21u) % 11)
                            - static_cast<int>(Mix(key ^ 0x29c6f047u) % 11);
    return static_cast<std::uint32_t>(runPass << 8 | pressure);
}
}
