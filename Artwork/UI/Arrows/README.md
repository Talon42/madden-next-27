# HD navigation arrows

The shared menu arrow family uses crisp angular chevrons. Normal red arrows
have a bright outline; highlighted arrows are solid red; disabled arrows
remain gray. White down arrows retain white. Native direction and state
selection, clickable bounds, UVs and all scene data are unchanged.

Original contains exact extracted reference textures. Replacements contains
the final 4x transparent PNGs, and Vector Sources contains the authored SVGs.
TextureIndex.json is consumed by the shared UI archive owner. Native targets
in data0/UIS_LIB_COMMON.dat are 24, 40, 41, 42, 43, 62, 63, 64.
The Training Camp scene 16/19 uses 40 (hover), 41 (normal), 62 (disabled);
stock rotated quads also supply the opposite direction. Native 24 is a small
outline, 64 a white down arrow. Controller and gameplay arrows are preserved.

Edit the PNG at the indexed replacement dimensions, then run
Artwork/Stage Installer.cmd. Example: 040-Left Hover.png is 128x128 RGBA.
Keep the native off-center alpha footprint; changing the canvas position
would shift the in-game arrow. The ordinary incremental stage preserves all
other committed textures; restore a prior generation to undo.

The angular refinement uses true miter joints and flat diagonal caps rather
than rounded strokes. All eight alpha bounding boxes exactly match the
tested round-chevrons version; original 16/32px artwork expanded to 64/128px.
The candidate COMMON archive b19bfb494be7f399894d5c82c720b46deeae6ffba5fc8dda403091c4312c5799
also retains the final three panel borders. 85/93 non-arrow members are
unchanged from the prior rounded-arrow archive.

Research: audit_navigation_routes.py identifies exact native scene references
in local Build Output; original trial builders were used to generate the
artwork, not for the supported installer stage. The PNGs are the stage inputs.
