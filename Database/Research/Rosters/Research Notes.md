# Rosters

For a new upload, follow [RERATE.md](../../../Rosters/RERATE.md), the single current production guide. Below are research findings and historical examples, not alternate production instructions.

**Current built installer 1.2.6.0:** 1,760 club players, 621 free agents, 110 club players at 90+, including the approved 57-player polish. The stage matches the test build; offline checks passed and fresh-franchise live verification is pending. Installer 1.2.5.0 predates this roster. See [Overall formulas](Overall%20Formula.md).

## Opening payroll candidate

[PayrollCandidate-2026](../../../Rosters/Local/PayrollCandidate-2026) contains both staged archives, the matching roster, [32 team totals](../../../Rosters/Local/PayrollCandidate-2026/payroll.csv) and a [hash receipt](../../../Rosters/Local/PayrollCandidate-2026/receipt.json). It builds on TeamRatingsCandidate-2026. Only TEAM.TMSA and its table checksums change. The cap and penalties are unchanged.

From Rosters, reproduce in a new folder with `python -B stage_payroll.py "F:/Madden 05/MaddenNext27/Saves/Saved/Salary.fra" --out Local/PayrollCandidate-Retest`. The pinned opening save supplies native PCSA charges in $10,000 units. Match clubs by abbreviation because TEN and HOU change IDs. A roster or salary change requires a new opening capture and reviewed pins.

The Salary2 release test showed that subtracting 6,005 units from Baltimore's inherited 5,565 wrapped the 19-bit field. The offline replay starts at 35,089 and ends at 29,084 with 2,900 in next year's penalties. Tennessee's CPU signing moves 21,916 to 22,223.

For runtime testing, verify both input hashes against the receipt and stage both archives together under data0 in a disposable copy. Start a new franchise, check all opening totals and repeat the release, save and reload. Existing franchises retain their own TEAM records. Discard the test copy to roll back. Keep the candidate separate from Current until verified.

[Player salary implementation plan](../Budgets/Player%20Salary%20Implementation%20Plan.md) · [Contract research](SalaryResearch.md)

See [franchise finances and contract limits](../../../Franchise/Budgets/README.md) before converting salaries to 2026 dollars.

## Default roster editing and rating evidence

Use the [roster guide](../../../Rosters/README.md) and [shared Database workflow](../../README.md) for default roster edits, synchronized team/franchise copies and installer staging. Existing franchises keep their own roster; a raw rating-table edit does not automatically refresh stored Overall or the depth chart.

[Local/Current/MaddenNext27.ros](../../../Rosters/Local/Current/MaddenNext27.ros) is the historical read-only reference captured December 15, not the editing source. See [Overall formulas](Overall%20Formula.md) for the offline estimator, separate native coefficients and stock versus installed checks. Keep experimental ratings and native quick-sim behavior separate. The historical conversion snapshot contained 32 clubs and 572 free agents; the estimator reproduced all 2,332 stored Overall values because that conversion initialized them from the same model. This is not an independent stock fit. During the old stage-ratings workflow, affected depth slots were re-ranked while ties and cross-position backups retained their order; long snapper and third-down back were reviewed separately.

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

**December 19 native research update:** [Importance, stamina, injury and toughness](Durability/README.md) supersedes the earlier depth-rank approximation for club PIMP and the distribution-only durability experiments below. Stock `70AE00` uses team/position-group Overall means and fixed position weights, with no depth-rank input. It matches 1,724/1,728 original club players and all 101,301 regular-season-opening club observations in the two 30-year careers. FA values ordinarily persist outside club membership. PSTA/PINJ share a quick-simulation injury gate with 1:3 weights, STA directly controls played-game fatigue and recovery, and TGH controls short-term injury recovery and injury-conditioned working rating penalties. Opening roster conversion proposal: derive club IMP after final Overall/affiliation/position, preserve known FA values and retain direct modern durability pending outcome calibration. [Dry-run CSV](Durability/Local/conversion_dry_run.csv), [evidence matrix](Durability/evidence_matrix.csv) and [raw checkpoint inventory](Durability/checkpoint_inventory.csv). This is research only. The following paragraphs document the original conversion and prior experiments.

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

### QB-only rerating test (Dec 18, 2026)

Start from the designated install's Phase 5 test, not from Madden 27 raw attributes. Use the NFL QB Index full 2025 review and Week 15 2026 as editorial cross-checks, weighted by sustained vs short-term performance rather than directly converting ordinals, plus the existing Madden 27 translation for player traits. Assign editorial tiers to 58 QBs; for the other 50, take back half the Phase 5 awareness uplift rather than claiming player-level data we do not have. Preserve movement, throw power, native calculated tendency and stored tendency. Edit only awareness, throw accuracy, and initialize stored QB Overall from the unchanged legacy project formula. An in-game freshness check is still needed.

All 108 active roster/free-agent QB identities had exactly one copy on each archive side. Rehearsal and live readback verified 470 cells in 34 PLAY tables (DB_TEMPLATES entry 5 and DB_TEAMS club/free-agent entries). Club projected median 76 to 73; 90+ count 14 to 5. No other positions, salary data, depth charts, saves, DLLs or installer payloads changed. Player-level before/after evidence: Rosters/Local/QBRerateTrial.

