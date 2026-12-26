Depth Chart technical guide
===========================

The Franchise 2026 membership and tested Patch 6 Play/Sim call sites gate native DCHT refreshes. ChartTransaction.h bounds writes and WeekCache.h avoids repeat work. Roster, ratings and injuries guide selection. Normal franchise saving handles persistence.

Source/TeamRatingScale.h sums 22 native starter weights to 100 (QB 13, HB 11, WR 6 each, K and P 1 each). Scale() rounds half up: 83 + 2.5 * (weighted average - 84), then clamps 0-99. TeamRatingTrial.cpp confines this replacement to verified UI routes. Missing or invalid inputs retain the native display.

Hypothetical customization: in Scale(), change "-25300" to "-25100" and update the comment's center from 83 to 84. An all-84 lineup now displays 84, not 83; 0 and 99 still clamp. Update Tests/TeamRatingTests.cpp and run the full command and disposable verification in Franchise/README.md. Check the visible Overall without changing the native simulation grade or the roster. Undo the source/test edits and restore the previous DLL. The old partial build was retired.

Specialist roster policy lives in Source/SpecialistRosterTrial.inl and builds into MaddenMods.dll. The release hooks the standard first-week and weekly roster entry points without loading the experimental draft or progression modules. Cut priority uses native release transactions, preserves the native grouped PPIR sum (44 before the three-TE trial, 45 in that trial), and does not count injured or IR specialists as healthy. Healthy duplicates are released by overall, keeping the best option. The market reserve changes candidate selection in the offseason cleanup, not its deletion quota. Under capacity pressure it sacrifices spare reserves before vacancy coverage.

Worked check: start from a copy of a pre-draft save with a vacant punter job. Save at the next camp and at regular-season Week 6. Compare the available healthy specialists, club vacancies, duplicates and the specialist entries in MaddenMods.log. The validated crossover removed all 488 required records, kept 5 kickers and 6 punters at camp, and had every club staffed with 8 kickers and 7 punters still available at Week 6. The reserve is not a weekly quota.

Native findings and round-trip cases: Franchise/Depth Chart/Research/Research.md.

### Optional offseason market priority trial

Build with `Gameplay\Build-Test.ps1 -Release -KickoffPersonnelTrial -FullbackUiTrial -FullbackSimTrial -FullbackDraftTrial -MarketPriorityTrial`. Output goes to `Gameplay\Build Output\MarketPriorityTrial`. The regular build omits this experiment. See Source/MarketPriority.inl, Source/MarketPriority.h and Tests/MarketPriorityTests.cpp.

US Patch 6, mainapp SHA-256 `D809321038AEFA0E0CEBA439475820293F5DC17A5096A52D4F0E5DD4F133CFEB`, x86 preferred base 00400000. The trial verifies instruction signatures before attaching both hooks. The caller at 72D579 sends an automatic offer to 72BA40. Only a successful status 1â€“6 marks its player and exact team, total, bonus and years in memory. Other submitters clear the mark. At 72D07D the outstanding offer loop has loaded current payroll, cap, first charge and CFFA. A matched automatic offer with cap enforcement and CPU authority is reviewed here, before potential cap cuts at 72D0A6, roster cuts at 72D107 and commitment at 72D166. A previous resolution can already have changed the roster since submission.

Read the 17 counts through 6E9420 and PPIR through 71DE30. A required position proceeds normally. For depth, scan open FAPL rows in deficient groups, using unbid asks or this team's leading terms. Check free agency, injury, prior-team morale, interest and first charge (6F62F0, 7371A0, 737230, 706EC0). Preserve the cheapest currently affordable set up to each group's deficit. A depth deal that would reduce that set takes the stock failed-resolution path at 72D193 with reason 1C. Native code continues its cursor. No candidate, read failure, unknown bid or sufficient remaining room retains stock behavior. This does not place a replacement bid, project a future cut, assume a rival can be outbid or change cut permissions. Marks are process-local and absent on a fresh launch from mid-market.

Offline Cincinnati fixture, 2032 with 26 days left. The club led on a fourth DT at 321 units and a tackle at 1946. It held 3 of 4 tackles and $4,317,760 of room. If the 128-unit tackle passes interest, defer the DT. Allow a cheaper depth offer that still fits. Without an eligible tackle the guard must let the native loop continue. The seven control ledgers reconcile. Live validation requires a market-priority decision log as well as matched phase saves and first preseason game advancement. The offline result alone cannot establish live interest, acceptance or advancement.

### Optional final-day offer resolution trial

