# Importance, stamina, injury and toughness in Madden NFL 2005 PC

December 19, 2026  |  Stock Patch 6 reverse engineering, historical franchise validation and conversion proposal.

## Decisions for review

| Field | Established function | Proposed opening conversion | Confidence in conversion |
| --- | --- | --- | --- |
| PIMP | Recomputed team-relative value and franchise selection priority | Derive club values with the recovered native formula after final position, affiliation and Overall. Preserve existing unsigned veterans' value or a validated last-club value. | High for clubs, unresolved for newly imported unsigned veterans |
| PSTA | Played-game fatigue accumulation/recovery and quick-sim injury resistance | Direct modern PSTA | Moderate. Native response verified, absolute modern scale still uncalibrated. |
| PINJ | Injury occurrence in played games and quick sims. Also a persistent injury/age progression field. | Provisional 79.5 starter center, retaining source ordering and a bounded NFL injury-history adjustment when evidence supports it | Native response verified. The modern scale and live injury/availability outcomes are not yet validated. |
| PTGH | Short-term recovery and performance under existing injury | Direct modern PTGH | Moderate. No validated modern-to-old severity or recovery calibration. |

The native IMP calculation reproduced 1,724 of 1,728 stock club values and **all 101,301 regular-season-opening club observations** across the two historical careers. The older depth-rank regression is superseded for affiliated players. In the installed opening roster, 1,681 of 1,760 club values would change under the native replay. The 621 FA values and all 7,143 durability values are held in the dry run. Median and nonlinear durability shifts were evaluated as diagnostics, with no evidence-based injury/endurance target to justify adopting them.

**Approved PIMP implementation:** The opening roster now uses the native club calculator in the desktop test build and the next installer stage. All 1,760 club values were verified (1,681 changed); all 621 free-agent values are unchanged. Binary readback compared the full previous and current archives: only PIMP bits changed across the club and template mirrors, preserving other ratings, contracts, history and finance. The existing runtime and saves were not changed; no fresh franchise or controlled sim was run for this implementation. The [historical dry-run CSV](Research%20Data/conversion_dry_run.csv) records the pre-change comparison, not current asset state.

**Approved PINJ pilot implemented and staged:** the 643 on-club native natural-position depth-zero starters move from 89.137 to 79.507 mean PINJ; all 2,381 opening players move from 88.149 to 78.577 (range 63-91). Each prior was independently matched to the original Madden 27 rating. The history proxy has 1,133 established and 541 limited cases; 707 have prior-only fallback. Independent import and installer-stage readback verified all 2,381 values and only the PINJ bits changed in each archive mirror. PIMP, OVR, STA, TGH, contracts, history, finance, runtime, bundle and saves were unchanged. This is a provisional opening-roster calibration, not a measured injury-frequency improvement; no controlled sim or installer build was run.

STA/TGH tuning, controlled sims and absolute injury-incidence calibration remain deferred. See the [NFL injury incidence reference](NFL%20Injury%20Reference.md) and [availability reference](NFL%20Availability.md) for independent outcome baselines. The [matched opening starter comparison](Starter%20Availability.md) finds 15.90 games played across 36,055 Madden starter-seasons versus 14.66 in 1,833 NFL snap-leader seasons; adjusted INJ and STA dose responses alone cannot explain the entire gap.

[Evidence matrix](evidence_matrix.csv)  |  [Native tag and SQL references](native_refs.csv)  |  [Schema](native_schema.csv)  |  [IMP weight table](importance_weights.csv)  |  [Offline x86 tests](offline_tests.csv)  |  [Stock/current distributions](distribution.csv)  |  [Player-season observations](Research%20Data/player_seasons.csv)  |  [All checkpoints](Research%20Data/checkpoints.csv.gz)  |  [Checkpoint hashes/settings](checkpoint_inventory.csv)  |  [Dry run](Research%20Data/conversion_dry_run.csv)

## 1. Scope and provenance

Read the project guide, [calibration method](../Calibration/Method.md), [refined converter](../Calibration/Refined/README.md), [Overall reference](../Overall%20Formula.md), `Rosters/derived.py`, `ratings.py`, `current_roster.py`, progression [Native.md](../../../../Franchise/Player%20Progression/Native%20Research/Native.md), [roster research](../Research%20Notes.md), [negotiations](../../Budgets/Negotiations.md), depth-chart research, finance audit and existing simulation research. The latter supplies leads and comparisons. The primary results here follow stock instruction and data reads, independently sliced from the pinned capture. For VA (virtual address) subtract `0x400000` to obtain the executable RVA. For clarity tables list both. Captured loaded text is required for these instructions. Direct disk byte searches alone miss game paths.

| Input | SHA-256 |
| --- | --- |
| Stock Patch 6 `Borderless Window/Game/mainapp.exe` | `d809321038aefa0e0ceba439475820293f5dc17a5096a52d4f0e5dd4f133cfeb` |
| Current `MaddenNext27/mainapp.exe` | same byte-for-byte SHA-256 |
| Archived `kickoff-before.text.bin` | `71629155da1f3f07d1f9d0698216883abcb178c61fa063d21dc652f4e7d8e208` |
| Archived `kickoff-before.data.bin` | `a917a8b1979431f3628e67e6eac3334745d8eb61efc42c4a0c3f03519fee81e9` |
| Stock DB_TEMPLATES.dat | `14506eb0c7d200a49bfbed9e773a63e31f0fac72a9fd2b6ba2fc5214ee63c2ae` |
| Current installed DB_TEMPLATES.dat | `82f2cbaac9396840235ade0b3dd6257eac9433f5771ebffd8241478efad99653` |
| Current installed MaddenMods.dll | `429d7fb0bf3cfa9f62dc5215fc419e5392d4ac41ff2268d35f17b2c77c96c2d9` |

The existing progression reader independently verifies the three code/image pins before allowing any disassembly. The executable hash is unchanged in the test install. DLL hooks may change in-memory behavior, so stock code is the reference for this investigation. No live module capture was taken. Stock template member 5 yields 1,728 club and 281 FA records. Current member 5 yields 1,760 club and 621 FA records, with 2,381 one-to-one source ID mappings. For stock/current opening exports teams use 1-32 and FA 1009. Franchise careers use clubs 0-31. Raw save IDs 1010/1011 occur for Pro Bowl participants and 1014 for retired players. Status is preserved in the observation file. The run extraction validates headers, directory and each accessed table CRC, including active allocation chains.

Current Gameplay/Franchise runtime source inspection finds PSTA and PTGH in `Franchise/Edit Player/Source/MappedEdits.h`, where UI edits map native field tags and enforce 0-99. The finance guard contains the distinct `PSTA` table. No direct patch reference to the recovered IMP, quick-sim injury, played stamina or toughness entry RVAs appears in the searched runtime sources. This is a source-level comparison only. Generic roster/depth changes, native calls and indirect runtime hooks can influence the inputs. Historical custom builds and the current installed DLL are separate from the captured stock instructions.

All four PLAY fields occupy seven unsigned bits in the stock member-5 record: PSTA bit 275, PTGH bit 363, PINJ bit 415, PIMP bit 563. Seven bits can encode 0-127. The standard calculator limits IMP to 99, though the trade path can write up to 126. Ordinary base traits use 0-99; no permission to experiment above that range. These are integer attributes, never percentages of actual game injury incidence. The distinct database table named `PSTA` produces spurious reversed tag `ATSP` hits in SQL. The reference index flags its five query families as unrelated to the rating.

