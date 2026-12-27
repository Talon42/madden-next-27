# Position appearance generation - data-only candidate

This is cosmetic game-code calibration, not real-world race/ethnicity inference. No headshots, imagery or third-party facial classifiers were used. Native names stay independent of appearance; the verified expanded name pool remains unchanged. Fictional-family profile research was held: very weak modeled joint effect, and complexion-conditioning of fictional stock names performed worse in all 12 paired holdouts. No runtime complexity warranted.

## Native mapping and sample

FCSK has 435 unique PFEx IDs, 111 LIMD0 (Light), 49 LIMD1 (Medium), 275 LIMD2 (Dark), matching the previously observed Create-a-Player menu category counts. Every FCSK tone code maps consistently:

- Light: PSKI 0,1,2
- Medium: PSKI 3,7 (7 is not Dark)
- Dark: PSKI 4,5,6

All 2,381 current default club+FA game records and 6,425 prospects in 25 deduplicated native draft banks have a PFEx/PSKI combination matching FCSK. Historical draft appearance is already position-dependent but rates differ from the modern game-coded roster.

| Group | Base n | Base L/M/D % | Native drafts L/M/D % | Candidate L/M/D % |
|---|---:|---:|---:|---:|
| QB |108|72.2/9.3/18.5|81.4/2.7/16.0|71.2/9.9/18.9|
| HB |160|16.2/11.9/71.9|1.3/7.5/91.2|16.6/12.3/71.2|
| WR |283|20.8/10.2/68.9|10.1/10.8/79.1|21.0/10.5/68.5|
| TE |173|71.7/9.2/19.1|49.3/8.0/42.7|71.0/9.7/19.3|
| OT |166|36.1/12.7/51.2|40.4/7.3/52.3|36.1/13.0/50.9|
| OG |163|57.1/13.5/29.4|54.2/8.3/37.5|56.6/13.9/29.5|
| C |83|81.9/3.6/14.5|73.6/13.4/13.0|80.2/4.7/15.1|
| DE |217|22.1/12.9/65.0|17.3/7.9/74.8|22.3/13.2/64.5|
| DT |243|18.9/9.9/71.2|20.0/4.1/75.8|19.1/10.2/70.7|
| OLB |162|31.5/13.0/55.6|14.5/6.9/78.6|31.5/13.3/55.1|
| MLB |91|45.1/5.5/49.5|23.7/7.7/68.6|44.7/6.4/48.9|
| CB |243|13.2/7.4/79.4|0.0/5.0/95.0|13.4/7.7/78.9|
| FS |100|13.0/12.0/75.0|17.4/9.6/73.0|13.6/12.6/73.8|
| SS |95|17.9/12.6/69.5|13.0/8.8/78.2|18.4/13.3/68.4|
| K |52|94.2/5.8/0.0|94.4/5.6/0.0|90.9/7.3/1.8|
| P |42|95.2/2.4/2.4|99.1/0.0/0.9|91.1/4.4/4.5|

All 17 natural PDRP groups respected (FB inactive and untouched). Paired LT/RT, LG/RG, LE/RE, LOLB/ROLB use identical native group recipes. Full default all positions L35.5/M10.2/D54.3; projected draft class L38.3/M10.6/D51.1 differs because draft position composition is different. The historical aggregate L31.8/M7.2/D60.9 had real position mismatches. Active club versus FA, young <=25 and whole roster results are preserved in the receipt. Younger groups sometimes differ materially (DE n95, MLB n37), but they are smaller cohorts in one base roster; whole roster matches the stated goal without overfitting one age cohort.

## Exact mechanism and candidate

