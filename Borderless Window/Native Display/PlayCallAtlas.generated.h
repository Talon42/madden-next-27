#pragma once
namespace TextureLabAtlas {
constexpr UINT AtlasSize=128, X=32, Y=81, W=12, H=12;
struct Cell {UINT x,y;};
constexpr Cell Cells[]={{32,81},{44,81},{56,81},{68,81},{80,82},{92,83},{104,83},{116,83},{32,93},{44,93}};
constexpr unsigned long long Fingerprint=0xe8e495dc9c3592b4ULL;
}