### Native field transfer and display

The game uses a generic four-byte tag switch (`452E70` setter on a temporary vector, `453010` getter), accepting 22 slots. `453690` builds a working value and `453700` calls the morale modifier only for indices 0-16. `559110` callers with PSTA/PINJ immediates at `55929D`, `5592A7`, `559751`, `55975B`, `55958A`, `55984F`, `55993E`, `559A34`, `559B2F`, `559C26` fetch player summary ratings and then pass them to formatting/display routines. Query `832138` at `629A06` exports player/team data and `83D598` at `657313/657422` fetches a broad player vector for UI. Generic fetch/update at `7096FE`, `70A241`, `70A365` can move all four values together. These paths establish field availability, several display surfaces and generic writing capability. A tag-list hit alone gives no evidence of a numeric effect. Direct array references, raw code tags, full printable SQL, and candidate instruction references are retained in [native_refs.csv](native_refs.csv). Indirect pointer dispatch and table descriptor indexing can evade literal search, so the index is not a proof of exhaustive coverage.

## 2. Importance (PIMP)

### Actual stock calculation

The calculator at VA `70AE00` (RVA `30AE00`) accepts a cursor and table name. Caller `6E9350` constructs its cursor with query `84AE80`, `select * from PLAY where TGID = ?`. The first pass at `70AEAD` fetches POVR and PPOS (`8599D0`). PPOS is grouped by `71DA60` using the table at `8D69B0`, stride 40 bytes. Accumulate unsigned sum and count in each group, and floor the mean of the full cursor population. For a room with one player, use 25% of that player's rating instead of the room mean. `70AE1B` calls `71DB80` to fetch the positional byte weight at `8D6D04` (stride 40), multiplies by 125 and truncates by 100. The second pass `70AFB1` uses query `859988` to fetch PGID, POVR, PPOS. The write at `70B03A` passes query `859958` to `6B5EB0`, updating PIMP by PGID in the selected table.

```python
# All OVRs are finalized integers for the team cursor. No depth input.
team_mean = sum(p.ovr for p in team) // len(team)
for p in team:
    g = group[p.position]
    room = [q.ovr for q in team if group[q.position] == g]
    w = (125 * native_weight[g]) // 100
    if len(room) == 1:
        base = p.ovr + p.ovr // 4 + 50 - team_mean
    else:
        base = 2 * p.ovr + 50 - sum(room) // len(room) - team_mean
    p.imp = max(0, min(99, trunc_toward_zero(base * w / 100)))
```

| Group | Positions | Raw weight | Effective integer w |
| ---: | --- | ---: | ---: |
| 0 | QB | 100 | 125 |
| 1 | HB | 96 | 120 |
| 2 | FB | 75 | 93 |
| 3 | WR | 90 | 112 |
| 4 | TE | 75 | 93 |
| 5 | LT, RT | 88 | 110 |
| 6 | LG, RG | 84 | 105 |
| 7 | C | 78 | 97 |
| 8 | LE, RE | 92 | 115 |
| 9 | DT | 92 | 115 |
| 10 | LOLB, ROLB | 86 | 107 |
| 11 | MLB | 86 | 107 |
| 12 | CB | 90 | 112 |
| 13 | FS | 86 | 107 |
| 14 | SS | 86 | 107 |
| 15 | K | 60 | 75 |
| 16 | P | 50 | 62 |

Example at team mean 76: QB 90 with other QB 70 gets room mean 80, base 74 and IMP 92. QB 70 gets base 34 and IMP 42. Swap their depth positions and both scores stay the same. Sole K with OVR 85 gets `floor(0.75  x  (85 + floor(85/4) + 50 - 76)) = 60`. Increasing another player's OVR may lower this player's importance even without changing his attributes. This models replaceability relative to surrounding players, including all eligible roster players and paired left/right positions. There is no direct depth rank, experience, age, salary, morale, performance, contract, role or injury term. Changes to OVR or team membership can convey such inputs indirectly. The function itself reads stored OVR, not the individual trait vector. The three other ratings have no direct term in native Overall at `70A750`, as validated in the progression [formula replay](../../../../Franchise/Player%20Progression/Native%20Research/Native.md).

Offline x86 validation in `verify_arithmetic.py` executes the captured routine with controlled cursor rows and a mock SQL service. Sixty synthetic rosters, 1,830 computed values, zero discrepancies. The stock archive validation then uses the actual raw stored OVRs. Club accuracy 1,724/1,728 (99.77%), MAE .0052, max 3. Four Indianapolis DEs differ by 2-3: Robert Mathis 66 vs 64, Raheem Brock 57 vs 55, Dwight Freeney 89 vs 87, Brad Scioli 69 vs 66. Their common-room residual is consistent with older OVR/membership context, but the actual historical authoring event is unknown. The older regression matched only 144/2,009 overall with MAE 4.87 and max 34. The new all-player MAE 1.835 includes incorrectly applying a club cursor formula to 281 stock FAs. Keep the FA diagnostic separate, where it matches 6/281 with MAE 13.089 and max 31. No player-specific adjustments are needed.

### Timing and franchise use

`6E9350` callers `70059A`, `700768`, `70124A`, `70231F`, `703DF3` invoke team-cursor recalculation. Contract/management paths at `734CA5`, `74E569`, `74EFE6` also call `70AE00` over a supplied selection following `7090D0`, before scanning by importance. The exact call sequence for every menu action has not been dynamically observed. Historical career evidence is conclusive for several checkpoints (see section 5). Re-sign/free-agent negotiations and team transactions have native opportunities to refresh, rather than relying only on season rollover. The game can preserve stale values through a season while OVR changes. Direct depth changes by themselves cannot change this calculator's input. A concurrent team/room OVR change can, even if the affected player's OVR does not change.

| VA | RVA | Code effect |
| --- | --- | --- |
| 723E34 | 323E34 | Cursor filters PLAY by TGID, PYWT and minimum Overall, orders by PIMP descending. |
| 7241B5 | 3241B5 | Cursor filters team, either of two positions, PICN flag, orders by PIMP descending. |
| 734D01 / 734E0E | 334D01 / 334E0E | Selects expiring/flagged contracts, orders PFHO descending, PCON ascending, PIMP descending, then reads PIMP among contract inputs. Downstream `733360`, `732F30` and subsequent management operations select candidate actions. |
| 74E5C5 / 74F042 | 34E5C5 / 34F042 | Contract cursor filters PYRP, PCON, PCYL and orders by PIMP descending. `74E60A` / `74F088` fetch fields for downstream candidate handling. |
| 73913D / 73957D / 73965B / 739E0A | 33913D / 33957D / 33965B / 339E0A | Trade-related selection and working importance reweighting, followed by TGID update and valuation. |

