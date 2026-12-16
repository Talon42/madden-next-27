# Madden 05 controller artwork

[Final Xbox artwork](Xbox/README.md) separates the authored glyph art from stock game pixels, debug captures, and playable installs. See the separate Controller Config package for input mapping.

## Play Call: suppress the gray button circle, not the shared sprite

Madden draws button backgrounds and green formation markers with the same texture. The recognized 64×64 drawable has BGRA FNV-1a identity 44fc6ce217d89f05. Blanking the entire texture hid the backgrounds behind player numbers too. The observed fixed-function Direct3D 9 draws are four-vertex, stride-32 triangle strips: button rim FFFFFFFF, gray fill FF757575, green markers FF009600. Shadow and other tints were also seen and should remain unchanged. The final preview substitutes transparent texels just for the recognized uniformly gray or white button draws under the observed alpha-blend state and restores the original bound texture immediately. No screen-coordinate overlay is used.

Jacob verified in Patch 6 Practice Play Call that the new black badges displayed, gray stock rims were gone, green player circles stayed visible, and the select prompt was A. That verification covers the test build, not a fresh installer run. The developer preview uses Ctrl+F10 to compare. The standalone build should not enable capture, emit diagnostic texture dumps, or require the developer marker files.

## Dead ends and boundaries

Practice Play Call is scene 11/11 in data0/UIS_GRP_ALL.dat. The targeted scene edit that cleared the gray/white vertex alpha values crashed entering Practice before toggling the preview. Repacking with stock tables, unchanged size and unchanged offsets still crashed. Restoring only the stock scene, without changing the enlarged font or preview DLL, stopped the crash. Do not bundle either scene patch. Keep shared formation sprites, text, digits, keyboard prompts and nonmatching draw calls untouched. On-field receiver icons are a separate resource in data1/STADATA.dat (PASSICON); do not infer receiver input mappings from this menu atlas.

## Coin Toss

The kickoff Coin Toss reuses the black A cell from the final Xbox Play Call sheet. The player gets the badge on their turn; the stock gray marker is hidden on player and CPU turns. See [controller packaging](../../../Controller%20Config/Artwork%20Packaging.md) for the font and renderer changes.
