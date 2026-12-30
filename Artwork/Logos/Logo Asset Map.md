# UI logo asset map

## Findings (installed Madden NEXT 27 test build, 2026-12-27)

A club does not have one universal image file, but screens share logo resource selectors extensively. Each of the 32 club identities has multiple independent native images; the UI can scale, tint, and composite one image in different widgets without requiring an independently painted background.

### Ravens screenshot: why the two logos differ

In the exact installed `data0/UIS_GRP_ALL.dat`, group 16 / member 19 is Select Drill/Player. Scene SHA-256: `4007970a62212ab50df0d9e76b1fc84eab89cb894c54ce13a35ff7b1594eefa6`.

| Widget | Zero-based scene object | Quad record byte offset | XY (local) | X/Y scale |
|---|---:|---:|---|---|
| Small logo beside ratings | 973 | 584436 | 306,112 | 0.45 |
| Player Feelings watermark | 983 | 587524 | 79,28 | 0.85 |

Both 76-byte records are **byte-identical**, including type 7, resource library 2, dynamic member placeholder 0, full 0–256 UV rectangle, 2048×2048 native local quad coordinates, and white vertex color. The record SHA-256 is `7500c32d5ace45a89cab396d42b657591d3593bb85eed119bcbeb37b02c650c1`. The displayed logo's large/small scale ratio is about 1.89. The screenshot's larger instance is translucent; that presentation is not painted into a unique Ravens Player Feelings texture. Its separate widget/grid rendering accounts for scale/translucency. The scene provides strong evidence these are shared logo references; exact live texture member selection and opacity source have not been traced while the running game is open. Leave the game untouched.

Ravens current logical TEAM.TLGL=24, TEAM.TLGS=24. The clean standard image (member 25) and larger clean image (member 314) both reproduce the screenshot silhouette. They are separate archive members of 128×128 and 256×256 respectively, not a single texture resampled on disk; both carry nearly identical normalized alpha bounding boxes. Standard 25: [1,34,127,94] of 128×128. Large 314: [3,69,253,187] of 256×256. The third full-logo member 249 is the 128×128 shadowed logo; a separate 64×32 logo sliver sits at raw member 25 in the sliver bank. Neither of these is the Player Feelings background graphic.

### Archive banks

All paths below are under installed `data0/`. Member IDs are physical zero-based archive indices, not database values.

| Archive | Native assets | Current club raw member |
|---|---|---|
| UIS_LIB_TEAM_LOGOS.dat | 375 entries: 1 dummy, 292 indexed 128×128, 74 indexed 256×256, 8 empty. Standard clean club set 1–32; shadowed full set 225–256; large clean set 290–321. Other indices include historical logos, custom imagery, alphabet marks and league marks. Seven appended historical-era images occupy 368–374. | standard=TLGL+1, large=TLGL+290, shadow see table |
| UIS_LIB_LOGO_SLIVERS.dat | 290 entries (1 dummy and 289 ×64×32). Cropped partial logo for narrow banners, separately stored. | TLGL+1 for current clubs |
| UIS_TMHL.dat | 80 ×512×256 helmet skin atlases. 32 opening teams plus historical/alternate and generic helmet designs. Helmet appearance includes logos but is not the team logo image. | TLGS for current clubs |
| UIS_LIB_BACKGROUNDIMAGE.dat | 32 native 256×128 monochrome stadium pictures (members 2–33), plus 512×256 generic backdrop and 32×32 tile; **not** a logo bank. | separate |
| UIS_LIB_SUPERBOWL_LOGOS.dat | 62 entries: dummy 0 and 61 ×128×128 event logos. Existing project owns this pack. | separate event selector |
| UIS_LIB_COMMON.dat / UIS_LIB_FRONT_END.dat / UIS_LIB_IN_GAME.dat | Fixed branding and marks, not per-club IDs. E.g. COMMON raw11 NFL shield, 20/22/70 EA round marks, 28 NFL Equipment; FRONT_END 5/169 Madden 2005 wordmarks, 47/65 EA round, 66/68 EA flat, 157 NFL shield; IN_GAME 5/9/47/48 EA marks. | separate fixed artwork |
| UIS_LIB_NEWSPAPERIMAGES.dat | Newspaper photos/banners plus separate embedded EA/NFL/game branding. Members 18–26 contain assorted league/EA/Madden marks/promotions. | separate fixed artwork |

The installed main logo and shadow/sliver/helmet assets remain stock 2004-era art for several clubs (e.g. Commanders still has the former Redskins image). Updating only a clean logo will not modernize a helmet, sliver, shadowed copy, or historical-era variant.

