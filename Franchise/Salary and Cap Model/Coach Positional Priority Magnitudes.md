# Coach positional priority magnitudes (CPSE.PPIM)

Research only, 2026-12-27. SIM055 test uses all17 positional priorities100 in all active coach sets, no other field/runtime change. This extends the [CPU Signing and Cap Stalls](CPU%20Signing%20and%20Cap%20Stalls.md) evidence. Use audit ROS-01/02, DRF, PRG, RAT, MKT and CAP.

## Two independent native effects

**Ranking arithmetic.** Static inspection of exact stock Patch6 capture via existing Player Progression/Native Research/native.py (verified image and capture hashes). Function7210C0 adds signed CPOM.PRMO by PDRP, coach CDPT, player PTEN and floors at zero. Actual current DB_TEMPLATES member9 CPOM has153 records (17×3×3), signed modifiers only −4..0: ideal tendency0, mismatches at most−4. Function721090 uses 16.16 fixed point multiply, divide100 and half-up rounding; for ordinary nonnegative scores, exactly roundHalfUp(adjustedScore × PPIM/100). No sum-normalization across positions.

| Source path | Native ranking inputs and behavior |
|---|---|
| CPU unrestricted FA/roster source SIPS/FAPL | 729FE0→703470 derives team-relative score from player OVR, age/service, team position context; 7210C0 tendency; conditional 721090 at72A073 when E432C8=1. CPU fill 6EB221 invokes setup72D7C0(1,1); main FA setup72DAEF invokes (1,0); both enable first flag. 72A1FC primary key+PWRA desc or72A212 PWRA desc. Price/value/need can outrank this score. |
| Normal CPU draft DRPS/DRPL | 72DF30 callback, descriptor8D7598 PPOS/PDRP/PTEN/POVR/PWRA; calls72DF72,72DF80 always. Uses raw OVR minus small archetype penalty, then priority weighting. Rank by PWRA desc or supplied primary key+PWRA. Additional absolute priority gate below. |
| RFA RFAP/RFPL | 74C590 callback, descriptor8D7D40 PDRP/PTEN/POVR/PWRA; 74C5D2/74C5E0 always, 74C600 loads arrays. RFA pool cursor74C6FD/74C712 uses current eligible former team and sorts PWRA with or without primary sort; this scores candidates, not a tender price multiplier. |
| Fantasy draft FDPS/FDPL | 74FDA0 callback, descriptor8D7DA0; 74FDE2/74FDF0 always. Same raw OVR/tendency/priority ranking, separate mode. |

All four direct calls to721090 and7210C0 verified. 720D80 reads MOPT.ODCP; 0 loads native coach CPSE by CCID from role0, 1 uses default arrays instead. SIM054 Reg2026 MOPT.ODCP=0, FNDR=7. 721643 copies coach arrays on native CPSE reassignment, consistent with all60 SIM054 snapshots having identical36 position-priority/tendency vector multiset and all32 actual head coaches complete despite50 new ID/name pairs.

| Slider | Score before priority 70 | 80 | 90 |
|---:|---:|---:|---:|
| 50 | 35 | 40 | 45 |
| 60 | 42 | 48 | 54 |
| 70 | 49 | 56 | 63 |
| 80 | 56 | 64 | 72 |
| 90 | 63 | 72 | 81 |
| 100 | 70 | 80 | 90 |

Ten slider points are +7/+8/+9 weighted score points on these examples (raw score times0.1), NOT ten points of player OVR and NOT a10% chance of selecting or signing. Slider100 gives full adjusted rating; slider50 halves it. A 75 adjusted-score prospect with90 priority (~68) outranks 90 adjusted-score at70 priority (63), all else equal and when PWRA controls relevant order. A75 at100 beats90 at80 (75 vs72). Actual OVR unchanged. Tendency mismatch is comparatively small (for OVR80, worst−4 gives76 before scaling). If every position is set to same100 or50, relative PWRA-only order is preserved except integer rounding ties; other primary keys restrict effect. **But normal draft also uses an absolute priority gate**, so uniform settings are not generally equivalent.

### Normal draft absolute gate, beyond ranking