Use the same build command with `-MarketDeadlineTrial` in place of `-MarketPriorityTrial`. It includes the priority trial and writes to `Gameplay\Build Output\MarketDeadlineTrial`. Both hooks in Source/MarketDeadline.inl attach in the priority transaction after signature checks. The EXE stays intact. Rebuild the DLL for source changes and preserve the paired test receipt when switching builds.

On the pinned build above, 72CD80 clamps FAHD above one at 72CE2F when PSOD is zero, then opens the live PSTA cursor at 72CE58. The failure call at 72D19E enters 72C090. In the active market it calls 729BE0 to reset the leader and draw a new timer, 737840 to delete the failed SIOF entry and reorder ranks, deletes the PSTA row and calls 729C80 to promote an existing offer. That function reads SIOF by ascending SIOR and inserts a status-2 PSTA row. The outer walk decrements its cursor index at 72D1B2. A new leader may miss this walk or be seen with a fresh timer. A single clamp cannot guarantee settlement. The archived saves establish residual offers, without showing each cursor visit.

After successful cursor close at 72D224, check only PSOD zero and the same walk frame. With active PSIS 1â€“6 and ranked offers remaining, unwind the two saved registers, restore cursor initializers and re-enter the native clamp through its trampoline. The first retry uses remaining rows. Further retries require a decrease in active PSTA or SIOF with neither increasing. Empty queues, failed reads and no progress return to stock completion. The day advances once through 72AAA0. No new offer generation, direct record edits, manual permission changes or timer RNG replacement. Additional native failures can consume additional draws.

Tests/MarketDeadlineTests.cpp runs both x86 detours with stubbed transactions and counts. It covers refetch, insertion behind the cursor, promotion chains, rejection, manual cut denial, stalls, read errors and ordinary days. Validate in game from a copy of CINPriority2032/04Market26Left.fra, advance the remaining FA days, then inspect the market-deadline log, PSOD, PSTA, SIOF, affected players and CAP-03. Require zero active offers, a single close, no new overages or roster violations and no unauthorized cuts. Archived controls and stub tests cannot verify those live outcomes.

### Required-bid affordability shadow (test-only)

The existing MarketPriorityTrial/MarketDeadlineTrial protects mandatory
roster needs from optional depth offers. It never rejects a bid filling a
currently deficient group. SIM-023's 2027 Cincinnati cap pause followed
six recorded automated bids for required groups (HB, tackle, FS, TE, QB,
guard), all correctly bypassing the optional-depth guard. The available
alternatives at those exact bid times were not captured, so the appropriate
next step is a shadow calculation, not a new mandatory rejection rule.

MarketPriority.h/.inl reuse the pinned automatic offer observation and
72D07D live resolution frame, group counts and PPIR minima, and the same
native FAPL/PLAY queries, first-hit calculation, interest, prior-team morale
and injury filters as the optional guard. On an observed, still-matching
automatic required-position bid with positive room at or below 4% of the cap,
collect alternate asks and this team's leading offers up to the cheapest
needed distinct rows per group. Exclude the offered player ID; never count a
rival leader as an affordable alternative. The 4% comparison and 160-case
process limit only bound diagnostic reads and logging; neither reserves cap
space nor imposes a spending limit. Failed reads, absent suitable alternatives
and unknown quotes do not affect the native result.

MaddenMods.log records required-bid-shadow fields:

- room/hit: current available cap and the offered first-year charge.
- missing: number of grouped minimum roster vacancies.
- alternative_same: cheapest eligible same-group alternate first hit (0
  means no such observed alternate). alternative_slots/cost: buy that
  alternate, then the cheapest remaining eligible required slots until the
  same room is exhausted. Include the alternate exactly once.
- offered_slots/cost: buy the current offered player, then the cheapest
  remaining slots, reducing its group's deficit by one. When hit exceeds
  room, offered slots/cost are 0 and native_relief_needed=1 because native
  release/IR relief is not modeled.
- cheaper_covers_more=1 only if the actual same-position alternative is
  cheaper and its estimated purchase combination covers more required slots.

Money fields use native $10,000 units. Results are static, conservative
candidate-coverage evidence, not actual offers, eventual signings, player
interest after another transaction, draft/re-signing forecasts, guaranteed
savings or proof a bid should be rejected. Even a cheaper candidate can be
lost to another club or fail its later native resolution. The existing
optional-depth decision, all required-bid outcomes, cap checks, manual-team
permissions, transactions and native RNG are unchanged. No new hook needed.

Synthetic test: $7.22M room, $3.49M required HB bid, $1.20M alternative HB
and required tackle/FS quotes $1.50M/$2.22M/$1.78M. The alternate covers
four vacancies for $6.70M; the offered HB permits three for $6.77M. Tests
also cover exact-fit outcomes, multiple same-group holes, unaffordable
current bids, unobserved/manual bids, and a case where buying other cheap
positions alone would falsely imply a same-position saving. Final MSVC x86
/W4 /WX MarketPriorityTests.cpp passed. These costs are synthetic, not
reconstructed 2027 actual asks. No installation or signing behavior change
was made by the shadow work itself.

