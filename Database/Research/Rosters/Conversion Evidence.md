# Roster Conversion Evidence

Historical findings, not steps for a current rerate. See Rosters/RERATE.md.

## Historical research (stock and conversion)


The following stock discovery predates all roster shipping. That standalone Standard module was retired; see FIRST_RUN.md for the scope of the prototype. Keep licensed material and raw exports out of Git.

[Open the offline atlas](../../../Rosters/Working%20Data/Stock/Atlas.html) or [browse current NFL teams and free agents](../../../Rosters/Working%20Data/Stock/NFL.csv). Current here means the original game season. Select an NFL row to see equipment, attributes, contract and linked records. Use Fields and select All for the complete index. Raw CSV headers are case sensitive.

See the [second-pass evidence and exceptions](Audit.md) and [before/after comparisons](../../../Rosters/Working%20Data/Stock/crosscheck.csv).

## Source map

US Patch 6 PC baseline. TERF member numbers below are zero-based. Both installed template members matched the hash-pinned stock copy despite a different outer archive. The installed DB_TEAMS.dat also matched stock. No saved roster was used.

* data0/DB_TEMPLATES.dat member 5 (sixth) contains PLAY, TEAM, DCHT, INJY, COCH, CITY, CPSE, STAD and TUNI. PLAY has 11,571 unique PGID values. TGID 1 through 32 select 1,728 NFL players. 1009 adds 281 free agents. Preserve other teams and original identifiers. Join TEAM on TGID. Depth slots use TGID, PPOS and ddep. Injuries carry INJL, INIR and INJT.
* Member 9 holds career PC and season PS records. Suffixes OF, DE, KI, KP and NG cover offense, defense, kicking/punting, returns and games. Join on PGID and keep SEYR for season rows. All ten tables resolve to PLAY. Sparse records and always-zero fields do not prove zero performance. PICO also contains player names, IDs and stats. Treat it separately. FANS shares a code but fails the player join.
* data0/DB_TEAMS.dat has 232 members. Every main PLAY row has an identical decoded copy. Additional_PLAY.csv contains 452 other rows, including teams 1010 and 1011 which resolve the 94 otherwise missing depth references. See team_members.csv for the per-member comparison. Confirm which copy each mode reads with isolated canaries before writing either archive. Coordinate whole-file conflicts with Franchise/Schedule and any other templates changes.

## Evidence and limits

Rosters/Working Data/Stock/5 and 9 contain exact member.db files and CSVs for populated tables. fields.csv includes every descriptor, even for empty tables. Bit offsets start at the low bit of each little-endian record. firstRowOffset is member-relative. Raw exports preserve numeric bit patterns, including type 4, and decode NUL-terminated text as Latin-1. Type 2 is treated as signed in readable stat exports. Estimated year is 2004 plus signed SEYR. Check PGID 678, Peyton Manning. Six passing seasons from 1998 through 2003 sum to 24,885 yards, matching PCOF.caya.