Evidence: https://www.nfl.com/news/nfl-qb-rankings-index-week-15-2026-nfl-season and https://www.nfl.com/news/ranking-all-63-starting-quarterbacks-from-the-2025-nfl-season . Next: verify displayed and saved QB ratings at fresh franchise creation and Week 1, then keep all salary settings fixed for a matched offseason. Do not treat five as a hard quota or proof of improved cap balance.

### Awareness consumers: known versus unverified

PLAY.PAWR is separate from stored PLAY.POVR and PTEN. The decoded stock PORC QB row has Awareness weight 3.0 vs Throw Accuracy 4.0 and Throw Power 3.5; these are native table coefficients, not assumed sim coefficients. The project's separate legacy Overall estimator contributes about 4 projected QB Overall per 10 PAWR before rounding. Replaying the decoded tendency classifier with only PAWR set to 0, 20, 40, 60, 80, and 99 yielded no label changes across all 2,381 active player rows (108 QB). This verifies no observed tendency classification effect in that replay, not that all played-game behavior is independent.

Continuation of Engine and simulation findings: paired Reg and Post checkpoints in Run-20261218-104021-9377 for 2026, 2027, 2028, 2030, 2035, 2040, 2045, 2050, 2055. Require same PGID, POID, name and team, a unique eligible season PSOF row and >=200 attempts. N=314 player-seasons. Confirmed PSOF saat=attempts, sacm=completions and sain=INT. Within-season Awareness/completion correlation .44-.82; partial correlation after linear adjustment for THA, THP, ACC and SPD +.32 to +.81, positive all nine seasons. Awareness/INT rate partial was negative in eight of nine (one near zero and positive). This is not causation or proof of a direct sim read: derived Overall, playcalling, cast and selection/identity stability remain potential confounds. No direct CPU decision branch, human-controlled effect, pass error, or simulated stat coefficient was isolated.

To isolate: use two copies of a test save and vary only one QB's PAWR (for example 50 vs 90), retaining the same PTHA, PTHP, movement, teammates, playbook, opposition, sliders and stored POVR; verify in the saves whether the engine overwrote POVR. Compare replicated CPU-played matchups (target choice, time to throw, sacks, scrambles), controlled human-played throws as a separate path, and replicated quick sims (attempts, completion and INT rates). Do not compare one box score to infer code. If the game refreshes POVR, mark the direct vs Overall-mediated effect as unresolved until tested. External Madden 05 era strategy guide is qualitative: https://www.ogxbox.co.uk/media/com_eshop/attachments/Madden_NFL_2005_Strategy_Guide_Book.pdf#page=126 .

#### Baker Mayfield 50/70/90 quick-sim fixture

SimTest.fra regular-season Week 1 is the common starting save. Baker Mayfield (TB, QB1, PGID 306, POID 1504) holds stored 87 Overall, 87 accuracy, 94 power, speed 72 and acceleration 65. The three generated test copies differ only in his PLAY.PAWR plus required PLAY checksum; independent readable records and every other table agree. Seed and branch receipts are in Rosters/Local/AwarenessQuickSim/AWR-Fixture.json. Use prepare_awareness_quick_sim.py SimTest for dry verification or --apply to write the fixture set once. The same generator can prepare stratified Throw Power or Throw Accuracy arms separately, but those are not part of this test.

Run two rounds of Sim Season, reversing order in round 2 and reloading each unchanged Week 1 seed. Stop after 272 regular-season games and before playoffs. Check actual attempts, completions, INTs, sacks, yards per attempt, QB identity, role/injury, stored Overall, and identical regular-season score vectors within each arm before treating repeats as independent. If repeats are identical, use another common base state rather than counting deterministic duplicates.

Static trace lead: the earlier verified schedule batch at VA 0x745570 calls the per-match wrapper at 0x7454D0, then 0x7450C0 and 0x707C60. The archived game .data callback table supplies 0x7775D0 for the matchup branch; verify the active pointer live before tracing. PAWR/PTHA/PTHP tags also appear together in a batch setup field list, but that is not evidence of their use in a pass-outcome calculation. Separate game initialization, QB/depth read, roll inputs and stat output before claiming direct effects. No tracing DLL or live game component was installed.

#### Awareness six-run outcome

Six complete 272-game regular seasons from the same matchup grid (ignore mutable per-week game slot ordering). The two runs at each level had differing final scores in 272/272 (50), 271/272 (70), and 271/272 (90) games, so no repeat was a duplicate. Mayfield was still TB QB1 with no current injury row at each endpoint and throw power remained 94. This does not verify he had no midseason injury.

| Start PAWR | Completion % (R1, R2, pooled) | INT / 100 attempts (pooled) | Yards/attempt (pooled) | End OVR R1/R2 | End PAWR R1/R2 | End THA R1/R2 |
| --- | --- | ---: | ---: | --- | --- | --- |
| 50 | 54.0 / 50.0 / 51.9 | 6.01 | 5.58 | 79 / 73 | 57 / 50 | 87 / 81 |
| 70 | 57.3 / 59.5 / 58.4 | 4.06 | 6.29 | 87 / 88 | 70 / 74 | 87 / 89 |
| 90 | 60.5 / 60.2 / 60.4 | 4.20 | 6.28 | 96 / 94 | 94 / 92 | 88 / 87 |