Native normal draft selection731180 calls72E150 to count this team's already-drafted DRPL records by PDRP (query8691C0; fetch869180). Then731309→72F390 receives exactly current team position counts, drafted-group counts, and PPIM array. Current code computes effectivePriority=max(0,PPIM−20×alreadyDraftedInGroup) at72F43D–72F466. It also flags groups whose drafted count has already reached native starter requirement (6E9C70). At72F472–72F4A4: round ordinal = floor(pickIndex/teamCount)+1; percent=floor(100×roundOrdinal/FNDR). Threshold76 when <=25%,51 when <=50%,0 thereafter. With standard seven rounds: round1 threshold76; rounds2–3 threshold51; rounds4–7 threshold0. Values strictly below threshold create exclusion bit at72F4C1–72F4E3; combine with already-drafted starter-count mask at72F514–72F545.

| Original slider | Effective before any picks | After one | After two | After three |
|---:|---:|---:|---:|---:|
| 50 | 50 | 30 | 10 | 0 |
| 60 | 60 | 40 | 20 | 0 |
| 70 | 70 | 50 | 30 | 10 |
| 80 | 80 | 60 | 40 | 20 |
| 90 | 90 | 70 | 50 | 30 |
| 100 | 100 | 80 | 60 | 40 |

Before any picks, round1 allows80/90/100 through this preference gate, 50–70 below; after one pick, only100 still >=76 (starter-count mask independent). Rounds2–3 threshold51: before any picks60–100 pass; after one80–100 pass; after two100 alone pass. At later threshold0 everyone passes this preference gate regardless of previous picks, but count/quality/need still apply. Ten points can cross the gate discontinuously, not just nudge ranking.

The gate is an **early filtered candidate subset**, not an absolute prohibition on drafting a group: combined exclusion mask flows into73132F→72F590→765E20→7652D0, which filters team VEMT positional evaluation mask (group exclusion bit rejects before group inclusion), then overall roster-need mask6E9CC0. 7313A1,7313E3,731427 and later fallback6E9A40/72E2D0/72E5E0 tiers progressively relax group/quality filters if no candidate. Draft selector72E400 uses actual raw candidate POVR vs depth-derived quality requirement independently of priority. Exact final tie ordering/round fallback choice depends on roster and candidate availability. Do not interpret this as force-drafting each group or using priority as a per-pick probability.

Thus all100 vs all50 differs in whether the priority prefilter removes all groups early and in repeated-position appetite; all100 allows a broad first-level positional pool until already-drafted/count masks constrain it, while all50 forces other fallback paths during first three rounds. Maximum everywhere removes differentiation and may change roster selection, more than simply equalizing relative ranking. No direct evidence that higher slider independently raises long-term talent, changes draft-class generation, or guarantees a position's first-round selection.

## What does not change directly

- Re-signing (ordinary incumbent contract renewal/extension) uses native offer/interest/morale/payroll/bonus conditions in 733xxx paths; no PPIM arithmetic found in those paths or in the four evidenced score writers. RFA tender/candidate ranking is distinct RFAP path above. Do not claim all contract offers increase with PPIM.
- Roster acquisition: need masks, injury/IR eligibility, cap space, positional floor and roster slots, price/value, player morale/interest, pending offers and user protection independent. PPIM does not grant permission to cut players, bypass cap or force a signing, and does not directly change salary. Higher weighted score can affect which otherwise eligible player is tried first. Roster cap relief/cut routines6E9DA0/6EA210 use surplus, native roster OVR/relief/IR/cap logic, not this modifier.
- Depth-chart ordering and actual playtime: no supported direct priority term in existing lineup assignment/selection arithmetic; acquisition can change lineup indirectly. Do not claim extra snaps, progression, practice bonuses, scheme/pass/run, coach ratings or draft recipe generation from PPIM.
- No exact evidence of direct injury or financial multiplier. Separate injury and available-player masks influence eligibility; opportunity and ratings indirectly influence future seasons.

Recommendation: evaluate SIM055 as a real exploratory **maximum absolute priority** experiment, not simply normalized equal-weight test. If later comparing equal preferences with less aggressive absolute draft gate, all80 and all100 are distinct dose arms, as all80 clears first-round threshold before pick but falls below76 after one whereas all100 remains above. Hold all other mechanics, compare actual draft round/position picks, premium-player distribution, roster/FA depth and cap, repeated seeds and five-year blocks. No immediate broad slider change based on static math.

Reproduction: existing native.py (read-only static disassembly) exact calls d(0x721090,0x30), d(0x7210c0,0x30), cc(0x721090,0x7210c0,0x720d80), d(0x72f390,0x1f7), d(0x7652d0,0x300), d(0x731180,0x5a0); reference descriptors and SQL strings in capture. Absolute gate and six-case numeric table static-derived, not new native live test. Exact current CPOM member9 readback 153 records signed−4..0. No files changed other than this research note.