The trade function `738E30` reads selected players' stored IMP and OVR, obtains position-context grades via `703500`, and sorts arrays by a grade. In one conditional branch it writes `min(126, floor((115 * oldIMP + 50)/100))` (`73954E-739583`). In another it begins with `floor(70 * oldIMP/100)` (`7395B3-7395C9`), can restore original IMP based on group/context comparisons, and writes changed values at `739661`. These are temporary/transaction-specific dynamic-table writes, not the standard 0-99 team formula. `739D10` reads the resulting player values, aggregates importance alongside OVR in the negotiation calculation, and has a draft-pick branch. Exact acceptance thresholds, persistence of the working table versus final PLAY and the value of salary or picks under the trade evaluator remain unqualified. This is firm evidence for a trade valuation connection and ordered retention/roster candidate processing, with no verified universal dollar-per-point coefficient. Salary research found residual pay correlation +.03 in signed already-translated contracts within position/OVR. That is consistent with a selection effect and supplies no causal salary equation. A direct IMP effect on morale, fan interest, playing time, statistics or award/progression arithmetic remains unestablished. The quick-sim and played-game loaders copy IMP alongside other traits but neither injury gate nor the fatigue calculation uses it.

**Rookies and FAs.** Native generator INSERT at `76127C` specifies PINJ, PSTA and PTGH and omits PIMP. The descriptor loop `760E92` subtracts 15 from the structure index before the SPAD/SPAS draw. The INSERT fields occupy indexes 60/61/62 (offset F0/F4/F8), giving SPAI 45/46/47 for PINJ/PSTA/PTGH. All use SPAY=0 (position-specific SPAD) and SPAG=15 (signed -1, independent descriptor draws). The distribution draw selects a cumulative weighted band from 1-10000, then an integer from the inclusive band. Some stock weights sum slightly above/below 10,000, and the effective expectation handles the bounded draw and last-row fallback. For group 0 stock expected PINJ/STA/TGH are 66.753/73.682/69.175, for group 1 71.374/84.500/78.071. [All 51 group/field distributions](rookie_generation.csv) retain the exact bands and weights. These are pre-selection entry draws. Club rookies get the team calculator at/after assignment. A newly created unslotted rookie generally starts at zero, with 349 of 373 rookie FA regular-opening observations after 2026 at zero across both runs. Other rookies can have acquired IMP before release. 56,909/56,911 and 54,340/54,343 successive FA-to-FA observations keep IMP exactly despite frequent OVR changes in the first/second run. Club -> FA transitions preserve value frequently within a season (148/161 from Reg -> Post); offseasons can modify it before release. FA -> club signings at BeforeFA -> AfterFA have exact native club PIMP in all 2,934 observations. The stock FA inventory appears to contain inherited previous context, with no single free-agent-pool calculation. A fresh FA rating for a veteran whose old-team context was never translated remains unresolved.

## 3. Stamina and injury resistance

### Quick simulation  -  explicit shared risk gate

The sim player structure is populated lazily by `403E40` (RVA `03E40`), with 22 PLGA field tags at `89AAA0`. The code calls generic DB service `6B7720` at `403EC9`; the loop `403EE0-403F05` stores `trunc(255  x  raw / 99)` as signed 16-bit working ratings at base+0Ah. Field index 18 PINJ is `+2Eh`, index 19 PSTA is `+30h`, index 20 PTGH is `+32h`. `404710` (RVA `04710`) is called from thirteen sim event sites, including `40540F`, `40542A`, `406244`, `4065D5`, `406625`, `40691B`, `40696B`, `406CD9`, `406E96`, `407695`, `409329`, `40A0C3`, `40A46D`. These occur in simulated football-stat routines (e.g. rush/pass/play result codes and game-stat updates), and pass event-specific threshold bytes such as 7, 12, 22 or 32. They are distinct from detailed contact-based played-game logic at `4428E0`.

```python
# Each call is conditional on a simulated event and eligible player.
if rng(256) >= event_threshold:
    return no_injury
I = clamp(trunc(255 * PLGA.PINJ / 99), 0, 255)
S = clamp(trunc(255 * PLGA.PSTA / 99), 0, 255)
resistance = (3*I + S) // 6
if rng(256) < resistance:
    return no_injury
if owner_facility_gate_enabled:
    F = max(60, trunc(0.667*facility_1 + 0.333*facility_2))
    if rng(100) < ((F-60)*25)//39:
        return no_injury
call_injury_handler(player)
```

Trace: `404724` first draw, `40475D`/`404782` scaled PINJ/PSTA, `40479A-4047AD` integer weighted sum and divide by 6, `4047B9` owner/facility flag, `4047CB-404825` facility modifier, `40482F  ->  6F80B0  ->  6F7DC0`. The magic multiply in `403EE9` equals signed division by 99 and `40479F` equals division by 6. All normal input cases and possible nonnegative sum values pass exact arithmetic checks. The facility values reside at team-state offsets `88h` and `8Ch`. `6F80B0` separately fetches owner `OWTS.TFRC, TFKN` and lowers a positive severity class when a draw is below `floor((max(70,F)-70)  x  25/29)`. The structure-to-facility field labels for the **first** gate need a separate initialization trace. The final injury handler adds mode, injuries-enabled (`GOPT.OFIN`), prior injuries, roster and gameplay conditional gates, so the following rates describe a conditional *attempt*, assuming uniformly distributed bounded RNG calls. `698620` obtains a callback random fraction, multiplies by bound, truncates and wraps an upper-edge result to zero. Seed, independence, and per-player number of eligible calls remain unmeasured.

| PINJ | STA=75 | Second draw passes | Injury-handler attempt if event threshold 12, before facilities/other gates |
| ---: | ---: | ---: | ---: |
| 50 | 75 | 62.50% | 2.930% |
| 75 | 75 | 50.00% | 2.344% |
| 90 | 75 | 42.58% | 1.996% |
| 99 | 75 | 37.89% | 1.776% |

The exact cells and additional event thresholds are in [quick_sim_cases.csv](quick_sim_cases.csv); these are per eligible event gate probabilities, with no season-level inference. Higher INJ has three times the linear working-scale weight of STA, with stair steps from integer truncation. At both attributes 99 the gate still passes 86/256 = 33.59%; injury immunity does not arise from 99. At both zero the second gate always passes. Equal injury exposure is essential to estimate the rating effect from games. STA is consumed directly by sim through this derived scale, with no evidence this gate uses PTGH, age, depth rank or PIMP. Age changes PINJ/STA between seasons, and role changes how often a player enters these event paths. The complete simulation workload/event selection and any other stamina-driven sim substitution are unresolved. A whole-season observation cannot identify game-event frequency.

### Played-game stamina  -  accumulation, recovery and performance

Played-game player working ratings start at `+B8Ch`, baseline copy at `+BB8h`, populated at `465B15  ->  453540` and refreshed at `465B21  ->  453410`. The generic query `80EB20` fetches every rating in reordered tag fields and the x86 loop scales to 0-255. Working INJ is +BB0h, STA +BB2h and TGH +BB4h. `43A270` (RVA `3A270`) is called by at least 18 player/event routines, reads STA at `43A2AE`, and accesses the fatigue record by PGID via `4399C0`. It stores working STA in fatigue-record +0Eh for recovery. Let s be effective stamina /255, d the indexed event base coefficient from `898DCC`, and z the option context from `4287A0(1)`.

```python
increment = d * (1 + 0.5*(1-s)) * (1 + (1-z/900)/3)
increment = opponent_context_and_facility_adjustment(increment)
A = min(1, A + increment)
B = min(1, B + min(1, 3*increment))  # separate state, see 43A3B1
```

