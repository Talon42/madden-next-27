Super Bowl and historical team artwork
======================================

Real history includes Super Bowls I through LX. XXXIX already exists in
the stock archive and is preserved; generic future art at raw member 40 is
also unchanged. Authentic event logos XL-LX occupy raw members 41-61.
Seven historical variants occupy team raw members 368-374; eight further
era-specific copies at 375-382 preserve old branding after current club art
changes. The new template has exact historical SBHY TLGL remaps in both
mirrors. Existing saves are not rewritten.

TextureIndex.json maps 28 editable historical 128 x 128 RGBA PNGs.
Artwork/Logos/TextureIndex.json maps 128 current-club variants under the
same archive owner. Current club images are received in Artwork/Logos/
Replacements; historical images in this folder's Replacements. Edit a
registered filename with the indexed dimensions, then run Artwork/Stage
Installer.cmd. Omitted images retain their committed art.

The pack writes one verified delta each for UIS_LIB_SUPERBOWL_LOGOS.dat,
UIS_LIB_TEAM_LOGOS.dat and UIS_LIB_LOGO_SLIVERS.dat. Historical logo copies
not exposed in the index are protected. The shared runtime selects Real
versus Franchise art and binds exact compatible archives and database.
Any later change requires verified compatibility before release. Use the
normal stage workflow; Test Import does not deploy these paired archives.

Keep the exact reference/stock inputs and approval evidence pinned by the
index. NFL artwork remains local; public redistribution rights are not
asserted.

Local test compatibility update (not staged): all 60 historical event marks
remain 512 x 512, and 29 historical team-era marks use 256 x 256. The latter
are still twice native resolution and use the original per-member storage
codec. Modern 4x team and conference graphics are unchanged. The full 512
historical team bank caused repeatable native fresh-franchise save failures;
the reduced historical-only bank with the same modern marks and 512 event
marks passed fresh save, overwrite and annual rollover with the paired runtime.
The exact installed test candidate is retained with its source receipts and
Native Scene Regression validation. Update the artwork index/reference and
verify installation profiles together before staging these historical assets;
the editable index above still describes the existing approved staged base.

2026-12-29 local test update: all 60 event marks now use 256 x 256 (2x native); historical team marks remain 2x, modern club and conference marks remain 4x. All 512 masters and the prior event archive are preserved. Native per-member codecs, physical IDs, and raw slots 0/40 remain unchanged. Offline decoded reduction: 11.25 MiB across the entire event bank, not guaranteed frontend memory headroom because the bank is selectively loaded. The paired runtime checks the new exact archive hash; 256-square event marks do not enter the existing 4x logo filter. See Build Output/Authentic HD History/Event 2x Candidate/Receipt.json and Test Install Receipt.json. Native visual and memory validation pending; installer staging unchanged.
