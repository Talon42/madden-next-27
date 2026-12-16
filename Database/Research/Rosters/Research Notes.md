# Rosters

## Opening payroll candidate

[PayrollCandidate-2026](../../../Rosters/Local/PayrollCandidate-2026) contains both staged archives, the matching roster, [32 team totals](../../../Rosters/Local/PayrollCandidate-2026/payroll.csv) and a [hash receipt](../../../Rosters/Local/PayrollCandidate-2026/receipt.json). It builds on TeamRatingsCandidate-2026. Only TEAM.TMSA and its table checksums change. The cap and penalties are unchanged.

From Rosters, reproduce in a new folder with `python -B stage_payroll.py "F:/Madden 05/MaddenNext27/Saves/Saved/Salary.fra" --out Local/PayrollCandidate-Retest`. The pinned opening save supplies native PCSA charges in $10,000 units. Match clubs by abbreviation because TEN and HOU change IDs. A roster or salary change requires a new opening capture and reviewed pins.

The Salary2 release test showed that subtracting 6,005 units from Baltimore's inherited 5,565 wrapped the 19-bit field. The offline replay starts at 35,089 and ends at 29,084 with 2,900 in next year's penalties. Tennessee's CPU signing moves 21,916 to 22,223.

For runtime testing, verify both input hashes against the receipt and stage both archives together under data0 in a disposable copy. Start a new franchise, check all opening totals and repeat the release, save and reload. Existing franchises retain their own TEAM records. Discard the test copy to roll back. Keep the candidate separate from Current until verified.

[Player salary implementation plan](../Budgets/Player%20Salary%20Implementation%20Plan.md) · [Contract research](SalaryResearch.md)

See [franchise finances and contract limits](../../../Franchise/Budgets/README.md) before converting salaries to 2026 dollars.

## Current MaddenNext27 roster

The historical roster capture was [Local/Current/MaddenNext27.ros](../../../Rosters/Local/Current/MaddenNext27.ros).
It comes directly from the installed game's DB_TEMPLATES.dat member 5. The
snapshot also contains byte-for-byte copies of the two installed archives and a
hash receipt. Those archives are read-only build inputs, not separate editing
sources. Current matches all 32 clubs and 572 free agents in the installed roster
verified by Jacob to play on December 15. Roster00 in the game is a historical
reorder export, not the editing copy. A franchise save also has its own roster
and does not update when defaults change.

**One path for edits:** Open MaddenNext27.ros in your roster editor, and make
ratings edits there only. From this directory, stage both updated archives from
the same edit:

~~~powershell
python -B current_roster.py check 'F:\Madden 05\MaddenNext27'
python -B current_roster.py stage-ratings 'F:\Madden 05\MaddenNext27' --out Local/NextRatings
~~~

A check that reports pending edits is expected after editing. Staging refuses an
unexpected install baseline, changed player IDs, or non-rating changes. Use a
different unused output directory for a later draft. Stage-ratings recalculates
POVR for edited players using the position-weighted model used for the original
conversion. That model reproduces the stored overall of all 2,332 players in
the current NFL/free-agent pool; it is not a claim to emulate every native
recalculation exactly. Edit underlying ratings, not POVR. Any editor-generated
POVR is replaced, and PIMP is preserved. A derived-only edit is rejected.

The sweep reranks affected primary-position slots and checks kickoff/return
roles when their kicking/return attributes change. It preserves slot count,
cross-position backup assignments, unrelated charts, and ties in existing
order. Long-snapper and third-down-back cases are flagged for review rather than
silently guessed. The staging receipt lists overall changes and slot moves.
Franchise evidence shows later progression can change overall, but does not
establish a recalculation on initial load, so staging does not rely on one.
Staging does not change the live install. Roster moves and equipment still need
a separate reviewed migration.

After applying a verified staged update to the main test install with Madden
closed and testing a fresh franchise, move the prior Current into Local/History,
then run the following to recapture verified bytes and check the new reference.
Do the same after a verified installer update that changes the roster:

~~~powershell
python -B current_roster.py capture 'F:\Madden 05\MaddenNext27'
python -B current_roster.py check 'F:\Madden 05\MaddenNext27'
~~~

Capture never overwrites an existing Current; preserve or resolve any pending
edits first. No .ros, game archives, exports, or saves belong in Git. Local/History
holds earlier experiments and rollback receipts. Old diagnostic scripts there
may refer to their former paths. Do not use them as build inputs. The installed
roster has the full game-exported depth charts; keep the narrower fixed-slot
candidate in history for troubleshooting, not as the current roster.

## Historical research (stock and conversion)


Proposed Standard module `rosters.2026`. Read-only discovery stage like Franchise/Schedule. No installer manifest, payload or game writes yet. No installation or rollback needed. Keep licensed material, future Madden 27 inputs and exports under ignored Local/.

[Open the offline atlas](../../../Rosters/Local/Stock/Atlas.html) or [browse current NFL teams and free agents](../../../Rosters/Local/Stock/NFL.csv). Current here means the original game season. Select an NFL row to see equipment, attributes, contract and linked records. Use Fields and select All for the complete index. Raw CSV headers are case sensitive.

See the [second-pass evidence and exceptions](Audit.md) and [before/after comparisons](../../../Rosters/Local/Stock/crosscheck.csv).

## Source map

US Patch 6 PC baseline. TERF member numbers below are zero-based. Both installed template members matched the hash-pinned stock copy despite a different outer archive. The installed DB_TEAMS.dat also matched stock. No saved roster was used.

* data0/DB_TEMPLATES.dat member 5 (sixth) contains PLAY, TEAM, DCHT, INJY, COCH, CITY, CPSE, STAD and TUNI. PLAY has 11,571 unique PGID values. TGID 1 through 32 select 1,728 NFL players. 1009 adds 281 free agents. Preserve other teams and original identifiers. Join TEAM on TGID. Depth slots use TGID, PPOS and ddep. Injuries carry INJL, INIR and INJT.
* Member 9 holds career PC and season PS records. Suffixes OF, DE, KI, KP and NG cover offense, defense, kicking/punting, returns and games. Join on PGID and keep SEYR for season rows. All ten tables resolve to PLAY. Sparse records and always-zero fields do not prove zero performance. PICO also contains player names, IDs and stats. Treat it separately. FANS shares a code but fails the player join.
* data0/DB_TEAMS.dat has 232 members. Every main PLAY row has an identical decoded copy. Additional_PLAY.csv contains 452 other rows, including teams 1010 and 1011 which resolve the 94 otherwise missing depth references. See team_members.csv for the per-member comparison. Confirm which copy each mode reads with isolated canaries before writing either archive. Coordinate whole-file conflicts with Franchise/Schedule and any other templates changes.

## Evidence and limits

Local/Stock/5 and 9 contain exact member.db files and CSVs for populated tables. fields.csv includes every descriptor, even for empty tables. Bit offsets start at the low bit of each little-endian record. firstRowOffset is member-relative. Raw exports preserve numeric bit patterns, including type 4, and decode NUL-terminated text as Latin-1. Type 2 is treated as signed in readable stat exports. Estimated year is 2004 plus signed SEYR. Check PGID 678, Peyton Manning. Six passing seasons from 1998 through 2003 sum to 24,885 yards, matching PCOF.caya.