The adjustment at `43D4E0` uses an opponent-side context factor `.75`, `1.07`, another captured float or `1`; `40EF10` adds a context-based effect when available. The exact UI labels for these context variables are not yet determined. The preceding `439390` chooses event-index base values (examples .025, .04, .012, .018, .06, .02, 0, .0001), with event 11 a special conditional branch. For identical inputs, STA=50 on the 0-99 scale incurs an approximately 1.249 x  base fatigue multiplier, STA=75 1.122 x , STA=90 1.047 x , STA=99 1.000 x . In this formula `s = floor(255*STA/99)/255` before other working-vector changes.

Recovery at `439D00  ->  439910` (RVA `39D00  ->  39910`) reads the saved working STA in the fatigue record, applies recovery base r, and uses `R = r  x  (.5 + .5*s)`. The first fatigue accumulator becomes `A  x  (1-R)`, the second `B  x  (1-min(1, 3R))`. The code guards tiny positive floating-point residues. Example for `r=.10`, identical fatigue .6, STA 50  ->  A~.555, STA 99  ->  .54. The second accumulator falls faster. Recovery base/time-event tables `898DFC` and `898E14` include .03/.10/.35/.45/.45/.75 and 0/0/.02/.04/.06/.20. `439D00` also reads the team-level managed fatigue thresholds through `44B700` and clears or sets substitution-related flags when crossing thresholds. `43A0F0  ->  43A16A/43A173` routes working-player updates and requests callback on crossing another fatigue threshold. The specific position eligibility, slider-to-context mapping and full substitutions/carry counts remain open.

`439470` (RVA `39470`) scales affected effective attributes by `1-.30*A`, floored to at least one. `439760` (RVA `39760`) when its fatigue flag is enabled subtracts `trunc(12.75  x  argument)` from a set of working ratings. The affected set includes INJ (`439598`/`4395D2`, `43981E`/`439831`). A later contact uses the reduced working INJ, creating a concrete fatigue-to-injury link in played games. This is a working player vector, absent from the persistent PLAY rating. Fatigue state and all short-term substitution events disappear from the historical checkpoint snapshots.

### Played-game injury

Played contact path `4428E0` (RVA `428E0`)  ->  `442650` eligibility  ->  `4426C0` probability  ->  body grouping `442260` and severity `442310`  ->  `6F7DC0`. Distinct native callsites are `48EB2E`, `4C17FB`, `4C2556`. `442650` gates on an enabled global byte, player/event status byte 2-5 and multiple mode conditions. `442020` uses `255/max(1,effective_INJ)` in the positive-value regime, multiplied by position and team-context factors. For nonpositive working INJ the code uses 255. Position table `441FA0`/`442004`: QB/OL 2.0, HB .25, FB .75, WR/TE/CB/FS/SS 1.5, DL/LB 1.0, K/P 2.5. A selected team flag can multiply by 1.07. This is per eligible contact scaling, not injury-rate comparison between positions, which have very different contact histories. `4426C0` uses this resistance factor as part of a continuous threshold, contact intensity, global option/context, mode coefficient and facility modifier. It clamps threshold to 1 and compares a random fraction, then applies additional conditional gates including `4177A0`, `417760`, and `80E6B0` query. The arithmetic contains constants 246, 40, 1.09, 100621.117 and a squared event input. Their UI units and all mode branches are unverified. No defensible played-game probability for an isolated rating can be given without those inputs. At equal fatigue and positive working INJ, the initial risk multiplier at 50/75/90/99 is about 1.992/1.321/1.104/1.000 before position, context, contact intensity and later branches. Injury slider fields `GOPT.OAIN/OHIN` and the global switch are captured in saves, but the exact mapping from those sliders to the contact threshold remains an open trace item. Age affects the persisted rating through progression and potentially selection; no direct age term is identified in these gates.

### Occurrence, severity, recurrence and durability progression

`6F80B0` picks severity with `6F5B10`, using mode byte `E421A1` and weighted random selection via `E421B0`. Table `8D6558` has weights 0, 6650, 1950, 775, 475, 140 on a 10,000 draw; the residual ten reaches a final class when the six-entry path is permitted. A constrained mode limits selection to class 1. Played events have a different class-selection/adjustment path via `442310`. The injury handler `6F7DC0  ->  6F59A0  ->  6F5F00` chooses injury type conditional on body group and severity, then chooses duration class. Severity classes 0-6 give duration codes 11-19, 20-21, 23, 24-103, 104-253, 254, 255 respectively (ranges use bounded draws). The catalog of 229 verified table records is [injury_types.csv](injury_types.csv). Severity/duration depends on engine mode and type. No direct base PINJ/PSTA term occurs in the quick-sim severity lottery following its occurrence gate. For repeated injury in the same body group, the native handler can update to a larger newly generated duration or raise the old duration to floor(old  x  1.10), with short-duration and terminal-code exceptions. The handler also limits injuries by global counters and eligible roster availability (`6F5900`). This is a distinct recurrence mechanism. The prior injury also affects fatigue and working INJ as above.

Persistent rating changes follow the already decoded progression paths. Weekly/performance packages `769E99`  ->  PWRA can change PSTA through PGSA, but do not directly award PTGH or PINJ. Annual `76BD80  ->  76BE70` uses PYRA indexed by position group, pre-pass Overall tier and effective experience `min(17,max(PYRP,PAGE-24))` after increments. `PSTA <- clamp(trunc(old x PGSM/100),0,99)` and similarly `PINJ <- clamp(trunc(old x PGIN/100),0,99)`. No annual PTGH term. Injury-specific `6F7DC0` reads PLGA.PCPH/PINJ, compares signed PIRA severity penalties via `6F5D10  ->  752AA0` if OPLP=1. A negative new-minus-old delta reduces PLGA.PINJ above 30 with floor 30 (`6F7FFD`), and `778360  ->  6F7160` checks MOPT.OGIO/MOEN and transfers changed PINJ from PLGA to PLAY for IGAM.INJL >=24 (`6F7297`). See the validated progression table documentation for phase and duration indexes. Thus lower initial injury resistance may increase exposure while prior major injury can reduce future resistance. Ordinary severity/duration lottery is separate from this persistent deterioration. The complete runtime ordering across every mode has not been captured.

## 4. Toughness (PTGH)

There are two materially different functions, and a third temporary injury-vector adjustment. Toughness does not enter the confirmed quick-sim initial resistance gate at `404710`.

### Short-term recovery

`6F5B60` (RVA `2F5B60`) receives injury type in EAX, short-duration code in CL and PGID on stack. It checks `8D5A89 + 12 x type` (catalog recoverable flag). For flagged type, `6F5B83` runs query `84D50C`, `select PTGH from PLAY where PGID=?`; it uses raw stored toughness, not PINJ or STA. The maximum reduction is encoded in the math, roughly one or two ticks. For short codes 1-9:

```python
if not recoverable_flag: return 0
t = max(1, 2 * TGH * float32(1/99))
v = (duration_code - 1) - t
return trunc(v) + 1 if v >= 1 else 0
```