Pooled attempts/completions/INT by arm: 1098/570/66, 960/561/39, 1120/676/47. Completion rate rose in both rounds. Both higher arms beat 50 on INT rate in both rounds, but 70 vs 90 reversed between rounds and pooled yards/attempt were alike. This estimates the effect of starting PAWR on a season with progression, not an isolated per-play coefficient. Two repeats per arm and one QB do not establish a production curve or a hard threshold. Fix initial POVR for short causal probes, initialize derived POVR for production roster edits, and verify where the match routine consumes ratings before using this as calibration. Compare short single-match captures or native consumption, not more full seasons with changing ratings.

#### Baker quick-sim NFL calibration

Established-QB default: weight current/prior/second-prior season rates 50/30/20 when current sample is credible; reduce current weight for low attempts or interrupted roles. Prefer league-relative results rather than importing raw 2026 stat levels. NFL.com career rows through Dec 18 show Mayfield 2026 = 191/295, 1972 yards, 7 INT; 2025 = 343/543, 3693 yards, 11 INT; 2024 = 407/570, 4500 yards, 16 INT. Weighted target is 65.60% completion, 2.36 INT/100 attempts, and 6.96 yards/attempt. Current NFL league context from 32 official team rows: 8707/13649, 98140 yards, 311 INT (63.79%, 7.19 Y/A, 2.28 INT/100). This is a current snapshot comparator, not a separate league-normalization for each historical season.

Madden arm-specific league completion rates 56.70/56.61/56.02%, Baker 51.91/58.44/60.36%; differences -4.79/+1.82/+4.34 points. Baker's INT rates differ from his Madden league by +1.94/-0.04/+0.18 per 100 attempts; his NFL relative reference is approximately +0.08. Low-to-mid 70s is a working range for this QB only; leave installed PAWR 74 unchanged. It is not an exact inverse fit, not a recommendation to fix league sim rates through roster, and not a shared curve for other QBs. Both low-AWR saves ended with Mayfield QB1 and 94%/99% of Tampa attempts. NFL evidence: https://www.nfl.com/players/baker-mayfield/stats/career and https://www.nfl.com/stats/team-stats/offense/passing/2026/reg/all .

#### Single-week Awareness gate

All three completed the same TB at CIN matchup, with one PPGA for Mayfield, still QB1. PAWR stayed at 50/70/90 respectively; stored POVR 87, THA 87, THP 94, movement and tendency did not change in any branch. AWR50: 23/44, 242 yards, 2 TD, 2 INT, 2 sacks (TB lost 21-35); AWR70: 21/29, 292 yards, 2 TD, 0 INT, 2 sacks (TB won 24-17); AWR90: 15/28, 110 yards, 1 TD, 1 INT, 4 sacks (TB won 27-20). Four-frame outcome measures (playing time, morale and streak/progression bookkeeping) are not treated as pregamed rating differences. The three different games are not a dose-response estimate; the gate only verifies player rating fields remained stable through a single simulated game and its save. Use this fixture for an observation-only trace of the matchup path; player-field reads need classification as initialization vs actual outcome use. No roster changes.

#### League-wide QB trait quick-sim outcome

Seed `4_QBTraits.fra` derived from `SimTest.fra`, with eight control teams and four per high/low treatment for PAWR, PTHP and PTHA. All 87 rostered QBs took their team's QB1 baseline ratings, stored POVR and PTEN before the one-trait treatment; within-team initial ratings match so backup substitution does not discard the treatment. Speed/acceleration were not independently tested. See `Rosters/Local/AwarenessQuickSim/LeagueQBTraits.json` for IDs and initial values.

`4_QBTraits1.fra` through `4_QBTraits3.fra` each completed the same 272 regular-season matchups and no played postseason game. Final scores differed in 271-272 matchups per pair of runs. Read year-zero PSOF for seed QB IDs (no identity or team changes), aggregate all edited QBs within team, and average team-season rates equally within each arm. Primary share averaged 79.3% overall (67.3% in low accuracy). Sensitivity including unedited QB replacements, including 180 Cooper Rush attempts in run 1, preserved the main conclusions. Exclude non-QB pass attempts and keep sacks per 100 dropbacks, not per 100 attempts.

| Trait | Mean starting high / low | Completion % high / low | INT / 100 high / low | Yards per attempt high / low | Sacks / 100 dropbacks high / low |
| --- | --- | --- | --- | --- | --- |
| Throw Accuracy | 98.50 / 73.75 | 60.68 / 52.26 | 3.48 / 4.55 | 6.61 / 5.29 | 8.55 / 8.61 |
| Awareness | 92.25 / 60.50 | 59.21 / 54.91 | 3.65 / 3.93 | 6.31 / 5.69 | 7.46 / 8.94 |
| Throw Power | 98.00 / 79.75 | 57.81 / 57.57 | 4.10 / 3.64 | 6.33 / 5.75 | 8.26 / 8.64 |
| Control | unchanged | 56.66 | 3.86 | 5.89 | 8.75 |

Accuracy led on completion rate, INT rate and Y/A in all three runs and all four OVR blocks. Awareness led on completions, Y/A and lower sacks in each run, but completion gains were much smaller in the two upper OVR blocks and INT results were mixed by block. Power led on Y/A by +0.50 to +0.63 across runs, with no consistent completion gain for edited QBs; higher INTs may be team-context or play-mix effects. Teams remained in their assigned arms across repeats, so repeats address sim variance, not residual team effects. End OVR diverged and roles changed: these are season outcomes, not direct per-play coefficients. For tuning, prioritize accuracy for completion and interception targets, use awareness as a secondary lever, and keep power anchored to arm strength. If a quantitative calibration is needed, swap high/low assignments within the same teams from Week 1 so each team serves as its own comparison. No installed roster or mod changes made by this analysis.


