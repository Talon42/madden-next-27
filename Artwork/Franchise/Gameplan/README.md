# Gameplan and Team Information tablet

Replaces the old PDA bezel with a thin graphite tablet frame and four
minimal ranking icons. The live screen content, native controls, text and
layout are unchanged. The same frame is shared by Team Information.

Original contains native reference images, Replacements contains the eight
accepted 2x HD PNGs, and TextureIndex.json registers exact archive members.
PDA art is in UIS_LIB_PDAIMAGES.dat: bottom (0) 512x128; left (1) and
right (2) 32x512; top (3) 512x64. Ranking icons are FRONT_END members
146-149, each 64x64. They share one native archive owner with header icons.
Original scene group16 members25/26 uses normalized UVs; the right rail
ends at243/256, retaining existing crop. The center is native content.

Example: edit Replacements/PDA-00.png at 512x128 without moving its inner
edge. Run Artwork/Stage Installer.cmd and confirm the one changed member.
All other committed artwork is preserved. Restore a prior generation to
undo. Source stock and compiled deltas are local Build Data; no new
installed file is required.

Final two archive pins are documented in Artwork/UI/README.md. The previous
1x generated artwork and HD test previews are historical references only;
they are not read by the standard artwork stage.