This is a discrete return-to-play effect. At TGH 49 the 1-9 code 5 advances to 4, at 50-99 it advances to 3. Code 3 can clear immediately at TGH>=50 when this branch runs. `verify_arithmetic.py` tested 2,700 isolated captured-code cases across all 100 toughness values, all nine short codes and flagged/unflagged injury types, zero mismatches. These are duration-code ticks rather than exact days. The callers `6F79F0  ->  6F7BCF` and `6F8680  ->  6F872D` service game injury state and offseason/season management weekly schedules. `6F5BF0` selects [2,10) for recoverable flagged injuries transitioning from longer states. The `IGAM`/`INJY` update/delete paths at `6F7C13`, `6F8780`, `6F84F0` write duration or return status. Exact number of calls per quarter, weekly transition and return eligibility must be observed before converting these ticks to clock time. Toughness is absent from the demonstrated long-duration decrement logic.

### Playing while hurt

`4423C0  ->  442408  ->  441C00` (RVA `41C00`) visits players with injury state. It gets an injury type and class from `6F6670`, `6F5EE0`, `6F5EF0`. If a selected short/current injury route applies, it uses `0.5 + 0.5  x  injury_factor` instead of the class-based toughness rule. Otherwise `441C9C` reads working toughness (+BB4h), divides by 255 and branches by severity class:

| Severity class | Multiplier for affected ratings |
| --- | --- |
| 0 | `.55 + .30  x  TGHworking/255` |
| 1 | `.35 + .40  x  TGHworking/255` |
| 2+ | `.25` |

The code multiplies affected working skills by the selected factor, truncates and later applies the same factor to working INJ at `441F5E-441F78`. Which skills are affected follows body group (jump table at `441F84`). This creates a conditional toughness-to-reinjury connection through the reduced INJ vector. For class 1, under equal conditions TGH 50 ~.551, 75~.653, 90~.712, 99=.750. For class 0 the corresponding values ~.701/.777/.822/.850. A healthy player's performance does not receive this toughness multiplier. No direct toughness effect on played fatigue accumulation/recovery was identified.

The separate `6F6F60  ->  6F7078  ->  6F6CC0` vector preparation reads PTGH, PINJ, INJT, INJL and the 17 skills and recomputes injury-adjusted OVR at `6F6F39`. For short code 1-9 it uses `0.5 + .5  x  6F5C10(type,code)`, independent of toughness. `6F5C10` computes `h = 1-(code-1)/8`, then `base+(1-base) x h` where the base is .90/.80/.60/.40 by class (default branch handled separately). For ordinary longer compatible class/code combinations, define `t=TGH/99`, `d=duration code`. Class 0 yields `.75 - .2*(d-10)/9 + .2*t`; class 1 yields `.45 - .05*(d-20) + .3*t`; other classes use `.25*(1 + (255-d)/232)`. Constants are stored float32 and native x87 arithmetic truncates the affected working skill and PINJ. The destination is caller-supplied, and the direct callers observed for this routine include player/depth information UI at `644831`, `656F48`. Do not count the output as an independent permanent PLAY rating change or assume every sim performance calculation uses this temporary vector. Future runtime tracing should distinguish UI preview from matchup working data. The played-game injury modifier above is a directly demonstrated performance consumer.

## 5. Two historical 30-season franchise runs

### Verification and scope

| Run | Raw saves | Coverage | Build provenance |
| --- | ---: | --- | --- |
| `Run-20261217-223302-30707` narrow baseline | 159 | Pre, Reg, Post 2026-55, Camp 2027-55 and 10 offseason detail sets | Historical narrow finance storage. Exact binary/config manifest unavailable. |
| `Run-20261218-104021-9377` wide | 155 | Same annual coverage, nine offseason detail sets. Baseline alone has 2050 detail. | Prior receipt pins templates `3ce6b25fdb9379126a6c014723882f562298d21313510d8635a3d13b6c81a48d` and Gameplay.dll `2520c58c5c1d1549137afc821bee529dcdde0b98632ac258010bcc55ff336045`. |

All 314 raw hashes match the earlier audit inventory documented in the Dec. 18 30-year audit. Terminal Post2055 hashes are `2e6a26547e45ab47d773e05477f047e9136e8cb8a3159e08112d7b73bec83b25` baseline and `4efffcce2aadb555c0613d22b66be3115f82bedf81064112d17be072e7619b97` wide. Both start at $301.20M cap and $14M offer maximum, cap grows 8% to $2.806B. All checkpoints have OFIN=1, OFFA=1, OAIN=OHIN=50, OPLP=1 and OGIO=0. The two runs have different game outcomes, transactions and finances. Exact baseline build files are unavailable. The wide build hash comes from the earlier receipt, with the raw save hashes independently verified here. Neither is an experiment on current installed roster calibration. In Reg2026 club averages were OVR 79.17, STA 81.52, PINJ 77.59, TGH 81.27 in both runs. The installed means are OVR roughly 76.5, STA 85.6, PINJ 88.4, TGH 85.3. That difference cannot be attributed to a changed native injury equation.

Saved phase uses SEAI.SEYR/SEWT/SEWN/SEST and MOIN.MCSA. Pre is (9,0,7), Reg (0,0,9), Post (0,22,9), Camp (10,0,5). Post includes the postseason and Pro Bowl. The four offseason phases are RFA, ReSign, BeforeFA, AfterFA. PGID, POID, first/last name, height and college define a conservative within-run matching key. Same-year matches require unchanged age and experience. Annual matches require both to increase by one. No generated identities are linked across careers. Age, experience, position, affiliation, contract terms/pay, OVR, all four ratings, natural-position minimum depth index, and INJY presence/type/code/IR are extracted per checkpoint. PSNG games played/started, opaque sgdp and PSOF/PSDE workload fields are joined by PGID and in-save season, with row counts. Missing stat rows and depth slots remain blank. Season aggregates may include postseason usage. There is no verified snap denominator. Recorded injuries are **point prevalence** and remaining duration codes. A missing INJY row at the checkpoint cannot identify no injury during the entire season. PLGA, IGAM and individual game fatigue state are typically empty at these checkpoints. A given injury could start and resolve between any two of them.

### Exact native IMP reconstruction in careers

| Club checkpoint | Baseline exact / rows | Wide exact / rows |
| --- | ---: | ---: |
| Pre | 48,839 / 50,493 | 49,067 / 50,721 |
| Reg | 50,538 / 50,538 | 50,763 / 50,763 |
| Post | 14,882 / 50,937 | 15,235 / 51,176 |
| Camp | 48,734 / 48,734 | 48,962 / 48,962 |
| RFA, ReSign, BeforeFA, AfterFA combined | 64,233 / 64,233 | 58,030 / 58,030 |

Opening Pre2026 contains legacy values (105/1,759 exact in both). By Reg2026 all 1,760 match. All later preseason club rows match. Post MAE 1.930 and 1.894 shows stale values after in-season progression/usage. Both runs show no rating changes Camp -> Pre for matched club/FA players and exact Pre after year zero. They refresh before the offseason, at all observed management stage boundaries, and by the next Camp and Reg. Depth changes occur while other teammates' OVR and roster context can change. A player's own invariant OVR does not freeze its IMP because the team/room averages belong to the whole group. The native formula and lack of depth input explain these observations. Exact timing of each UI edit is still unobserved. See [checkpoint summary](checkpoint_summary.csv), [within-year/rollover transitions](transitions.csv), [movement summary](movement_summary.csv) and [rookie summary](rookie_summary.csv).