[procwin's MIT-licensed Madden 05 PS2 dictionary](https://github.com/procwin/madden-db-tools/tree/7c036cbc043627291dd61e1b3bb565b394916d32) supplies candidate labels and value guides by code, never PC offsets. Keep the upstream LICENSE with local reference data. Contract dollars assume 10,000 per unit and pounds add 160. Check PVTS/PVSB/PVCO against PTSA/PSBO/PCON before changing them. Distinguish PSKI skin on PLAY from the PSKI table. PFEx and PSXP need PC asset validation. Grass and turf equipment have independent fields.

[FootballIdiot's older PC template work](https://www.footballidiot.com/forum/viewtopic.php?t=24444) suggested checking the sixth member. See [Audit.md](Audit.md) for revised meanings, hypotheses and disputed equipment labels. No runtime loading order, editing or gameplay tests yet.

## Rebuild from Rosters

Python 3.14 standard library and Node for the viewer logic smoke test. Supply your own stock files under ../Borderless Window/Game/data0 and installed comparison under ../../Madden NFL 2005/data0. SHA-256 pins are in extract.py. The DB reader checks directory, header and payload CRCs. Rebuilding replaces generated outputs only.

~~~powershell
git clone https://github.com/procwin/madden-db-tools "Working Data/ref"
git -C "Working Data/ref" checkout 7c036cbc043627291dd61e1b3bb565b394916d32
git clone https://github.com/keylimesoda/MaddenAmp "Working Data/amp"
git -C "Working Data/amp" checkout f10982720d17b934ec8cd7d3a4dee5e01f6f1acb
python extract.py
node test.cjs
~~~

The reference repositories are read as data only. Keep both local with their original licenses. audit.py reads the C# declarations without building or running the editor.

The viewer test uses a minimal DOM stub. It checks counts, player search, detail rendering, signed yardage and a season example. Open Atlas.html locally in a browser for visual review.

## Madden 27 source snapshot

Run `python intake27.py` here after generating the stock atlas and placing the supplied ROSTER-Official in Rosters/Working Data/M27. The reader pins SHA-256 74156b370de1dd7f421747b015b8a5fd93cf71906b15c0d09bbcd9ebef930264. Header identifies Madden-27-RL5-9280390. Currency and provenance beyond the supplied file are unverified. Keep the input and exports local.

The reader follows the packed tag and modified integer conventions described in [FMTDev's TDB2 parser](https://github.com/FMTDev/FMT.Madden26Plugin/blob/main/Source/Windows/m27converter/streams/TDB2/TDB2Parser.js). It is specific to this FBCHUNKS layout. It reads the zlib stream at byte 74 and checks exact consumption of each gzip appearance payload and all seven top-level tables. No write-back support.

* [Player list](../../../Rosters/Working%20Data/M27/players.csv) includes raw PLAY columns. Empty cells indicate omitted fields. PositionCode treats omitted PPOS as probable QB code 0 for browsing only. Raw PPOS stays blank. Code 21 appears to represent long snappers.
* [Team counts](../../../Rosters/Working%20Data/M27/team_counts.csv) include 1,964 players assigned to teams plus 1,184 free agents. The 05 stock NFL/FA pool has 2,009 rows. That is a baseline count, not an established hard limit.
* [Code comparison](../../../Rosters/Working%20Data/M27/PLAY_comparison.csv) compares PLAY only. There are 51 shared codes, 55 source-only and 64 target-only. Same code does not guarantee equivalent meaning or units. Check PLCT for contract details and [equipment](../../../Rosters/Working%20Data/M27/equipment.csv) for named items. Loadout is the zero-based array index. appearance.json preserves nested decoded data.
* PGID links all players to matching appearance CNID values. DCHT, INJY, PLCT and PRSN have no orphan player keys. No dedicated 05-style career or season stat tables were found. No player selection, conversion, asset replacement or game installation has been performed.

## 2026 roster size target

Run `python capacity.py` after intake. [Candidate pool](../../../Rosters/Working%20Data/M27/candidate_pool.csv) excludes [41 long snappers](../../../Rosters/Working%20Data/M27/excluded_long_snappers.csv) with source PLAY.PPOS 21 before ranking (one per club and nine free agents). The 2,232 candidates include 1,932 team players plus [300 free agents](../../../Rosters/Working%20Data/M27/top300.csv) by descending source POVR, then ascending PGID. The 69 OVR tie takes 46 of 63. One selected free agent has INIR set. [Team fit](../../../Rosters/Working%20Data/M27/capacity.csv) compares against zero-based template member 2. IR means an INJY row with INIR=1 linked by PGID.

The filtered roster contains 1,657 non-IR team players and 275 on IR. Arizona needs 67 total slots and 15 injury slots. 29 clubs exceed 55 total and 18 exceed eight IR rows. Patch 6 template member 2 has 55 PLAY and 8 INJY slots. Member 1 has 110 and 16. These counts suggest one-team and two-team layouts. They do not prove runtime enforcement or loading order. Member 5 has 16,756 PLAY slots and 11,571 used. Replacing the 2,009 NFL/FA records yields 11,794 rows. DB_TEAMS team records are tightly sized, including only 281 free agent rows. Rebuild affected members if used. Verify exhibition loading, franchise cutdowns, signings, IR and save/reload before selecting a runtime cap.

## Player ratings

**December 19 native research update:** [Importance, stamina, injury and toughness](Durability/README.md) supersedes the earlier depth-rank approximation for club PIMP and the distribution-only durability experiments below. Stock `70AE00` uses team/position-group Overall means and fixed position weights, with no depth-rank input. It matches 1,724/1,728 original club players and all 101,301 regular-season-opening club observations in the two 30-year careers. FA values ordinarily persist outside club membership. PSTA/PINJ share a quick-simulation injury gate with 1:3 weights, STA directly controls played-game fatigue and recovery, and TGH controls short-term injury recovery and injury-conditioned working rating penalties. Opening roster conversion proposal: derive club IMP after final Overall/affiliation/position, preserve known FA values and retain direct modern durability pending outcome calibration. [Dry-run CSV](Durability/Research%20Data/conversion_dry_run.csv), [evidence matrix](Durability/evidence_matrix.csv) and [raw checkpoint inventory](Durability/checkpoint_inventory.csv). This is research only. The following paragraphs document the original conversion and prior experiments.

Run `python ratings.py` after capacity.py, then `python -m unittest test_ratings`. [Madden 05 ratings](../../../Rosters/Working%20Data/M27/ratings05.csv) contains source identifiers and 22 ratings. Copy 18 like-named ratings, rename PBKT to PBTK and round the equally weighted mean of PTAS, PTAM and PTAD to the nearest integer for PTHA at every position. Ignore other modern ratings. The earlier candidate selection still uses the source overall for free-agent ranking.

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

Run `python -m unittest test_distribution` after generating ratings05.csv. This rebuilds separate trial files. [Distribution report](../../../Rosters/Working%20Data/M27/distribution_trials.csv) compares the original 05 roster, selected Madden 27 source players, unadjusted 05 conversion and four 05 trials. For each rating it lists percentiles, counts and percentages at 90+, 95+, 98+ and 99 by position and league-wide. The distribution report covers team players only. Fit curves on team players and apply them to free agents too, except for the separate Injury pools below.

[Player comparison](../../../Rosters/Working%20Data/M27/ratings_comparison.csv) shows all 22 fields side by side for 2,232 candidates. M27_source is the supplied rating, including native POVR, PIMP and legacy PTHA (PBKT displayed under PBTK for comparison). M05_unadjusted is ratings05.csv with averaged throw accuracy and legacy Overall and Importance estimates. M05_selective is trial_selective.csv after adjustments and recomputation. Both conversions use the same player pool.

Selective Injury (PINJ) replaces the previous 95% blend. Match the entire stock PC distribution separately for team players (1,728 to 1,932) and free agents (281 to 300), including kickers and punters. Assign the stock quantile at each modern rank midpoint. Ties in source Injury are split by SHA-256 of the decimal source ID for reproducibility, without implying a medical difference. No ten-point cap or rare-99 exception for this field. The lower tail can move from 74 to 14. Review injury frequency and duration in gameplay and simulation separately before finalizing. The benchmark Overall formula omits PINJ.

The [selective trial](../../../Rosters/Working%20Data/M27/trial_selective.csv) keeps original source IDs and adds numeric position for review. For each input, locate its midpoint percentile among modern peers and blend toward the matching legacy percentile. Preserve ties within the same curve. League-wide weights are 90% for awareness, 60% for stamina and toughness. Other attributes use position groups, pooling paired ends, tackles, interior offensive linemen and outside linebackers. For DE, DT and TE, blend 90% for athletic ratings and 95% for others. Elsewhere use 30% and 50%. Preserve rare source 99s when at most 0.5% of peers share them. Limit changes outside Injury to ten points in the selective trial. Except for selective Injury, leave kickers, punters, kick power, kick accuracy, kick return, throw power and throw accuracy alone in all trials. Recalculate Overall and Importance after blending. No Overall targets.

Light, balanced and strong are comparison runs with 40/70/90% blends, multiplied by 0.65 for athletic attributes, without the selective trial's ten-point bound or rare-99 rule. Coefficients are exploratory. Rounding and preserving ties can leave gaps in the upper tail. Review gameplay and remaining high Overall concentrations before adopting a profile. The raw conversion remains authoritative.

## Full Overall distribution match

Run `python -m unittest test_ratings test_distribution test_match_overall` from Rosters after generating ratings05.csv. [Interactive comparison](../../../Rosters/Working%20Data/M27/overall_curve.html) · [Exact counts](../../../Rosters/Working%20Data/M27/overall_curve.csv) · [Matched ratings](../../../Rosters/Working%20Data/M27/ratings05_matched.csv) · [Player comparisons](../../../Rosters/Working%20Data/M27/matched_comparison.csv).

M05 matched starts from M05 selective. Reference pools are stock Patch 6 teams and free agents excluding historical teams. Scale each exact stock Overall count by the ratio of new to stock players in that pool. Round to whole players and allocate remainders to minimize relative error for individual and combined pools. Check all 100 scores, including empty ones. The combined comparison uses the combined pool ratio. The candidate list is fixed before any adjustments.

Keep K/P unchanged, reserve their slots, and rank other players by the unrounded positional score. Assign scores within reach of a ten-point change per contributing attribute from **selective** (in addition to earlier adjustments). Resolve assignment conflicts by reachable score bounds. Prefer preserving order when feasible. Move contributors one point at a time using their Overall weights and a penalty for large changes. Protect speed and awareness with additional cost. Keep non-QB awareness at 90+ unchanged and avoid promoting it across 90. Preserve throw power, throw accuracy, Injury, kick return and kicking ratings. Recompute Overall and Importance. This matches the whole league, not individual position distributions.

All 51 occupied combined scores fall within 10% of the stock share. Teams alone have eight small-count exceptions at 48, 50–55 and 99, all the nearest integer possible. The four 99s are all K/P because those ratings were preserved. Top non-specialists reach 98. This is a separate preview for review before game integration. The selected free agents are redistributed to match the stock free-agent pool, which can lower their ratings substantially.

## Long-term franchise comparison

The retired comparison used six scratch snapshots listed in [snapshots.csv](../../../Rosters/Working%20Data/Franchise/snapshots.csv); see the retained [offline comparison](../../../Rosters/Working%20Data/Franchise/index.html). Keep generated data and saves local. SEYR starts at 0. StressTest is SEYR 12, SEWT 25, SEWN 0 (season 13, regular Week 1). StressTestTime is SEYR 6, SEWT 0, SEWN 0 (season 7 preseason). The Fresh2026 schedule experiments use legacy rosters. The matched 2026 data is an unsimulated projection. Saves may be from separate runs and do not constitute a controlled longitudinal experiment.

Count franchise team IDs 0–31, including the relocated club, and include injured reserve. StressTest also holds 489 free agents and 1,524 records at TGID 1014, excluded from team counts. The cohort export includes separate non-IR and free-agent rows. Original players match stock on POID and both names. Treat unmatched players as likely later entrants. Tracking across seasons 7 and 13 also checks six years of aging and pro experience. Only continuing team players enter that comparison, so selection favors survivors. The experience export interprets omitted Madden 27 PYRP as zero. Its rookie row overlaps the 0–2 group.

Stock Week 1 has 221/1,749 team players at 90+ versus 123/1,626 in season 13. Season 7 has 342/1,663, including 328 original players. By season 13 only 201 originals remain on teams. Among the 1,425 later entrants, 65 are 90+ and six are 95+. Of 459 later entrants observed on teams in both StressTest snapshots, 14 reached 90+ at the earlier observation and 51 at the later one. Development happens among survivors. Investigate incoming draft attributes, progression and attrition separately. Do not assume starting ratings alone can stabilize a franchise.

For a controlled comparison, use stock and converted Week 1 snapshots with identical franchise options and multiple independent runs. Track exact rating shares by position and experience, generated rookie ratings before progression, cuts and retirements. Compare season 1, 3, 7 and 13 in the same phase before tuning. No changes to roster outputs or game files are made by this analysis.

## Player bio conversion

Run `python bio.py` after capacity.py. [Bio export](../../../Rosters/Working%20Data/M27/bio05.csv) contains age, years pro, height, weight, jersey number, years with team, handedness and draft round/pick. Omitted numeric fields use zero. Height is PLAY.PHGT in inches and weight is appearance WLBS minus 160 in the legacy field. Prefer PLAY height for Harrison Wallace III (72 versus the appearance record's 42). Three 160-pound source defaults are flagged. Convert undrafted 63/511 to legacy 15/63 per the field guide. Forty names need review before writing NUL-terminated legacy fields. College, audio, identity and team IDs require separate lookup or assignment. Career stats are deferred.

### December roster depth pass

The retired 2026 roster balance pass used the exact pre-balance archives. Madden's in-game 44-player requirements
use combined T, G, DE and OLB groups; no FB minimum. The pass also gives every
team 2+ LOLB and 2+ ROLB, retains one K and P and caps rosters at 55. It protects
three QBs wherever already present when cutting for room. Role-based DE moves
are tied to team position reports (links in the receipt). Existing attribute
values do not change; only overall and importance are recalculated for a
position change. The cap55 receipts confirm returning players' original clubs.

The candidate receipt and CSVs for players, transactions and positional counts
are in `Rosters/Working Data/History/2026-12-15/RosterBalance-Dec15/Candidate`. The previous
canonical pair and roster are kept next to the candidate for rollback. The
stage command expects the previous-hash archives and matching Current snapshot,
refuses a dirty snapshot, and writes only to its supplied output directory.
Only two installed database archives were replaced; the installer, DLL, draft
generation and saved franchises were not changed. Gameplay/rollover verification
requires a new franchise created from the default roster.

## Opening roster calibration test (19 December 2026)

Use the reproducible [Refined converter](Calibration/Refined/README.md) and [Initial FA](Calibration/Refined/InitialFA/README.md) calculation from the frozen original Madden 27 RL5 data. The converter first adjusts cross-generation movement scales, preserves protected traits, applies evidence-supported skill corrections and bounded positional OVR fitting; it never uses the edited roster as its ratings input. Opening FA aging/inactivity eligibility uses the final opening affiliation, not historical source status. The initial research scenario had 267 source/destination affiliation mismatches, so this eligibility correction matters (13 club players had been penalized; 220 destination FAs had been excluded). Verified deterministic and same source rank inputs; another commercial source edition not yet verified.

At this historical checkpoint the candidate was tested only on desktop. Its local verification receipts are in Rosters/Working Data/Calibration-Opening-Trial. Readback verified exactly 2,381 identities, each in two copies (34 PLAY tables), 92,932 changed cells across both copies, no unrelated changes, and all cached POVR values match the project estimator. No salary, contract, tendency, depth chart, or other table changes. Native in-game recalculation pending. Club mean 76.50 and FA mean 66.63. 114 club players at 90+, 34 at 95+, 5 at 99, six 90+ QBs. 94 of 622 opening FAs had their projected OVR reduced; zero 85+ FAs.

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

Installed the capacity-safe Corey Thornton (CB, PGID 16058) FA-to-Tennessee transaction, using the [official November 25 signing](https://www.tennesseetitans.com/news/titans-sign-cb-corey-thornton-off-carolina-s-practice-squad) and [contract schedule](https://overthecap.com/salary-cap/tennessee-titans): two years, $2.125M, no signing bonus; encoded $2.13M due to $10k granularity. Opening no-bonus deal proxy $1.07M/$1.06M, actual published bases $1.005M/$1.120M. Updated only native player affiliation/contract, applicable FA depth record, and Tennessee TMSA cache $219.16M to $220.23M; rerun converter using corrected affiliation yielded OVR 61 unchanged. All other 2,380 player ratings and raw PLAY rows preserved, both archives read back, no depth chart or other rule changes. See Rosters/Working Data/Calibration-Opening-Trial/TEN-Thornton/receipt.json. Full roster/contract reconciliation is a separate capacity-constrained review, not necessary to start the rating/salary validation.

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

372 cell deltas in both physical copies combined, 25 affected club members plus main template. Exact readback verified all 57 player target OVR and attributes; paired archives match across 2,381 club/FA identities. All unapproved player fields, depth charts, non-PLAY tables, salaries and gameplay runtime preserved. Historical verification receipt: Rosters/Working Data/Calibration-Opening-Trial/PFF-Polish. The result is included in built 1.2.6.0, not the older 1.2.5.0 installer. Start a fresh franchise for in-game confirmation; prior saves remain unchanged. Draft class generation and entering talent distribution are the next research task; progression is intentionally deferred.

## Opening payroll and stored-rating canaries

Historical (not the current stage). The opening payroll repair changed only
TEAM.TMSA and table checksums, preserving the cap and penalties. The fresh
franchise PCSA charges are in $10,000 units; match Tennessee and Houston by
abbreviation when franchise team IDs differ from roster IDs. In the Salary2
release test, subtracting 6,005 units from Baltimore's inherited 5,565 wrapped its
19-bit field. The corrected offline replay goes 35,089 to 29,084 with 2,900 in
next year's penalties; Tennessee's CPU signing moves 21,916 to 22,223. Exact
32-club totals and receipt remain under Rosters/Working Data/PayrollCandidate-2026.

In an earlier 2,332-player conversion snapshot (32 teams, 572 free agents),
the estimator reproduced its own initialized stored OVRs. This is not an
independent stock-fit result. Affected depth slots were reranked while ties and
cross-position backups kept their order; long snapper and third-down back were
reviewed separately.