#### Rank-based QB rerate: paired season validation

Compared `SimTest_1.fra` and `SimTest_2.fra` (Week 1 seed `SimTest`) with `5_QBRank_1.fra` and `5_QBRank_2.fra` (same seed plus 28 QB edits; receipt `Rosters/Local/AwarenessQuickSim/QBRank-Preview.json`). Shelf roster not changed. All four completed the same 272 regular-season matchups by week/home/away before any postseason games. Every pair had 270-272 different final scores. Full-season effect includes lineup, progression and stochastic differences.

The NFL reference is a weighted 2026 snapshot/2025/2024 within-season midrank by comparable workloads, not a raw target; season weights 50/30/20 before discounting low attempts. 100-199 attempts were ranked separately in the source. No direct matching of raw NFL and Madden passing numbers. Madden ranks use all rostered QBs with at least 200 attempts each run, with larger sample cutoffs applied to the matched evaluation as sensitivity. Analyze ranks with the actual number qualified and throw totals; quartile counts alone are mechanical unless tracking which players cross the line.

| Result | Control 1 | Control 2 | Candidate 1 | Candidate 2 |
| --- | ---: | ---: | ---: | ---: |
| QBs with 200+ attempts | 35 | 36 | 37 | 34 |
| QBs with 100-199 attempts | 4 | 3 | 6 | 6 |
| League QB completion % (diagnostic) | 56.05 | 57.12 | 56.45 | 55.87 |
| Mean absolute completion rank gap to NFL | 28.8 | 25.8 | 19.6 | 21.1 |
| Mean absolute lower-INT rank gap to NFL | 31.7 | 27.4 | 24.1 | 31.8 |
| Mean absolute Y/A rank gap to NFL | 27.3 | 22.7 | 26.1 | 20.6 |

Rank gaps are percentile points over the same 21 qualified NFL-matched QBs in all four runs, 18 edited. Completion rank gaps at 300+ attempts (15 QBs) were 27.3/25.9 versus 18.4/22.8, and at 350+ (10 QBs) 22.3/28.5 versus 18.2/23.0. Completion improved at each cutoff; INT and Y/A were not consistent enough to justify blanket adjustments. Goff completion percentile 61/88 to 91/99 versus NFL benchmark 91; Stroud and Lawrence looked less inflated, while Daniels still ranked low for completions. Nix is a Y/A outlier, which is not by itself evidence to lower THP. Cousins led Minnesota attempts all four times. Penix led Atlanta in one control and both candidates, so possible baseline churn, not a demonstrated candidate-only flip.

Retain Accuracy adjustments as a candidate for player-specific review rather than treating the four runs as production proof. AWR and THP should not be globally reset from these results. Engine-wide volume, rate levels and dispersion are separate tuning targets. No game files, contracts, salaries, or staging were changed.


See [Overall formula reference](Overall%20Formula.md) for the 21 position calculations, native PORC coefficients, and December 19 stock versus test-build checks.

### Specialist quick-sim traits (K/P) — December 19, 2026

`6_KPTraits.fra` is a matched Week 1 branch of `SimTest.fra`. Each position independently has 8 unchanged controls and 4 players per low/high arm for PKAC, PKPR and PAWR; assignment is stratified by starting OVR, prior traits, team and opponent strength. Each changed row has one trait changed and project-estimated POVR recomputed. No other tables changed. Three trials complete the same 272 regular-season matchups before playoffs; 271–272 final scores differ per pair. Two unchanged SimTest outcomes provide same-player baselines. All 64 specialists retained team and position. Receipt: `Rosters/Local/AwarenessQuickSim/SpecialistTraits.json`.

**Kickers:** Three trial seasons pooled, primary player only. FG by distance from BKIC/PSKI.

| Trait | Starting low/high | FG attempts low/high | FG% low/high | 1–29 yd FG% low/high | 30–39 | 40–49 | 50+ | PAT% low/high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Accuracy | 72/98 | 481/465 | 62.37/83.66 | 80.83/85.94 | 78.23/87.92 | 53.54/84.68 | 22.99/67.19 | 98.39/99.14 |
| Power | 78/99 | 431/458 | 71.23/78.60 | 86.00/87.39 | 90.00/83.70 | 59.09/79.03 | 38.60/56.25 | 99.42/98.79 |
| Awareness | 50/95 | 458/403 | 73.36/74.94 | 86.87/90.12 | 85.82/81.89 | 69.66/73.44 | 42.50/46.27 | 99.01/99.03 |
| Control | unchanged | 870 | 76.67 | 85.57 | 88.28 | 75.00 | 48.37 | 98.82 |

High accuracy beats low overall and 50+ in all three runs; power beats low overall and at 40+ in all three. Longest FG is 56 for every pooled arm including low power, so this trial does not establish a power-dependent maximum legal range. Awareness FG effect reverses in one repeat; no reliable independent effect. Almost all FG attempts remain with the assigned kicker (99.37–100% mean per arm). Kickoffs may be handled by the punter; do not infer kickoff distance or touchbacks from the kicker's assigned traits without verifying actual role.

**Punters:** primary player only. Pooled counts and net/gross YPA from signed game stat reads.