### Scene coverage

Static scan of 26 nested groups of UIS_GRP_ALL found 367 type-7 library-2 rectangular logo primitives and 423 type-2 library-2 rectangular primitives with bounded UV and geometry. Count is a lower bound on the archive routes, not 790 unique images; dynamic runtime selection, script-generated widgets, nonrectangular models and other archives are not counted. Sample native screens:

| Screen | Group/member | library-2 type-7 / type-2 counts |
|---|---|---:|
| Team Select | 2/0 and 2/1; Franchise 16/4 | 4 / 0 each |
| Franchise setup team grid | 16/1 and duplicate 3/37 | 0 / 48 each |
| Franchise home/hub | 16/3 and duplicate 3/34 | 14 / 48 each |
| Team Management | 7/14 and 16/7 | 2 / 0 each |
| Weekly Gameplan | 16/26 | 2 / 0 |
| Team Information | 16/25 | 3 / 0 |
| Select Drill/Player (screenshot) | 16/19 | 2 / 0 |
| Team Matchup | 3/27 | 2 / 0 |
| Box Scores | 16/24 | 0 / 2 |
| Coin Toss | 11/3 | 2 / 0 |
| Owner Mode screens | 22/4–8, 11–19, etc. | various |

Main Menu group 0/member 0 has fixed FRONT_END (library 11), member 169 Madden 2005 wordmark. It does not expose a club-logo rectangular primitive in the scanned scene. Stadium pictures, helmet atlases, fixed logos and any logos baked into movies or other assets are independent. The 128/256/shadow/sliver exact runtime choice for each individual screen is still to be verified in a manual native test; the archive inventory and scene routing above are static evidence.

### Active-team map

| Club | TGID | TLGL/TLGS | Clean 128² | Clean 256² | Shadow 128² | Sliver 64×32 | Helmet atlas |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bears | 1 | 0 | 1 | 290 | 226 | 1 | 0 |
| Bengals | 2 | 1 | 2 | 291 | 227 | 2 | 1 |
| Bills | 3 | 2 | 3 | 292 | 228 | 3 | 2 |
| Broncos | 4 | 3 | 4 | 293 | 229 | 4 | 3 |
| Browns | 5 | 4 | 5 | 294 | 230 | 5 | 4 |
| Buccaneers | 6 | 5 | 6 | 295 | 231 | 6 | 5 |
| Cardinals | 7 | 6 | 7 | 296 | 232 | 7 | 6 |
| Chargers | 8 | 7 | 8 | 297 | 233 | 8 | 7 |
| Chiefs | 9 | 8 | 9 | 298 | 234 | 9 | 8 |
| Colts | 10 | 9 | 10 | 299 | 235 | 10 | 9 |
| Cowboys | 11 | 10 | 11 | 300 | 236 | 11 | 10 |
| Dolphins | 12 | 11 | 12 | 301 | 237 | 12 | 11 |
| Eagles | 13 | 12 | 13 | 302 | 238 | 13 | 12 |
| Falcons | 14 | 13 | 14 | 303 | 239 | 14 | 13 |
| 49ers | 15 | 14 | 15 | 304 | 225 | 15 | 14 |
| Giants | 16 | 15 | 16 | 305 | 240 | 16 | 15 |
| Jaguars | 17 | 16 | 17 | 306 | 241 | 17 | 16 |
| Jets | 18 | 17 | 18 | 307 | 242 | 18 | 17 |
| Lions | 19 | 18 | 19 | 308 | 243 | 19 | 18 |
| Packers | 20 | 19 | 20 | 309 | 244 | 20 | 19 |
| Panthers | 21 | 20 | 21 | 310 | 245 | 21 | 20 |
| Patriots | 22 | 21 | 22 | 311 | 246 | 22 | 21 |
| Raiders | 23 | 22 | 23 | 312 | 247 | 23 | 22 |
| Rams | 24 | 23 | 24 | 313 | 248 | 24 | 23 |
| Ravens | 25 | 24 | 25 | 314 | 249 | 25 | 24 |
| Commanders | 26 | 25 | 26 | 315 | 250 | 26 | 25 |
| Saints | 27 | 26 | 27 | 316 | 251 | 27 | 26 |
| Seahawks | 28 | 27 | 28 | 317 | 252 | 28 | 27 |
| Steelers | 29 | 28 | 29 | 318 | 253 | 29 | 28 |
| Titans | 30 | 29 | 30 | 319 | 255 | 30 | 29 |
| Vikings | 31 | 30 | 31 | 320 | 256 | 31 | 30 |
| Texans | 32 | 31 | 32 | 321 | 254 | 32 | 31 |

