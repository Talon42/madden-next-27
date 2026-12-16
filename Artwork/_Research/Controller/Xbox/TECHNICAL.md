# Xbox controller artwork

- Replacements/PlayCall-Badges.png is the 512Ã—512 artwork-only release sheet. It contains the ten approved black Play Call badges at their exact enlarged atlas coordinates, with transparent pixels everywhere else. The runtime keeps the original game texture outside the authored cells.
- [The authored glyph source](../Development/Glyphs/) retains the original Xbox-style SVG art and its generated color/mask exports. Use it as the source, not as a direct replacement for a Madden archive.
- [Controller Config](../../../../Controller%20Config/README.md) holds the manifest, binding data, runtime headers, and historical previews.
- Local/ is ignored. The mixed PlayCall-Atlas-HD.png is the exact verified developer preview; it contains stock glyph pixels. The supplied original glyph kit is also archived here. Never add that mixed atlas or any original game files to Git.

The 12Ã—12 native cells (48Ã—48 on the sheet) are A (32,81), B (44,81), X (56,81), Y (68,81), LB (80,82), RB (92,83), View (104,83), Menu (116,83), LS (32,93), RS (44,93). Coordinates are on the original 128Ã—128 atlas before 4Ã— scaling. The new native glyph slot is about 9% larger than the prior 11Ã—11 slot. Keep transparent corners and leave the sprite selector separate from the artwork asset.