### Durability distributions and survival

![Historical franchise rating means](franchise_rating_trends.svg)

| Reg checkpoint | Baseline STA / INJ / TGH | Wide STA / INJ / TGH |
| --- | --- | --- |
| 2026 | 81.52 / 77.59 / 81.27 | 81.52 / 77.59 / 81.27 |
| 2027 | 80.03 / 76.26 / 81.16 | 80.32 / 76.16 / 80.90 |
| 2035 | 70.45 / 71.60 / 78.15 | 71.07 / 71.85 / 77.97 |
| 2045 | 64.88 / 69.51 / 75.56 | 65.05 / 69.50 / 75.41 |
| 2055 | 64.95 / 69.83 / 75.19 | 65.33 / 69.35 / 76.12 |

For matched active/FA Reg -> Post observations across the 30 years, STA changed 5,693/5,585 times and PINJ 2,704/2,667. PTGH changed zero times in either run. In matched Post -> Camp transitions STA changed 15,002/15,051 times, PINJ 15,061/15,101, PTGH zero. By 2055 there are 4,048/4,038 archived retirements in PLAY plus missing identities not verifiably retired (e.g. deleted/expired records). The extracted age, experience, original versus later identity, depth/role and injury-status cohort tables are [cohorts.csv](cohorts.csv). Generated rookies enter with lower STA mean than the original modern roster. In Camp2027, 226/224 club entrants have average STA 64.40/65.95, PINJ 70.04/68.93, TGH 76.07/74.40. Hence many long-run distribution shifts combine cohort replacement and annual decline. They cannot be used to justify cutting modern initial durability simply to achieve the year-30 distribution. Retired rows, prior injuries and duplicate player seasons are retained in the raw longitudinal evidence. Analyses use within-career identity and report conditional subsets. Changes between annual endpoints mix retirement, progression, new entrants, selection and offseason activity, rather than estimating an isolated biological age effect.

### Observed injuries, games and controlled associations

![Remaining listed injuries by opening rating](injury_prevalence.svg)

For healthy-at-opening, same-team/position matched natural-position first depth slot, observed endpoint injury prevalence by starting INJ:

| PINJ | Narrow injuries / player-seasons | Wide injuries / player-seasons |
| --- | ---: | ---: |
| 0-59 | 219/2,727 (8.03%) | 206/2,680 (7.69%) |
| 60-69 | 229/3,621 (6.32%) | 242/4,140 (5.85%) |
| 70-79 | 307/6,086 (5.04%) | 302/5,908 (5.11%) |
| 80-89 | 231/4,831 (4.78%) | 202/4,669 (4.33%) |
| 90-99 | 31/760 (4.08%) | 37/693 (5.34%) |

These ratios use a comparable opening role and exclude already listed injuries. They are endpoints after playoffs, not cumulative season incidence, and still mix usage within that role. In [injury_bins.csv](injury_bins.csv), each position, cohort, rating range and run has matched observations, explicitly observed games and ordinary remaining INJL codes 24-253. Codes 254/255 and short codes are retained but omitted from the ordinary remaining-duration mean. The display routine `6F5F80` reports ordinary remaining weeks as `floor((code-24)/20)+1`, with special short/terminal labels. These remaining injury codes cannot recover initial severity or full time lost. Actual kickoff/contact counts, missed games attributable to injury versus non-selection, exact recovery ticks and current fatigue are unavailable.

| Healthy at opening, natural first slot, same team/position at Post | Narrow | Wide |
| --- | ---: | ---: |
| No listed injury at Post, known PSNG games | 16,981/17,008 | 17,068/17,101 |
| Mean games for those observations | 16.16 | 16.12 |
| Listed injury at Post, known PSNG games | 1,017/1,017 | 989/989 |
| Mean games for those observations | 11.65 | 11.90 |
| Listed remaining code <24 / 24-253 / 254-255 | 226 / 334 / 457 | 233 / 315 / 441 |
| Mean displayed remaining weeks, ordinary 24-253 only | 3.03 | 3.15 |

[Availability summary](availability_summary.csv) retains the actual denominators. Injured-at-Post players appeared about four fewer games than those without a remaining injury, but the time of injury and replacement selection are confounded. All those endpoint cases have INIR=0. PSNG game/starts aggregates may cover playoffs. There are 6,983/7,115 opening club player-seasons without a current-year PSNG row at Post, and 7,133/7,178 with missing depth at one endpoint. The data retain these as missing. Depth changed for 6,505/6,452 observations with both depths visible, and contract term/remaining years changed for 89/93 in Reg -> Post. The offseason moves, salary fields and player-season records permit role/retention analysis without incorrectly treating absent observations as zero.

To isolate regular-season workload, `regular_workload.py` independently reads active BOFF/BDEF/BOLN/BKIC/BKPR records from all 60 Post saves and verifies exactly 272 completed regular matches per season in SCHD. It captures pass attempts, rush attempts, receptions, tackles, line events, field-goal attempts and punts, plus distinct weeks with an observed stat row. The per-player regular workload export (regenerate with regular_workload.py) preserves absent event families as blank. 85,225 of the 101,301 matched opening player-seasons had an event on their opening team, including 85,155 of 101,101 same-team/position matches. The earlier trait study reported 85,052 event cases on 100,825 matched opening players and used a separate read/matching pipeline. Our allocator-validated extraction and identity criteria are independently defined. We have not reconciled every differing identity. In healthy first-slot players with observed events, mean regular event weeks without/with a remaining Post injury were 15.08/11.16 narrow and 15.05/11.37 wide. This reinforces the availability relationship using regular-only workload. A stat event week is neither a snap count nor proof that the player appeared in every game of that week. [Position and role summary](regular_workload_summary.csv).

The exploratory linear probability model residualizes endpoint presence and opening traits within run/season/position/team cells, adjusts for opening OVR, age, experience, depth, existing injury, awareness, speed, strength, acceleration, agility and all four ratings. In the healthy-opening sample with known depth, N=42,919/43,000. INJ coefficients -0.304/-0.202 percentage points per 10 rating points, STA -0.169/-0.029, TGH +0.260/-0.052. Conditional effect sizes are small and the TGH sign is unstable. The team/group construction of PIMP makes it closely related to OVR and depth, so its regression coefficients are not an economic or injury effect. The starter-only version with season/position fixed effects instead of team cells adjusts the same opening traits except invariant depth and health. Career-identity clustered 95% intervals and coefficients in [starter_sensitivity.csv](starter_sensitivity.csv) are descriptive, not causal estimates.

| Per +10 rating points, predicted % point change in Post injury presence | Narrow first (N=18,025) | Wide first (N=18,090) |
| --- | --- | --- |
| INJ | -0.778 [-1.104, -0.451] | -0.564 [-0.894, -0.234] |
| STA | -0.342 [-0.596, -0.089] | -0.222 [-0.503, +0.059] |
| TGH | +0.054 [-0.298, +0.407] | -0.108 [-0.440, +0.225] |