| Trait | Starting low/high | Punts low/high | Gross yards low/high | Net yards low/high | Inside 20 % low/high | Touchback % low/high |
| --- | --- | --- | --- | --- | --- | --- |
| Accuracy | 72/98 | 1138/1116 | 42.88/43.98 | 33.19/34.32 | 33.04/33.33 | 10.98/13.80 |
| Power | 78/99 | 1001/1146 | 42.54/44.31 | 32.58/34.87 | 31.57/33.77 | 10.99/14.05 |
| Awareness | 50/95 | 1154/1089 | 43.13/43.67 | 33.97/34.58 | 32.41/33.61 | 12.91/11.75 |
| Control | unchanged | 2242 | 43.25 | 34.14 | 33.32 | 12.36 |

Power and accuracy improve gross/net in every repeat. Awareness shows small gross improvement but mixed net and placement, not sufficient for a strong placement adjustment. High accuracy does not consistently improve pinning inside 20 and increases touchbacks in these trials; field position and opportunity need control before inferring directional punt accuracy. Jake Bailey (low power) took 30.3% of his team's punts in one run; team-wide aggregate sensitivity also preserves power and accuracy direction. Prior same-team baselines support both (equal-weight team-season net change: accuracy +0.90 high / -0.73 low; power +0.92 high / -1.31 low).

Stat decoding: BKIC.gpny is stored as 12-bit signed net punt yards. Examples Jason Sanders -10 (raw 4086; trial 3), Ryan Rehkow -14 (raw 4082; baseline 2). Decode before summing; PSKI.spny then agrees exactly with every game total across all five runs. Do not misclassify the unsigned read as an in-game overflow. Other total fields reconcile too.

Progression: low PKAC started 72 and finished mean 79.0 (K) and 79.2 (P); high PKAC started 98 and ended 98.2/98.6. PKPR stayed at starting levels. AWR50/95 retained separation. This reveals a possible strong in-season accuracy normalization that deserves a progression-specific test, not a direct per-play coefficient. For rating calibration use distance-adjusted FG quality for K PKAC, distance/strength evidence for P PKPR, and placement plus net relative to field position for P PKAC. Keep awareness conservative; do not set it to achieve an arbitrary OVR. The observed effects include progression, OVR, team context, and lineup selection. Preserve independently evidenced traits and use rank-based NFL comparisons, not raw stat equivalence. The salary tables, live roster and installer remain unchanged.

### Historical quick-sim trait screening — both 30-year careers (December 19, 2026)

Matched pre-season ratings from each Reg checkpoint to regular-season BOFF/BDEF/BOLN/BKIC/BKPR game rows in the corresponding Post checkpoint. Matched identity (PGID, POID, names, age, team and position) for 100,825 of 101,301 opening club player-seasons across both careers: 60 seasons, 16,320 completed regular-season games (272 per year), 85,052 matched player-seasons with a recorded event. Excluded playoffs by SEWT and used opening ratings rather than post-progression ratings. The runs predate the new roster and salary configurations; this is a gameplay-trait study, not a new financial audit.

Each of the 20 base ratings plus stored OVR, height, weight and tendency was screened for 21 positions. Outcomes were normalized using within-run/year/position percentile ranks and residualized for opening age, depth, team offense/defense and opponents' average ratings. Opening injury rows were excluded. Require reasonable opportunity (e.g. QB 200+ attempts, HB 80+ carries, WR 25+ receptions, K 15+ attempts, P 30+ punts; defense/line 8+ weeks with a recorded event, not a snap-based filter). Separate reports for each run and 2026–2035 vs 2040–2055 check consistency. Correlations are adjusted rank associations, not isolation of one attribute, per-rating-point effects or independent causal coefficients.

| Position/metric | Attribute | N pooled | Pooled r | Run 1 / Run 2 |
| --- | --- | ---: | ---: | --- |
| QB completion% | PTHA | 2039 | +0.43 | +0.43 / +0.43 |
| QB sack rate | PAWR | 2039 | -0.37 | -0.33 / -0.41 |
| QB rush attempts | PACC | 2039 | +0.48 | +0.49 / +0.48 |
| HB yards/carry | PACC | 3406 | +0.45 | +0.51 / +0.38 |
| HB fumbles/touch | PCAR | 3406 | -0.26 | -0.24 / -0.28 |
| HB broken tackles | PBTK | 3406 | +0.37 | +0.37 / +0.36 |
| FB yards/carry | PAGI | 1194 | +0.42 | +0.28 / +0.55 |
| WR drop rate | PCTH | 6192 | -0.36 | -0.38 / -0.35 |
| WR yards after catch/reception | PAWR | 6192 | +0.54 | +0.51 / +0.56 |
| WR yards after catch/reception | PACC | 6192 | +0.24 | +0.22 / +0.25 |
| TE receiving yards | PSPD | 1758 | +0.57 | +0.57 / +0.58 |
| TE yards after catch/reception | PAWR | 1758 | +0.52 | +0.48 / +0.55 |
| LT pancakes | PRBK | 1903 | +0.25 | +0.23 / +0.27 |
| C pancakes | PRBK | 1864 | +0.29 | +0.28 / +0.30 |
| LE sacks | PSTR | 2256 | +0.49 | +0.49 / +0.50 |
| RE sacks | PSTR | 1969 | +0.47 | +0.44 / +0.50 |
| DT sacks | PSTR | 3959 | +0.32 | +0.33 / +0.31 |
| DT tackles | PTAK | 3959 | +0.46 | +0.45 / +0.48 |
| LOLB tackles | PTAK | 2486 | +0.47 | +0.47 / +0.47 |
| MLB tackles | PTAK | 2685 | +0.39 | +0.39 / +0.39 |
| ROLB tackles | PTAK | 2988 | +0.59 | +0.58 / +0.60 |
| CB passes defended | PSPD | 5742 | +0.54 | +0.56 / +0.53 |
| FS interceptions | PSPD | 2653 | +0.34 | +0.34 / +0.35 |
| SS passes defended | PSPD | 3148 | +0.56 | +0.56 / +0.56 |
| K FG% | PKAC | 1894 | +0.10 | +0.13 / +0.08 |
| P gross yards/punt | PKPR | 1881 | +0.33 | +0.27 / +0.38 |

