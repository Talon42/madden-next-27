Native scrollbars
=================

The game uses the same native track/thumb geometry and orientation on all UI
screens. Only two masks in data0/UIS_LIB_COMMON.dat are altered:

- Member 80: 64 x 64 white horizontal thumb cap (stock 16 x 16).
- Member 82: 128 x 64 shared track crown (stock 16 x 8). A symmetric
  measured mask aligns both orientations without any draw-time replacement.

The original widget, texture coordinates, click/drag behavior, arrows and
normal/hover/disabled tints remain unchanged. The old per-frame scrollbar
renderer and temporary capture diagnostics have been removed.

Edit the registered PNG in Replacements, then run Artwork/Stage Installer.cmd.
Omitted PNGs retain their committed pixels. TextureIndex.json identifies the
exact stock archive, members and required HD sizes. Replacements includes the
actual current artwork, not the superseded vector trial.

Verified in Training Camp, Team Management, Player Progression and Depth
Chart, including horizontal/vertical scrolling and return transitions. A
minor single-pixel horizontal join variation remains visible in magnified
crops; the normal-size native bar is continuous. All 91 unrelated stock
members are unchanged. No scene or save modification.