This direction is compatible with the native quick-sim shared gate and a weak observable TGH effect when most short-term recoveries happen between snapshots. It cannot determine the 3:1 per-event ratio from saves. The same-team and same-position restriction selects retained players. First-slot players have higher opportunity, actual games observed is an outcome, and selecting on games can bias injury estimates. The all-matched and games-observed sensitivity sets, original/later identity strata, age and experience strata retain these limitations. Do not pool the two builds as independent identical experiments or treat missing appearance records as zero. [Association models](association_models.csv) include games, rating changes and injury models. Starter position/team/year cells with one player have no identifying variation and blank coefficients. The separate starter analysis resolves that specific problem with wider cells. The historical evidence corroborates the native direction but supplies no player-specific conversion calibration for injury frequency or recovery.

## 6. Repeatable roster conversion methodology

### Inputs and procedure

1. Use the original modern roster export, verified identity crosswalk, destination position and final affiliation. Validate all rating inputs as integers 0-99. For compatible edition schemas, direct translate PSTA, PINJ and PTGH. Do not substitute a related rating, invent a value for an omitted field, or reuse an already calibrated rating as raw source. Missing inputs require a valid source or explicit missing-result flag. Preserve previous legacy values only as a documented hold when replacing an existing row with missing source.
2. Complete approved underlying trait/Overall conversion. Native `70A750` is now independently reconstructed in progression research. Current installed source uses the project Overall estimator with known small native differences. For the IMP dry run, use the actual final stored POVR. No new Overall calibration is part of this study. Calculate club IMP over final actual membership and natural position group, regardless of depth or playing-time classification. If a depth edit changes no positions, membership or OVR, no IMP rerun is necessary. If depth assignment also changes position or traits, re-evaluate the whole affected group/team after the final change. Native-style math uses integer floor averages, floor weights, truncation toward zero, saturates 0-99. No player-specific constants or lookup from the current output necessary.
3. For FA imports, preserve a validated previous legacy PIMP for an existing unsigned veteran or compute it in a known last translated club snapshot (same complete native cursor, final OVR and group), persist until affiliation refresh. For a brand-new never-affiliated generated-equivalent rookie, native default 0 is supported. If a new unsigned veteran has neither prior value nor a complete last-club context, flag the value as unassigned pending a deliberate native FA initialization/market test. Do not automatically run the club calculator across all FAs or use the modern PIMP code (typically 10 in RL5, with different semantics). This missing veteran case is a real remaining dependency for a fully fresh historical-FA build. The 621 current FAs have preserved legacy values, which are retained here. Do not infer their true last club from a current FA roster row.
4. PSTA and PTGH translate directly. For PINJ, the provisional implementation uses frozen modern source PINJ, shrunk positional starter centers, and bounded exposure-qualified injury-history residuals. Unknown or incomparable history takes the prior-only branch; a missing NFL match does not imply a clean injury history. The [canonical rerate guide](../../../../Rosters/RERATE.md) owns the production intake and conversion steps. `Rosters/injury_calibration.py` is the implementation, and `Rosters/injury_upload_context.py` derives compatible NFL identity and starter context without relying on old Madden IDs. The research baseline and prior outputs are not source traits for a re-import.

### Modern NFL evidence appropriate to each mechanic