The adjusted rankings corroborate QB accuracy/awareness and specialist power/accuracy experiments, although the narrow natural range attenuates K accuracy effects. WR/TE awareness and YAC, HB acceleration, DL strength, and DB speed are priority mechanisms for rating calibration. OL pass-blocking versus sacks allowed and FB blocking are weak/unresolved with these box-score measures; not evidence of no effect. Negative seemingly unrelated associations can reflect archetype, skill collinearity, usage and scheme. Do not lower measured physical ratings or tune the global engine to fit these correlations. Defensive event counts lack snaps and coverage targets; role selection can influence outcomes. One player may appear in multiple seasons; do not treat all rows as independent experimental subjects.

Validation: sampled 2026/2040/2055 season attempts, completions, rush attempts, receptions and broken tackles agree exactly with game aggregates; signed negative rushing, receiving and YAC totals must decode with their field widths (e.g. raw season rush 16378 = -6, YAC 8191 = -1). No source saves edited. Reproducible script `Database/Research/Rosters/analyze_career_traits.py`; output `Rosters/Local/TraitOutcomeStudy/{player_seasons,checkpoints,association}.csv`. The association CSV contains 8,376 position/outcome/attribute/split measurements. This is a screening reference; use matched high/low or crossover tests selectively for counterintuitive relationships before assigning attribute formulas.

### Receiving and rushing opportunity — historical usage (December 19, 2026)

From the two-career TraitOutcomeStudy extract, keep 1,707 of 1,920 team-seasons with 100+ matched completions, receiving totals within 5% of matched completions and 150+ rushing attempts. Mean team share of receptions: WR 70.93%, TE 14.04%, HB 11.94%, FB 2.99%; rushes HB 84.74%, FB 8.35%, QB 4.52%, WR 1.49%, TE 0.87%. Shares use season counts from matched opening-roster players, not actual pass targets or snaps.

| Role | Mean receptions | Mean team reception share | Mean carries (HB only) |
| --- | ---: | ---: | ---: |
| WR1 | 69.8 | 23.3% | — |
| WR2 | 63.1 | 21.1% | — |
| WR3 | 41.3 | 13.7% | — |
| TE1 | 34.6 | 11.4% | — |
| TE2 | 7.3 | 2.4% | — |
| HB1 | 24.6 | 8.1% | 253.9 |
| HB2 | 9.8 | 3.2% | 141.3 |

Among position rooms where the unique opening highest-OVR player and opening depth leader disagree (exclude ties, require nonzero outcomes):

| Metric | Discordant rooms | Highest OVR led | Opening depth leader led |
| --- | ---: | ---: | ---: |
| WR receptions | 352 | 61.1% | 32.7% |
| TE receptions | 120 | 90.0% | 9.2% |
| HB receptions | 224 | 85.3% | 13.8% |
| HB rushing attempts | 228 | 31.6% | 67.1% |

Within opening depth slots 0–2 and 12+ weeks with observed stat events, adjusting ranks for team/opponent strength/event weeks, WR catching correlates +0.37 with team reception share, OVR +0.37 (4,519 cases). TE speed +0.51 and OVR +0.35 (1,367); HB speed +0.34, catching +0.21 and OVR +0.32 (2,946). HB rushing share OVR +0.44 within depth, carrying +0.18. The selection on stat-event weeks is not independent of the outcome. Starting depth charts may change during season, and receptions combine allocation and success. No causal proof that the quick-sim routine uses stored OVR directly; actual route/target/snap counts unavailable. This supports an engine-versus-ratings distinction: don't use distorted ratings to compensate for role allocations; future sim-engine work can address opportunity distribution independently. Read-only analysis, no game changes.

### Offensive-line unit versus rushing and sacks — historical careers

Use the same 60-season player/event extract. Strict sample: 326 team-seasons with all five natural OL positions explicitly first on opening depth chart, no opening injury, and matched starting QB/HB sufficient workload; broad sensitivity: 1,083 team-seasons, using first available natural-position lineman by opening depth (then OVR), one at LT/LG/C/RG/RT. Broad proxy is not a verified actual five-man lineup. Require QB1 200+ attempts, HB1 80+ carries, matched team receiving/completion coverage within 5%, total HB carries 150+ and team attempts 200+. Normalize ranks by run/year; adjust rushing for HB movement, tackle-breaking, awareness, HB share, opposing defense (also QB acceleration for all rushers); sacks for QB awareness, accuracy, acceleration, QB share and opposing defense.

