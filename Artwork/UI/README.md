# HD interface artwork

The standard Artwork/Stage Installer.cmd compiles these replacements into the
existing game archives. No new installed loose files. The current registered
pack ui-artwork has one owner for each three affected archives, and its
TextureIndex.json resolves the component indexes beside their artwork:

UI/Arrows: 8 angular chevrons, 4x original resolution.
UI/Borders: 3 smooth AA panel corners, 8x/4x original resolution.
UI/Header Icons: 5 modern toolbar icons, 4x original resolution.
Franchise/Gameplan: 4 tablet frame pieces and 4 ranking icons, 2x resolution.
Franchise/Newspaper/Front End TextureIndex.json: 6 optional untouched
newspaper screen parts, sharing the FRONT_END archive. No duplicate writer.

All 24 current authored replacements reproduce the exact approved in-game
archives. UI/Buttons, Font, runtime-scoped toolbar circles and portrait UV
centering are runtime changes, not extra native artwork files.

Edit the named PNG at its exact replacement dimensions; then Stage Installer.
For example, UI/Arrows/Replacements/040-Left Hover.png is 128x128 RGBA.
Change only its graphic, preserving the transparent padding and geometry.
Confirm the stage reports one overwritten edit. The other archive members
remain byte-identical. Omitted files keep the last committed textures, and
the usual committed generation rollback restores the prior artwork.
Keep the durable stock, committed deltas and pointer; they are local inputs.

The shared archive owner requires the exact reviewed runtime and FRONT_END
for release, because the scoped toolbar rendering guard matches that file.
Re-review/rebind compatibility before building a different FRONT_END.
COMMON and PDA texture edits use the same size and stock-member guards.

Stock and current archive SHA-256:
COMMON f123c0ab8a2f0c4f8143689a371046c06ebde91481732931b7bfbc9b1f12dc2e
       b19bfb494be7f399894d5c82c720b46deeae6ffba5fc8dda403091c4312c5799
FRONT  63dcdcd20b20c8380c7862c8342eb8d86800c9b495b0493aae4f4808d9e12d9a
       e170294e2afbcd385fff7e513e247c664dda4a70286c9613cdede4672db507c5
PDA    089a787d23c21ac31133a1ce11a12e61e1d712c45fc27e95573ef375af31d76b
       c6d05dd5d61f4adc44ab78785de5cbfa3586754c436bae3826fe8974c4624219

The resize-safe adapter verifies original and replacement dimensions, palette
readback, alignment, immutable header fields, and every unrelated member.
Run python -B -m unittest discover -s Artwork/_Tools -p test_hd_mmap_art.py
from the repository root for the isolated shared-archive regression.