[procwin's MIT-licensed Madden 05 PS2 dictionary](https://github.com/procwin/madden-db-tools/tree/7c036cbc043627291dd61e1b3bb565b394916d32) supplies candidate labels and value guides by code, never PC offsets. Keep the upstream LICENSE with local reference data. Contract dollars assume 10,000 per unit and pounds add 160. Check PVTS/PVSB/PVCO against PTSA/PSBO/PCON before changing them. Distinguish PSKI skin on PLAY from the PSKI table. PFEx and PSXP need PC asset validation. Grass and turf equipment have independent fields.

[FootballIdiot's older PC template work](https://www.footballidiot.com/forum/viewtopic.php?t=24444) suggested checking the sixth member. See [Audit.md](Audit.md) for revised meanings, hypotheses and disputed equipment labels. No runtime loading order, editing or gameplay tests yet.

## Rebuild from Rosters

Python 3.14 standard library and Node for the viewer logic smoke test. Supply your own stock files under ../Borderless Window/Game/data0 and installed comparison under ../../Madden NFL 2005/data0. SHA-256 pins are in extract.py. The DB reader checks directory, header and payload CRCs. Rebuilding replaces generated outputs only.

~~~powershell
git clone https://github.com/procwin/madden-db-tools Local/ref
git -C Local/ref checkout 7c036cbc043627291dd61e1b3bb565b394916d32
git clone https://github.com/keylimesoda/MaddenAmp Local/amp
git -C Local/amp checkout f10982720d17b934ec8cd7d3a4dee5e01f6f1acb
python extract.py
node test.cjs
~~~

The reference repositories are read as data only. Keep both local with their original licenses. audit.py reads the C# declarations without building or running the editor.

The viewer test uses a minimal DOM stub. It checks counts, player search, detail rendering, signed yardage and a season example. Open Atlas.html locally in a browser for visual review.

## Madden 27 source snapshot

Run `python intake27.py` here after generating the stock atlas and placing the supplied ROSTER-Official in Local/M27. The reader pins SHA-256 74156b370de1dd7f421747b015b8a5fd93cf71906b15c0d09bbcd9ebef930264. Header identifies Madden-27-RL5-9280390. Currency and provenance beyond the supplied file are unverified. Keep the input and exports local.

The reader follows the packed tag and modified integer conventions described in [FMTDev's TDB2 parser](https://github.com/FMTDev/FMT.Madden26Plugin/blob/main/Source/Windows/m27converter/streams/TDB2/TDB2Parser.js). It is specific to this FBCHUNKS layout. It reads the zlib stream at byte 74 and checks exact consumption of each gzip appearance payload and all seven top-level tables. No write-back support.

* [Player list](../../../Rosters/Local/M27/players.csv) includes raw PLAY columns. Empty cells indicate omitted fields. PositionCode treats omitted PPOS as probable QB code 0 for browsing only. Raw PPOS stays blank. Code 21 appears to represent long snappers.
* [Team counts](../../../Rosters/Local/M27/team_counts.csv) include 1,964 players assigned to teams plus 1,184 free agents. The 05 stock NFL/FA pool has 2,009 rows. That is a baseline count, not an established hard limit.
* [Code comparison](../../../Rosters/Local/M27/PLAY_comparison.csv) compares PLAY only. There are 51 shared codes, 55 source-only and 64 target-only. Same code does not guarantee equivalent meaning or units. Check PLCT for contract details and [equipment](../../../Rosters/Local/M27/equipment.csv) for named items. Loadout is the zero-based array index. appearance.json preserves nested decoded data.
* PGID links all players to matching appearance CNID values. DCHT, INJY, PLCT and PRSN have no orphan player keys. No dedicated 05-style career or season stat tables were found. No player selection, conversion, asset replacement or game installation has been performed.

## 2026 roster size target

Run `python capacity.py` after intake. [Candidate pool](../../../Rosters/Local/M27/candidate_pool.csv) excludes [41 long snappers](../../../Rosters/Local/M27/excluded_long_snappers.csv) with source PLAY.PPOS 21 before ranking (one per club and nine free agents). The 2,232 candidates include 1,932 team players plus [300 free agents](../../../Rosters/Local/M27/top300.csv) by descending source POVR, then ascending PGID. The 69 OVR tie takes 46 of 63. One selected free agent has INIR set. [Team fit](../../../Rosters/Local/M27/capacity.csv) compares against zero-based template member 2. IR means an INJY row with INIR=1 linked by PGID.

The filtered roster contains 1,657 non-IR team players and 275 on IR. Arizona needs 67 total slots and 15 injury slots. 29 clubs exceed 55 total and 18 exceed eight IR rows. Patch 6 template member 2 has 55 PLAY and 8 INJY slots. Member 1 has 110 and 16. These counts suggest one-team and two-team layouts. They do not prove runtime enforcement or loading order. Member 5 has 16,756 PLAY slots and 11,571 used. Replacing the 2,009 NFL/FA records yields 11,794 rows. DB_TEAMS team records are tightly sized, including only 281 free agent rows. Rebuild affected members if used. Verify exhibition loading, franchise cutdowns, signings, IR and save/reload before selecting a runtime cap.

## Player ratings

Run `python ratings.py` after capacity.py, then `python -m unittest test_ratings`. [Madden 05 ratings](../../../Rosters/Local/M27/ratings05.csv) contains source identifiers and 22 ratings. Copy 18 like-named ratings, rename PBKT to PBTK and round the equally weighted mean of PTAS, PTAM and PTAD to the nearest integer for PTHA at every position. Ignore other modern ratings. The earlier candidate selection still uses the source overall for free-agent ranking.

Initialize POVR with the [MaddenAmp positional calculation](https://github.com/keylimesoda/MaddenAmp/blob/f10982720d17b934ec8cd7d3a4dee5e01f6f1acb/MaddenEditor/Core/Record/PlayerRecord.cs#L2650) without height or weight adjustment. Initialize PIMP from this converted Overall using [procwin’s importance estimator](https://github.com/procwin/madden-db-tools/blob/7c036cbc043627291dd61e1b3bb565b394916d32/save_tools.py#L86) and its [position coefficients](https://github.com/procwin/madden-db-tools/blob/7c036cbc043627291dd61e1b3bb565b394916d32/setup/pimp_ratings_calc.pkl). Both values are bounded to 0–99. The original source OVR still determines free-agent selection.

Assume source positions 0–20 correspond to the same numbered 05 positions. Match DCHT by original player ID, team and primary position. Missing numeric fields in DCHT represent zero. The model defaults to depth index 0 when no matching row exists (300 free agents, 275 IR team players and 104 other team players). This is an estimation fallback, not a depth-chart assignment. Recalculate if positions or depth charts change.

Against 2,009 stock PC players, Overall matches 1,643 exactly and all within one. Importance averages 4.87 points absolute error when evaluated with stock Overall. On the converted roster, 122 players reach 99 Overall, including 55 defensive linemen. No distribution rescaling was applied.

Do not assume the game rebuilds these fields on import. [Community field references](https://forums.operationsports.com/forums/forum/football/madden-nfl-football/madden-nfl-old-gen/madden-nfl-old-gen-rosters/507522-madden-roster-editor-v1/page90) identify the codes. The timing evidence comes from the PC files.

Run the [archived ratings check](check_ratings.py) with one or more stock-based save paths. The comparison uses POID and both names because franchise PGID changes. All 2,009 stock players matched in the schedule research snapshots.

| Snapshot | SEWT | Changed PIMP | Changed POVR | PIMP / POVR changes with all 20 ratings and position unchanged |
|---|---:|---:|---:|---:|
| ScheduleStock | 200 | 0 | 0 | 0 / 0 |
| Fresh2026 | 0 | 0 | 0 | 0 / 0 |
| ScheduleStockReg | 25 | 780 | 160 | 617 / 0 |

All three are year 0, week index 0. These comparisons demonstrate later changes, but identical initial values cannot distinguish copying from recalculation. Before writing a full roster, test deliberately altered PIMP and POVR independently on a disposable copy, keeping the base ratings constant. Compare against a control at franchise creation, preseason and regular season. No live recalculation test has been run.

## Optional distribution experiments

Run `python -m unittest test_distribution` after generating ratings05.csv. This rebuilds separate trial files. [Distribution report](../../../Rosters/Local/M27/distribution_trials.csv) compares the original 05 roster, selected Madden 27 source players, unadjusted 05 conversion and four 05 trials. For each rating it lists percentiles, counts and percentages at 90+, 95+, 98+ and 99 by position and league-wide. The distribution report covers team players only. Fit curves on team players and apply them to free agents too, except for the separate Injury pools below.

[Player comparison](../../../Rosters/Local/M27/ratings_comparison.csv) shows all 22 fields side by side for 2,232 candidates. M27_source is the supplied rating, including native POVR, PIMP and legacy PTHA (PBKT displayed under PBTK for comparison). M05_unadjusted is ratings05.csv with averaged throw accuracy and legacy Overall and Importance estimates. M05_selective is trial_selective.csv after adjustments and recomputation. Both conversions use the same player pool.

Selective Injury (PINJ) replaces the previous 95% blend. Match the entire stock PC distribution separately for team players (1,728 to 1,932) and free agents (281 to 300), including kickers and punters. Assign the stock quantile at each modern rank midpoint. Ties in source Injury are split by SHA-256 of the decimal source ID for reproducibility, without implying a medical difference. No ten-point cap or rare-99 exception for this field. The lower tail can move from 74 to 14. Review injury frequency and duration in gameplay and simulation separately before finalizing. The benchmark Overall formula omits PINJ.

The [selective trial](../../../Rosters/Local/M27/trial_selective.csv) keeps original source IDs and adds numeric position for review. For each input, locate its midpoint percentile among modern peers and blend toward the matching legacy percentile. Preserve ties within the same curve. League-wide weights are 90% for awareness, 60% for stamina and toughness. Other attributes use position groups, pooling paired ends, tackles, interior offensive linemen and outside linebackers. For DE, DT and TE, blend 90% for athletic ratings and 95% for others. Elsewhere use 30% and 50%. Preserve rare source 99s when at most 0.5% of peers share them. Limit changes outside Injury to ten points in the selective trial. Except for selective Injury, leave kickers, punters, kick power, kick accuracy, kick return, throw power and throw accuracy alone in all trials. Recalculate Overall and Importance after blending. No Overall targets.

Light, balanced and strong are comparison runs with 40/70/90% blends, multiplied by 0.65 for athletic attributes, without the selective trial's ten-point bound or rare-99 rule. Coefficients are exploratory. Rounding and preserving ties can leave gaps in the upper tail. Review gameplay and remaining high Overall concentrations before adopting a profile. The raw conversion remains authoritative.

## Full Overall distribution match

Run `python -m unittest test_ratings test_distribution test_match_overall` from Rosters after generating ratings05.csv. [Interactive comparison](../../../Rosters/Local/M27/overall_curve.html) · [Exact counts](../../../Rosters/Local/M27/overall_curve.csv) · [Matched ratings](../../../Rosters/Local/M27/ratings05_matched.csv) · [Player comparisons](../../../Rosters/Local/M27/matched_comparison.csv).

M05 matched starts from M05 selective. Reference pools are stock Patch 6 teams and free agents excluding historical teams. Scale each exact stock Overall count by the ratio of new to stock players in that pool. Round to whole players and allocate remainders to minimize relative error for individual and combined pools. Check all 100 scores, including empty ones. The combined comparison uses the combined pool ratio. The candidate list is fixed before any adjustments.

Keep K/P unchanged, reserve their slots, and rank other players by the unrounded positional score. Assign scores within reach of a ten-point change per contributing attribute from **selective** (in addition to earlier adjustments). Resolve assignment conflicts by reachable score bounds. Prefer preserving order when feasible. Move contributors one point at a time using their Overall weights and a penalty for large changes. Protect speed and awareness with additional cost. Keep non-QB awareness at 90+ unchanged and avoid promoting it across 90. Preserve throw power, throw accuracy, Injury, kick return and kicking ratings. Recompute Overall and Importance. This matches the whole league, not individual position distributions.

All 51 occupied combined scores fall within 10% of the stock share. Teams alone have eight small-count exceptions at 48, 50–55 and 99, all the nearest integer possible. The four 99s are all K/P because those ratings were preserved. Top non-specialists reach 98. This is a separate preview for review before game integration. The selected free agents are redistributed to match the stock free-agent pool, which can lower their ratings substantially.

## Long-term franchise comparison

Run `python franchise_ratings.py` after the matched conversion. Reads the six existing scratch snapshots listed in [snapshots.csv](../../../Rosters/Local/Franchise/snapshots.csv) and rebuilds the [offline comparison](../../../Rosters/Local/Franchise/index.html). Keep generated data and saves local. SEYR starts at 0. StressTest is SEYR 12, SEWT 25, SEWN 0 (season 13, regular Week 1). StressTestTime is SEYR 6, SEWT 0, SEWN 0 (season 7 preseason). The Fresh2026 schedule experiments use legacy rosters. The matched 2026 data is an unsimulated projection. Saves may be from separate runs and do not constitute a controlled longitudinal experiment.

Count franchise team IDs 0–31, including the relocated club, and include injured reserve. StressTest also holds 489 free agents and 1,524 records at TGID 1014, excluded from team counts. The cohort export includes separate non-IR and free-agent rows. Original players match stock on POID and both names. Treat unmatched players as likely later entrants. Tracking across seasons 7 and 13 also checks six years of aging and pro experience. Only continuing team players enter that comparison, so selection favors survivors. The experience export interprets omitted Madden 27 PYRP as zero. Its rookie row overlaps the 0–2 group.

Stock Week 1 has 221/1,749 team players at 90+ versus 123/1,626 in season 13. Season 7 has 342/1,663, including 328 original players. By season 13 only 201 originals remain on teams. Among the 1,425 later entrants, 65 are 90+ and six are 95+. Of 459 later entrants observed on teams in both StressTest snapshots, 14 reached 90+ at the earlier observation and 51 at the later one. Development happens among survivors. Investigate incoming draft attributes, progression and attrition separately. Do not assume starting ratings alone can stabilize a franchise.

For a controlled comparison, use stock and converted Week 1 snapshots with identical franchise options and multiple independent runs. Track exact rating shares by position and experience, generated rookie ratings before progression, cuts and retirements. Compare season 1, 3, 7 and 13 in the same phase before tuning. No changes to roster outputs or game files are made by this analysis.

## Player bio conversion

Run `python bio.py` after capacity.py. [Bio export](../../../Rosters/Local/M27/bio05.csv) contains age, years pro, height, weight, jersey number, years with team, handedness and draft round/pick. Omitted numeric fields use zero. Height is PLAY.PHGT in inches and weight is appearance WLBS minus 160 in the legacy field. Prefer PLAY height for Harrison Wallace III (72 versus the appearance record's 42). Three 160-pound source defaults are flagged. Convert undrafted 63/511 to legacy 15/63 per the field guide. Forty names need review before writing NUL-terminated legacy fields. College, audio, identity and team IDs require separate lookup or assignment. Career stats are deferred.

### December roster depth pass

The source-controlled tool `balance_builtin_roster.py` stages the starting-roster balance
pass from the exact pre-balance archives. Madden's in-game 44-player requirements
use combined T, G, DE and OLB groups; no FB minimum. The pass also gives every
team 2+ LOLB and 2+ ROLB, retains one K and P and caps rosters at 55. It protects
three QBs wherever already present when cutting for room. Role-based DE moves
are tied to team position reports (links in the receipt). Existing attribute
values do not change; only overall and importance are recalculated for a
position change. The cap55 receipts confirm returning players' original clubs.

The candidate receipt and CSVs for players, transactions and positional counts
are in `Local/History/2026-12-15/RosterBalance-Dec15/Candidate`. The previous
canonical pair and roster are kept next to the candidate for rollback. The
stage command expects the previous-hash archives and matching Current snapshot,
refuses a dirty snapshot, and writes only to its supplied output directory.
Only two installed database archives were replaced; the installer, DLL, draft
generation and saved franchises were not changed. Gameplay/rollover verification
requires a new franchise created from the default roster.