| Five-man average | Team YPC r (strict / proxy) | HB YPC r (strict / proxy) | Sacks/dropback r (strict / proxy) |
| --- | --- | --- | --- |
| Overall | +0.268 / +0.293 | +0.101 / +0.133 | -0.113 / -0.117 |
| Run blocking | +0.263 / +0.305 | +0.146 / +0.182 | -0.027 / -0.100 |
| Pass blocking | +0.232 / +0.215 | +0.027 / +0.082 | -0.079 / -0.092 |
| Awareness | +0.192 / +0.201 | +0.044 / +0.033 | -0.092 / -0.065 |
| Strength | -0.133 / -0.077 | -0.138 / -0.020 | +0.109 / +0.041 |

Unadjusted within-run/year quartiles (broad proxy): bottom vs top average OVR 72.15 vs 81.98, team YPC 3.090 vs 3.376, HB YPC 3.276 vs 3.450, sacks/100 dropbacks 8.455 vs 7.769. Bottom/top average run blocking 79.14 vs 88.67: team YPC 3.055 vs 3.364, HB YPC 3.244 vs 3.467. Average run blocking is a stronger predictor of team rushing than minimum run blocking (+0.305 vs +0.186 proxy). For sacks mean PPBK -0.092 vs min PPBK -0.069. Built-in TROL also correlates +0.318 with team YPC and -0.121 with sack rate; this doesn't establish which field the native sim reads. Correlated traits and season-long lineup changes confound direct interpretation. QB awareness independently predicts lower sack rate in the larger separate QB study. These findings support prioritizing run and pass blocking evidence in OL calibration; do not lower strength just because it is weakly negatively associated with YPC, and do not compensate for the sim engine by inflating ratings. Reproduction: `analyze_career_ol.py` (default strict; --proxy broad).

## Opening roster calibration test (19 December 2026)

Use the reproducible [Refined converter](Calibration/Refined/README.md) and [Initial FA](Calibration/Refined/InitialFA/README.md) calculation from the frozen original Madden 27 RL5 data. The converter first adjusts cross-generation movement scales, preserves protected traits, applies evidence-supported skill corrections and bounded positional OVR fitting; it never uses the edited roster as its ratings input. Opening FA aging/inactivity eligibility uses the final opening affiliation, not historical source status. The initial research scenario had 267 source/destination affiliation mismatches, so this eligibility correction matters (13 club players had been penalized; 220 destination FAs had been excluded). Verified deterministic and same source rank inputs; another commercial source edition not yet verified.

At this historical checkpoint the candidate was tested only on desktop. Its local verification receipts are in Rosters/Local/Calibration-Opening-Trial. Readback verified exactly 2,381 identities, each in two copies (34 PLAY tables), 92,932 changed cells across both copies, no unrelated changes, and all cached POVR values match the project estimator. No salary, contract, tendency, depth chart, or other table changes. Native in-game recalculation pending. Club mean 76.50 and FA mean 66.63. 114 club players at 90+, 34 at 95+, 5 at 99, six 90+ QBs. 94 of 622 opening FAs had their projected OVR reduced; zero 85+ FAs.

| Club OVR | Target | Installed test |
| --- | ---: | ---: |
| 99 | 3 | 5 |
| 95-98 | 30 | 29 |
| 90-94 | 83 | 80 |
| 85-89 | 219 | 211 |
| 80-84 | 342 | 335 |
| 75-79 | 330 | 329 |
| 70-74 | 327 | 340 |
| 65-69 | 271 | 319 |
| 60-64 | 122 | 84 |
| <60 | 32 | 27 |

The lower tail is still compressed; do not widen skill penalties merely to force target counts. Test a fresh opening franchise and one season/renewal wave using frozen salary curves and 6% cap/demand growth. At this historical checkpoint no release was built; the later polished result was packaged in 1.2.6.0.

### Initial real-world transaction reconciliation

A separate 19 December NFL roster comparison is recorded in [reconciliation candidates](Calibration/Refined/InitialFA/reconciliation-candidates-2026-12-19.csv). There are 173 unique active-status candidate matches among the game free agents; normalized name/position matches require identity checks and actual contract evidence before importing. 31 clubs have 55 players and Tennessee had 54. Do not arbitrarily waive injured or active players to accommodate current-day temporary replacements; preserve game positional floors and the one-K/one-P opening convention.