The existing career history crosswalk supplies PFR IDs matched by player identity/profile. The three archived regular-season weekly snap datasets (2023-25) supply offense, defense and special-teams snap counts and respective shares. NFL workload is an observed opportunity and role proxy, with no measure of fatigue response after many snaps. The [nflverse snap-count dictionary](https://nflreadr.nflverse.com/articles/dictionary_snap_counts.html) describes these data. In [nfl_workload.csv](nfl_workload.csv) we matched 2,376 identities by PGID, POID and both names with unique PFR ID, of whom 2,007 had at least one positive-snap game. Among 1,412 club players with at least eight observed positive-snap games, within-position Spearman correlation of raw PSTA with mean total observed snaps/game was .75 QB, .52 HB, .65 WR, .70 TE, .57-.67 OL, .35-.42 DE, .39 DT, .69 MLB, .59 CB, .66 FS, .65 SS, -.06 K and .38 P. The backup versus starter selection explains part of those correlations. High workload supports ability to sustain role, but does not measure recovery, endurance independent of role, or whether a player was injured during missing games. No per-player STA adjustment is fit. Use conditional offensive/defensive share, sustained workload over consecutive healthy games, late-game participation if available, and recovery after rest to test future rescaling. Position/special teams exposure must be considered; K/P have very different snap workloads.

For INJ, the relevant real-world metric is verified new contact/game injury episodes per exposure (player snaps, ideally contact opportunities), with prior injury, playing position and age as covariates. Weekly injury reports indicate symptoms or status but multiple reports can describe the same injury. Public snap data omit practice and many training injuries. Games missed must be injury-coded with a verified active-roster schedule and documented cause, not inferred from a missing appearance. [NFL injury-report policy](https://www.nfl.com/news/competition-committee-approves-revisions-to-injury-report-0ap3000000688693) and [nflverse injury-report dictionary](https://nflreadr.nflverse.com/articles/dictionary_injuries.html) identify potential source inputs. No reviewed linked NFL incident/severity sample is available in this task. Do not fit raw games missed to both INJ and PTGH.

For TGH, use verified time-to-return after comparable injury/body region/severity, in-game return following a documented injury, or performance conditional on a comparable active injury state. Real recovery is influenced by intervention, clearance policy and medical factors. Absence duration measures severity and recovery jointly unless the event is classified. "Played through injury" claims require reliable contextual evidence, and elective precaution or a team's replacement availability is not toughness. No valid public player-level toughness outcome calibration is established here. Preserve source rating instead of making injury absence a second incidence penalty.

For IMP, modern OVR (as a contributor to final legacy Overall) and modern position/club assignment are relevant. Multi-year NFL production, snap workload, age and salary may inform the established roster/OVR process. They do not enter recovered native IMP algebra as standalone features. No separate depth, salary, performance or morale score is added.

### Alternative transforms and evidence-based calibration gate

We compared direct mapping with both position-specific median shift and nonlinear median-taper shift across all positions. For trait x and destination-pos stock/modern medians o,m:

* Direct `f(x)=x`.
* Linear shift `f(x)=clip(round(x+o-m),0,99)`.
* Smooth shift `f(x)=clip(round(x+(o-m) exp(-0.5((x-m)/16)^2)),0,99)`.

The two shift families use club medians and apply the learned positional curve to club and FA. Nearest integer ties-to-even describes these Python diagnostic curves. They are not fitted to a gameplay outcome and may flatten elite ranges or lower exceptional attributes. The smooth curve may fail monotonicity for a sufficiently large median gap. Do not adopt it without a monotonicity check and independent outcome validation. The stock distributions are contextual comparisons. A future physically motivated correction can fit the native conditional gate instead of raw quantiles. With per-player exposure and expected injury attempts derivable, fit bounded monotone calibration coefficients on a qualified independent training set with native response constraints and validate on held-out seasons. Use a shrinkage weight `n/(n+k)` for a qualified exposure count or episodes, choosing k by held-out predictive loss and reporting uncertainty. No fitted k or injury-rate coefficient is supported now. Without verified exposures or events, weight zero on any individual NFL adjustment and retain the direct base mapping. Use a separate recovery model for PTGH with injury-type/severity conditional episodes and missing-data censoring. These requirements avoid penalizing low-opportunity or newly entered players.

![Position rating distributions](rating_distributions.svg)

| Club rating or conditional gate | Stock | Installed | Proposed | Diagnostic position median shift | Diagnostic smooth shift |
| --- | ---: | ---: | ---: | ---: | ---: |
| IMP | 55.18 | 58.72 | 55.27 |  -  |  -  |
| STA | 76.74 | 85.58 | 85.58 | 78.24 | 78.45 |
| INJ | 77.25 | 88.44 | 88.44 | 79.53 | 79.69 |
| TGH | 76.74 | 85.26 | 85.26 | 77.86 | 78.26 |
| Mean conditional quick-sim second gate | .48567 | .41464 | .41464 | .47165 | .47051 |

The direct current mix makes the second injury gate about 14.6% less likely to pass than stock at the same uniform distribution of eligible events and same other state. It is also below the historical 2026 clubs' .476. By 2055 their league conditional gate averages .543-.544 because the pool and durability have changed. Actual injury incidence and performance may diverge for differences in player exposure, injury-type distribution, fatigue, management and eligibility. A median shift would raise the conditional gate by about 13.5-13.7% relative to current, alter played-game fatigue and injury modifiers, and change every position's ability to play while injured. That quantifies the mechanic consequence of adjusting distributions without asserting that a stock league incidence is correct for NEXT 27. It also demonstrates why blanket full-distribution matching could be a substantial gameplay change. The proposed direct durability policy retains the currently mapped scale until a target is identified independently.

### Major proposed IMP changes

| Player | Current OVR | Old IMP | Native club IMP |
| --- | ---: | ---: | ---: |
| DJ Herman (FB) | 64 | 19 | 53 |
| Tyler Bass (K) | 85 | 26 | 59 |
| Sam Martin (P) | 78 | 12 | 44 |
| Jake Bobo (WR) | 68 | 60 | 30 |
| Smael Mondon Jr (ROLB) | 69 | 56 | 29 |

Herman and specialists benefit from the singleton rule and team context that the older depth estimator cannot represent. A deep WR or OLB room can lower importance relative to separately ranked talent. These are consequences of the recovered calculator, with no exceptional-player override. The dry run identifies PGID/POID, team/position, actual depth, final OVR, raw source IMP, old/proposed values/deltas for every field and both conditional gate fractions. For FAs it also contains the explicitly rejected all-FA-cursor diagnostic. The internal source identity, position and durability mappings are one-to-one and all 7,143 source durability ratings exactly equal current. The dry run does not write any assets.

## 7. Small controlled validation plan  -  approval required before execution

| Open question | Smallest discriminating experiment and exact outcome |
| --- | --- |
| IMP real-time refresh, transactions and FA init | One isolated franchise clone at Week 1 after opening. For one team's two same-position players set only IMP to swapped 0/99 in an approved disposable fixture while preserving the actual OVR/traits/affiliation. Trace `30AE00` and `30B03A`, depth-only edit, trade preview, cancel, CPU acceptance, release to FA, same-week re-sign, new-team assignment, progression, rollover. Sample before/after each action with all peer OVRs. Any refresh from unchanged cursor must recreate exact formula for both players. A depth-only value change without cursor/OVR change falsifies the sufficiency of that route. New FA whose value changes under an all-FA cursor falsifies the observed preservation hypothesis. Include an unmodified clone and a native generated FA. |
| PIMP retention, trade and contract decisions | Same control/player at IMP 0/99, freeze cap, salary band, morale, team, roster and depth. Trace ordered cursors `334D01`, `34E5C5`, `33913D` plus final pay/acceptance gate. If recalculated before evaluating, capture both actual input and output and compare equivalent manipulated team contexts rather than attributing changes to stale IMP. Distinguish order/eligibility and direct acceptance or offer price. |
| Quick-sim injury frequency | One instrumented matched full-season CPU run pair, control plus randomized balanced treatment by team/position and opening depth, swap assignments in a second common-seed round if natural variation warrants. Arms hold all fields/OVR constant except INJ or STA individually (50/75/90/99, factorial subsets only as needed). Count every event gate input, first and second random values, facility/eligibility state, type and duration, persistence and `PSNG` availability. Compare `0475D` actual branches against exact conditional gate for every draw. A deviation under stock capture falsifies supplied scaling or context assumptions. Production incidence requires exposure denominator and paired replicate uncertainty, not raw injury endpoint counts. |
| Played STA, recovery and substitutions | One focused CPU-played trace on matched same-position controlled athletes STA 50/75/99, equal movement/INJ/TGH, same event and managed fatigue thresholds, rest interval and repeated opportunity. Trace `3A2AE`, `3A36B`, `39910`, `39760` and substitution callbacks. For equal effective input confirm exact accumulation ratio and recovery formula; observe at least one threshold crossing and clearing. Keep injury setting and game length fixed. Test dynamic INJ immediately after fatigue penalty. |
| Played injury probability/slider, age, workload, injury facility | Two identical contact states using controlled seed trace RVAs `426C0`, `42020`, `2F7DC0` and `2F80B0`. Vary INJ only, then slider only, then facility only. Capture event intensity, global threshold, working rating, position code, RNG value, severity and duration code. If INJ changes initial severity distribution conditional on identical occurrence/context, investigate an additional consumer. Change age with all effective ratings fixed to test direct age effect. |
| TGH recovery and injury performance | Matched clone with same injury type/duration and equal base traits, INJ and STA; TGH 49/50/99. Observe shared RNG and calls to `2F5B60` and `41C00` at timed quarter/weekly transitions plus prepared-rating `2F6CC0`. A code-5 flagged short injury must advance 4 vs 3 at the helper; after identical severity-1 injury, affected working skill ratio must follow .35+.4t. A healthy-player direct effect or long-duration decrement differing only by TGH would identify another mechanic. Measure actual later participation rather than assuming a duration code equals days. |

These controlled experiments are deferred; the implemented opening PIMP pass does not run them. Results remain conditional on the captured stock code and the specified tables. This document establishes numeric mechanics and evidence-backed defaults. It leaves exact played injury slider units, full sim event and workload scheduling, all transaction thresholds, full FA veteran initialization, and real-world scale fit open. These are the highest-value remaining questions before tuning any durability distribution or adding a new unsigned-veteran initialization policy.

## Reproduction and file layout

Run from this folder with Python `-B`. `native_evidence.py` reads the pinned image/capture and outputs query/reference, schema and constant CSVs. `verify_arithmetic.py` uses the existing progression-local Unicorn package and isolated memory with mock query/allocation calls. `extract.py` reads and CRC-validates the raw `.fra` files into `Research Data/checkpoints.csv.gz`, with inventory beside this document. `summarize.py roster career` regenerates distribution, stock replay, dry run, longitudinal and model CSVs. `extra_analysis.py` builds transaction and rookie/cohort summaries and conditional gate examples. `starter_sensitivity.py` runs a separate starter sensitivity model and availability summary. `regular_workload.py` extracts regular-only game records from every raw Post save. `nfl_workload.py` joins archived NFL data. `charts.py` renders the three static charts. Raw and player-specific generated data remain under Research Data according to project policy. These research scripts do not write a game or roster archive. The production formula and canonical write workflow are documented in the [roster guide](../../../../Rosters/README.md#opening-roster-importance-pimp). Historical reference sources, original model and converter remain available for traceability.