### Proposed editing workflow (not implemented)

1. Maintain one transparent high-resolution editable master per team, exporting clean small, clean large, shadowed and cropped variants independently to the exact native layout. Suggested first proof: Bears or Ravens, where the current logo design is not dramatically changed. For an HD trial, test 2× size at each slot (256², 512², 256², 128×64 respectively); dimensions must be validated in native UI first, not assumed from prior raw archive upgrades. Preserve original alpha silhouette, alignment and crop; shadow must remain a separate rendition. Helmet skins should be treated separately and not changed accidentally.
2. Single archive owner: `Artwork/Franchise/Super Bowl History/TextureIndex.json` already owns TEAM_LOGOS. Installed TEAM_LOGOS has seven historical appends, and current `native_appended_art.py` accepts only the appended raw members (368–374, no edits to original compressed slots). All current standard/shadow/large member sets use codec 5. Integrate logo source indexes in Logos into the **same** composed archive writer, extending the adapter to decode and safely rebuild indexed legacy compressed members while preserving unrelated payloads, IDs, holes, and existing appends. The separate sliver/helmet archives also use codec 5 and need their own verified path. Do not register duplicate writers or overwrite existing historical artwork.
3. Historical compatibility matters: 74 of 120 SBHY rows in each verified template copy use current-low TLGL 0–31, 23 distinct IDs. Both Ravens Super Bowls (00 and 12) use TLGL 24. If a club's mark changed during the recorded eras, replacing shared current slots blindly would change older historical displays; preserve/reassign era-specific references if necessary. Classic/all-time roster entries also share some current IDs. Do not overwrite historical, expansion/custom or generic indices based solely on similarity.
4. Re-pin the exact runtime/archive/DB release dependency. SuperBowlHistoryGuard explicitly checks the entire TEAM_LOGOS archive SHA-256; replacing the archive without updating the compatible runtime would disable the native history patch. Keep archive count and slot identity unchanged unless a deliberately reviewed era-specific migration needs appends. Offline byte-preservation/palette/round-trip tests followed by manual native test of team select, franchise, player feelings, historical Super Bowl and any narrow banner; no install or stage until approved.

### Evidence/reproduction

Installed archive SHA-256 (Dec 27 snapshot):

- UIS_GRP_ALL.dat: e78bb7342b5594c48004d7b2717dc846ffb9aa845bf224843959c138c9a5d69f
- UIS_LIB_TEAM_LOGOS.dat: 34706f1fc048b7d98808702a74c69294f32f49c8dcdb4df4b245f8487ca8c86a
- UIS_LIB_LOGO_SLIVERS.dat: 23cd3601be5b398673fa1ca4f6f27fdf667da7ae32f9ecaa5f7be584669fb178
- UIS_TMHL.dat: 05f43a3823d00766b9b6f73532f272e9094d0a9bb123bbfc78a67d1eed63c627
- UIS_LIB_BACKGROUNDIMAGE.dat: 2680e3e693547cb76a0cde57fd75ecb4944f9ee35d0a43f15322bfc9726df0d9
- UIS_LIB_SUPERBOWL_LOGOS.dat: 72add894645ffabff58e51cd23b613d8c3da561d7a6c3d7c49d4432742c18232

Use the established read-only `Franchise/Edit Player/Tools/verify-menu-routes.py` member() with runpy (TERF DIR1/DATA/COMP codec 0/5), then `Artwork/_Tools/artwork_pipeline.py` native_pixels() for indexed MMAP. The scene object's first table is 20-byte records at offset 48; object record payload points to transform and primitive arrays. In the pinned scene 16/19 compare the byte slices [584436:584512] and [587524:587600]; they must be equal. Scene object 973 starts at 348564, object 983 at 350644; the X/Y scale floats are at +44,+48. For general scan, search 76-byte rectangular primitive records with type 1–12, library/member pair, full/cropped UVs and nonzero planar xyz bounds; classify library 2 selector types 2 and 7, without claiming exact live ID. Source IDs are in Database/STREAM.TEAM.csv; history overlap from Database/TEMPLATES.SBHY.3.csv and .9.csv. Local stock contact sheets making the four sets visually identifiable are in ignored Artwork/_BuildData/Logo Research; not installer inputs or distributable assets.

Research only. No installed files, database, runtime, source code, texture registry or staged artwork changed. Madden was not launched, controlled or closed.