Corrected earlier address interpretation: 0x760BAC generates PPOS (struct +0x14), not skin. Names are chosen first; PSKI (struct +0x44) is generated at 0x760E5C-0x760E7B using position group through 0x75FEF0, which calls 0x75FE70 for native weight roll 1..10000. SPAI=2 is skin, SPAI metadata SPAG=15 (signed -1, independent), SPAY=0 (position-driven). SPAD PDRP maps named groups above. Row SPAA/SPAM singleton tone code, SPAP weight, order SAOR=724*PDRP+5+tone. Native SPAD count/recipe buffer is dynamically queried/allocated at 0x760132-0x760256, native SQL sorts by SAOR. This permits reserved gap rows rather than an executable patch.

Five SPAS skin-specific recipe slots are only cosmetic: SPAI26 PHED, 27 PHCL, 73 PFEx, 77 PTAL, 78 PTAR. All eight skin codes have each dependent recipe, and all 428 face rows select valid corresponding FCSK skin IDs. Preserve them byte-exact. The existing native selector continues to choose coherent face and hair/tattoo values. The PSKI/appearance fields do not feed the approved overall formula or rating/position generation. The singleton skin weight path keeps native RNG calls; no new calls or runtime hooks introduced. Exact live progression parity remains untested because no launch was authorized for this iteration.

Target category probabilities (count+1)/(N+3); within each category, distribute among native tone codes using (tone count+0.5)/(category count+0.5*category tone count). Hamilton weights exactly total 10,000 for every active group, including nonzero rare K/P/CB categories. That is conservative smoothing, not exact per-class quotas or a real-world population estimate. 111 existing SPAD SPAP weights updated, 17 new singleton skin rows at existing unused SAOR indices (6067->6084). Explicitly preserve every non-SPAI2 row, FB group, all other SPAD fields, and all unrelated 115 native tables, including the full expanded names.

Exact isolated candidate:
Build Output/Position Appearance Research/StreamedData.db
SHA256 a16fde43aab0d6edb211d310e53821a955e34e6068b32df2bfc02bea868c7445
3,762,332 bytes (136-byte growth for 17 rows).
Parent name DB SHA256 930bf3a18608403e62a5d208b9d067da54a1440d961efe5c167b0ace4361f08f.
Default roster DB_TEMPLATES.dat SHA256 9d0835c2b645f4d206ec7a2867915429e9093f7172b908afd2cc9491f07ba5be.
Candidate Receipt SHA256 097d65d0b4bdbeBD2d915f6e1e47ac5f641efa0b79dfb588d69781a112457b83.
Static Distribution Verification SHA256 9b342fd897d0cbf050e73bf44ebd990e483e1cf5efa5facff3d63ae88f4fdc71.

## Tests and user-facing expectations

Offline verification exhaustively evaluated all 160,000 native thresholds (16x10000), exact weights per active group, all 8 tone codes reachable, names unchanged. 10,000 independent simulated classes with latest native 257-prospect quota give mean 97.8 Light, 27.3 Medium, 131.9 Dark; central 95% counts 85-111/18-37/118-146. For 26 CBs, central90 counts L1-6/M0-4/D17-24; for 13 QBs L7-12/M0-3/D0-5. This is the expected natural random variance; no enforced quotas in any class.

Run from this folder:
python -B build_position_appearance_candidate.py
python -B verify_position_appearance_candidate.py

Static GO only. Source/test DB not changed, no game launch, no native acceptance yet. User specifically requires explicit "launch the game and test" for any in-game testing. Candidate may be separately installed into the existing test component after approval and closed-game verification; no release installer promotion.

## Test-build installation (no native test)

Static candidate approved and installed in the closed test game. Exact pre/post inventory of 1,194 installed files found only data0/StreamedData.db changed; all 1,193 unrelated files (including runtime, receipts and 14 Saves files) were byte-identical. The game remained closed, and no official stage or installer was changed.

Rollback: Build Output/Position Appearance Install/Parent StreamedData.db (exact prior expanded-name DB).
Install Receipt.json SHA256 77f93562e611f818db1dd298752be4edf103799e035ebe42541a03cfdeaf9850.
Native validation of the cosmetic recipe remains pending a separately explicit user request to "launch the game and test".