Build with the existing MarketDeadlineTrial command above; in a fresh or
matched cap-stress run, inspect required-bid-shadow alongside the ordered
market log and pre-re-sign, market-open, market-close, Camp and failed-fill
saves taken before manual cuts when possible. Confirm alternative eligibility,
actual offer times, follow-up signings, current/next dead money and room.
Only propose a mandatory-policy change after live evidence identifies a
specific costly choice that loses a feasible required-slot combination.
### Three-TE natural roster minimum (test-only)

Member 9 of DB_TEMPLATES.dat holds PLPS (21 natural positions) and DRPS (17 grouped positions). TE is PPOS=4/PDRP=4; both PPIR values move 2 -> 3. PPIA stays 1 (minimum available players), so injuries are handled by the existing native mechanism and no player has to carry four active TEs when one is hurt. FB stays zero, every other position is unchanged, and the aggregate PPIR increases 44 -> 45. The native 71D7A7 loaders and 71DE30/71DEA0 readers serve validation, roster fill and offseason signing; 6E97E0 compares raw counts to PPIR, then available counts to PPIA. At 55 the existing fill path attempts a slot cut. The specialist release guard now reads the same grouped vector rather than releasing down to a hardcoded 44. If its native signature or vector is invalid the guard does not release.

Reproduce the pinned Test6 trial from the mod root (game is not edited by this command):

    python -B "Franchise/Depth Chart/Tools/prepare_three_te.py" --source "F:/Madden 05/MaddenNext27/data0/DB_TEMPLATES.dat" --output "F:/Madden 05/Madden Mods/Franchise/Depth Chart/Build Output/Three TE Trial/DB_TEMPLATES.dat"

The source must be the Test6 DB_TEMPLATES hash specified in the tool; the output must not exist. This validates exact field edits, two CRCs, full archive layout, unaffected bytes and readback. Install only the verified paired candidate in the closed test build, retain the previous full template archive and receipt for rollback, and start a fresh franchise. It is not a save migration or installer-stage change. Validate Week 1 and postseason archived raw natural TE counts by club (ROS-01); aggregate supply >=96 is necessary but does not prove every club meets the floor. Opening WAS is the only club under three (two at 55 total; 61 TE free agents); native automatic cut/sign is expected for CPU teams, not yet live proven. Prior run Year 15 Week 1 had 67 rostered TE, 29 club vacancies against the proposed third and 19 unsigned FA TE; this is a historical shortage, not an established future capacity failure. Observe before any additional draft changes. Review cap and affordability, especially WAS and roster-fill pauses while preserving all salary rules.

Team overall display route coverage (2026-12-22)
------------------------------------------------

This is a display-only scale. TEAM-01 audits native stored TEAM.TROV, not
the custom scale. SIM-023 Post2040 native ratings were 81-87, SD 1.56
(target SD 1.73-3.11); exact current UI-scale reconstruction was 78-92,
SD 3.82. Native compression should be corrected at the roster level.
No native rating writes, Quick Sim grades, CPU personnel decisions,
offense/defense/unit grades or weighting constants were changed.

The three existing scalar UI query calls are RVAs 1648F6, 187D6A and
22B779. Four additional multi-field query call sites are now intercepted:
23126A and 2312E0 return TGID, Overall, Offense, Defense, QB, WR, RB;
249CCB returns Overall, Offense, Defense, QB, RB, WR; 27E871 returns
Overall, Offense, Defense, QB, WR, RB. The argument order and SQL bytes
are pinned, and the native query writes the original output first.
Only Overall changes, and only after a successful query plus complete
fresh lineup. Other fields and query status are preserved. The four
calls trace to the native registered UI script callback RVA 27F7E0
(registration RVA 175DE0), not native simulation queries. No global SQL
entry point is hooked; ranking-only and gameplay/database TROV consumers
remain native.

Franchise Roster Breakdown uses a six-rating panel; static analysis
proves the multi-field UI callbacks but not a unique scene-to-callback
mapping. Runtime MaddenMods.log reports a bounded first success/fallback
for each UI path (0-6). Validate the team-select, franchise management,
Roster Breakdown, matchup and standings displays against the same lineup.
If a screen still shows stored TROV, capture its scene and trace the
specific callback before extending coverage. Do not use a global TROV
replacement to fill unknown routes. Static proof:
python -B "Franchise/Depth Chart/Tests/verify_team_rating_routes.py".

