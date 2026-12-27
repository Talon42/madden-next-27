# HD panel borders

Smooth rounded popup and table borders use high-resolution vector-like
corner sprites, maintaining the original straight native one-pixel bars,
stroke colors, panel size, fill and geometry. The actual scene quads use
normalized UV coordinates, so no scene/clickable geometry changes are made.

Original contains exact native reference PNGs. Replacements contains the
final three authored PNGs, and TextureIndex.json registers their exact IDs:
83 Gray Panel Corner.png 128x128 (stock 16x16)
84 Red Popup Corner.png 128x128 (stock 16x16)
90 Outline Corner.png 128x128 (stock 32x32)

Edit a PNG at that replacement size, preserving its transparent padding and
the exact edge colors at the joins; run Artwork/Stage Installer.cmd. The
shared UI archive owner includes the angular arrows and keeps unrelated
members byte-identical. Undo by restoring the prior committed generation.

Technical: Native Common83/84 have 1200 gray / 712 red normalized sprite
draws, including 244 alternate full-UV red uses. Common90 is tintable outline
art (46 corner /51 strip draws). Exact 10x10 crop with radius10 and 1px
stroke aligns the textured corner with native procedural bars (RGB130 vs
body RGB70 gray or RGB50,1,1 red); AA seam checks verify opaque color
plateaus. The 4x experiment did not solve irregular joins; final 83/84 are
8x geometry-matched with exact palette, 90 retains 4x seam-preserving palette.

Local Build Output/Geometry Matched Final Candidate preserves candidate and
seam evidence; prior research scripts are not the production build workflow.
The accepted final geometry archive was 1f7dd77ac7c390687f21a26daa524ec05c9c5f5d43094596180d3c41b56b5ab7;
the current combined COMMON also includes eight independently verified HD
arrows (see Artwork/UI/README.md). No additional installed files required.