Installed the capacity-safe Corey Thornton (CB, PGID 16058) FA-to-Tennessee transaction, using the [official November 25 signing](https://www.tennesseetitans.com/news/titans-sign-cb-corey-thornton-off-carolina-s-practice-squad) and [contract schedule](https://overthecap.com/salary-cap/tennessee-titans): two years, $2.125M, no signing bonus; encoded $2.13M due to $10k granularity. Opening no-bonus deal proxy $1.07M/$1.06M, actual published bases $1.005M/$1.120M. Updated only native player affiliation/contract, applicable FA depth record, and Tennessee TMSA cache $219.16M to $220.23M; rerun converter using corrected affiliation yielded OVR 61 unchanged. All other 2,380 player ratings and raw PLAY rows preserved, both archives read back, no depth chart or other rule changes. See Rosters/Local/Calibration-Opening-Trial/TEN-Thornton/receipt.json. Full roster/contract reconciliation is a separate capacity-constrained review, not necessary to start the rating/salary validation.

### Calibrated opening roster: first-season validation

TestSim.fra at 2026 Training Camp (SHA-256 49dd5abb9e94f2f0b677edfec3a4a8fb51e35ca5329a1a8b488696b1df8b8e53) matched all 2,381 opening player identities by POID and name to the installed template; every source-calibrated base attribute, stored Overall and team affiliation matched. Native end-season TestSimEnd.fra (87a7c4fd4aa35ee3e84706b9a7a1305f552f7722281a53124cf56c6797081e92, SEYR0 SEWT50 SEWN18) had 2,381 matching identities, 18 affiliation changes, 1,050 players with changed attributes. End stored vs estimator: 2,118 exact, 167 native -1, 95 +1 and one -2. Thus the opening import is exact, but the project estimator is not the exact native post-progression formula.

| Club OVR band | Training Camp | Season end |
| --- | ---: | ---: |
| 99 | 5 | 14 |
| 95-98 | 29 | 29 |
| 90-94 | 80 | 149 |
| 85-89 | 211 | 245 |
| 80-84 | 335 | 338 |
| 75-79 | 329 | 305 |
| 70-74 | 340 | 293 |
| 65-69 | 319 | 277 |
| 60-64 | 85 | 79 |
| <60 | 27 | 31 |

1,760 club players at each checkpoint, mean 76.49 to 77.69; 90+ count 114 to 192 (+78), 90+ QBs 6 to 11. Matched original club players gained mean OVR +5.22 MLB (AWR +7.12, TAK +2.81), +5.06 P (KAC +3.19, AWR +2.72), +3.75 FB, +3.31 K, +2.64 LOLB, +2.21 ROLB. These are measured start-to-end differences, including in-season updates, not isolated causal progression settings. Opening 621 FAs had zero at 85+, end remained zero at 85+. 87 injury records, zero INIR; all teams held 55. This confirms the need to tune progression separately, not artificially deflate the opening roster.

| 2026 regular-season statistic | Calibrated trial | Previous wide-finance run |
| --- | ---: | ---: |
| Games completed | 272 | 272 |
| Completion % | 55.88 | 57.08 |
| Passing yards/attempt | 5.77 | 5.96 |
| INT % | 4.52 | 4.11 |
| Sack % per dropback | 9.12 | 9.09 |
| Rushing yards/attempt | 3.72 | 3.72 |
| Field goal % | 77.15 | 76.06 |
| Punt gross/net yards | 43.37 / 33.42 | 43.75 / 34.07 |

Regular season only (SEWT25 game event tables; signed yard decoding); previous run is a nonmatched historical comparison, not causal evidence. Gibbs 1,677 rushing yards, Nacua 1,469 receiving yards. Cap $301.2M at both checkpoints, zero teams over, median room $26.005M, minimum $4M. Opening player charge total $8,405.84M vs cached TEAM.TMSA $8,411.19M, eight individual team mismatches; retain this distinction when auditing payroll. Next assess CPU re-sign/UFA and actual new contracts from 2027; no salary changes based on this season alone.

### 2026-only opening-roster polish — approved 19 December

PFF 2026 season-to-date positional charts (cached Weeks 13–15), 2025 rankings, playing time/injury history and career stage were used as a sanity check, not as OVR values or a reusable calculator input. Sources: [PFF position leaderboards](https://www.pff.com/grades/nfl), [punters](https://www.pff.com/grades/nfl/p?ignoreMinSnaps=true), [2025 punters](https://www.pff.com/grades/nfl/p/2025), [Fox career context](https://www.detroitlions.com/team/players-roster/jack-fox/), [2025 Terrell](https://www.pff.com/grades/nfl/teams/atlanta-falcons/2025?pos=cb), [Jonathan Allen career decline](https://www.pff.com/news/nfl-2026-nfl-free-agency-live-deal-grader), [Walley injury history](https://www.colts.com/news/colts-cb-justin-walley-eager-for-first-game-week-in-the-pros). Rank comparisons pool appropriate subpositions where possible; snap counts and snapshot dates vary. Rookie and late-career corrections were moderated, and both upgrades and downgrades selected on individual evidence rather than imposed quotas.

57 approved players (26 increases, 31 decreases), first applied to the test build's DB_TEMPLATES.dat and DB_TEAMS.dat. The bounded, position-weighted skill fit retains physical traits (speed, agility, acceleration, strength, jumping), throw/kick power, health, tendencies and contracts; it recomputes POVR using the existing estimator, not a replacement overall formula. Exact player IDs, age/experience, individual before/after skill values and target OVR: [PFF Polish 2026.csv](PFF%20Polish%202026.csv). Examples: Fox KAC 83→88, OVR 84→91 (third among 32 active punters); Tyler Bass KAC 76→85, OVR 72→85; Walley AWR 62→78, CTH 69→73, TAK 53→54, OVR 74→82. One-off skill edits are calibrated to the approved target and should not be interpreted as an independently measured real-world attribute rating.

| Club distribution | Before | After |
| --- | ---: | ---: |
| Players | 1,760 | 1,760 |
| Mean OVR | 76.4909 | 76.4847 |
| 85+ | 325 | 324 |
| 90+ | 114 | 110 |
| 95+ | 34 | 30 |
| 99 | 5 | 5 |

372 cell deltas in both physical copies combined, 25 affected club members plus main template. Exact readback verified all 57 player target OVR and attributes; paired archives match across 2,381 club/FA identities. All unapproved player fields, depth charts, non-PLAY tables, salaries and gameplay runtime preserved. Historical verification receipt: Rosters/Local/Calibration-Opening-Trial/PFF-Polish. The result is included in built 1.2.6.0, not the older 1.2.5.0 installer. Start a fresh franchise for in-game confirmation; prior saves remain unchanged. Draft class generation and entering talent distribution are the next research task; progression is intentionally deferred.
