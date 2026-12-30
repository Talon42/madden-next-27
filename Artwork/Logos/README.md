Current club and conference logos
==================

The 32 opening teams use four separate native art variants: standard
512 x 512, large 1024 x 1024, shadow 512 x 512 and banner sliver 256 x 128.
The original game chooses and sizes these resources using its existing
selectors and scene geometry. Helmet skins and other historical imagery are
not replaced. Historical archive copies and exact SBHY era remaps preserve
the supported historical Super Bowl marks.

TextureIndex.json maps 139 editable physical members: 128 current-club variants
and 11 AFC/NFC variants, including exact duplicate native slots. Replacements is the local incoming folder; named PNGs must maintain
the indexed dimensions. Conference filenames specify the variant and native member
number. The existing Super Bowl artwork pack owns the
shared TEAM_LOGOS bank and sliver bank, avoiding conflicting archive writers.
Use Artwork/Stage Installer.cmd to commit only the registered replacements.
Removing an incoming PNG does not undo committed art. Export Originals or
export-committed recovers the verified native reference or current pixels.

Follow the [native archive compression standard](../README.md#native-archive-compression): preserve each original logo member's lossless storage codec and exact decoded MMAP bytes. Lower encoded archive size may help native loading, but does not by itself reduce the decoded texture footprint. Full 4x lossless compression with the verified end marker and Adler-32 footer launches and opens National News in the 2040 test save. This does not guarantee unlimited long-session headroom. The shared archive writer preserves codec 5, reconstructs only explicitly changed members, and checks exact sibling payloads and decoded pixels before commitment.

Logo Sampling Fingerprints.json is the compact, non-image fingerprint source
for the logo-only filtering code in Source. Build-Test invokes
Artwork/_Tools/generate_runtime_art.py to regenerate the exact approved
runtime table without accessing the live game. If logo pixels change, their
filter fingerprints and exact archive/runtime compatibility must be reverified.
The approved reference paths from the Super Bowl TextureIndex are required
local staging inputs; do not delete them as obsolete artwork.

NFL marks and downloaded source imagery remain local; no public
redistribution permission is asserted.
