# Franchise Experiment History

This is the record of what we tried, what happened, and what we kept. Franchise/Franchise Audit Checklist.md owns the standards. Franchise/Franchise Tuning Findings.md holds conclusions we can reuse. Do not copy audit targets here or change them to make a test pass.

## Use it on the next run

1. Before tuning, check the audit IDs, relevant findings, and the installed inputs. Give the experiment the next SIM number and name its comparison parent (the run that tests the proposed change) and last accepted baseline (the agreed build to fall back to). These need not be the same. If there is no accepted baseline, write "None" rather than implicitly promoting the latest run.
2. Record the exact before/after settings, owning files, what stays fixed, expected result, and the adjacent metrics you will watch. For an interacting batch, say which changes cannot be isolated. A short check can screen a candidate; it cannot establish late-career stability.
3. Add the actual Run folder once it exists. The simulator's run.json is under Franchise/Simulator/Run Data/Runs/Run-ID. It records the seed-file fingerprint, options, checkpoint policy and installed input fingerprints. New journals also capture MaddenMods.dll and runtime configs, plus the repository commit and changed-file list. The installed file fingerprints take priority over Git status. Compare the parent and candidate journals, and record the exact table or code changes here or point to their owning source. A changed fingerprint does not tell us which settings changed. An unchanged named input does not prove the rest of the build was identical.
4. After measuring, record the standard version, comparable checkpoints and seasons, baseline and candidate values, and the differences. Compare to the parent, audit targets, and last accepted baseline if one exists. For distributions use period averages and ranges plus the end year; look at sustained misses and affected positions, not just Year 15. Record important side effects and missing evidence. Do not call an association causal when the seeds or builds differ.
5. Decide: Keep, Retest, Revert, or Superseded. Keep can be provisional or feature-only. Promote a baseline only after an explicit decision, with a verified build identifier and a reproducible source snapshot or a tested rollback reference. Update Tuning Findings only when the evidence changes what we would do next. Use brief chat summaries unless a separate report is requested.

Copy for a new experiment:

    SIM-### | feature | run ID | parent | accepted baseline | audit version
    Changed: file/table/setting, before -> after. Held fixed:
    Expected: primary audit IDs and guardrails:
    Observed: evidence phase/years, before -> after, ranges/side effects:
    Decision: Keep / Retest / Revert / Superseded. Confidence/limitations:

## Current test configuration

- Accepted franchise baseline: None designated. Latest measured run: SIM-014; comparison parent: SIM-013.
- Installed test build checked 2026-12-21: StreamedData.db 5f7ce0a5 matches the SIM-014 OL routine gate. MaddenMods.dll d5a4134c was observed on disk now; this does not retrospectively pin the DLL used by SIM-014.
- Awaiting validation: OL routine gate and preservation of late 95+ OL. Open investigations, not new settings: CB entry traits vs. development/aging; second-contract payroll.
- Recheck the files before each tuning pass. The latest run, currently installed test build, last accepted baseline, and installer stage may all differ.

## Change index

Search by setting or table, not just by run date. Add or update a row as part of writing up a meaningful experiment. Only link a historical run to an exact setting when the evidence supports it.

| System | Setting | Evidence | Disposition |
| --- | --- | --- | --- |
| OL progression | PLLO routine threshold, 82-89 OVR | SIM-014 vs SIM-013 | Installed for test; retest |
| OL progression | Award size and higher performance thresholds | SIM-013 offline screens; see Tuning Findings | Not selected |
| CB progression | Awareness/performance awards | Historical recovery needed | Exact setting-to-run mapping unknown |
| Roster management | Minimum roster size | Historical recovery needed | Exact setting-to-run mapping unknown |
| Draft generation | Rookie attribute changes | Historical recovery needed | Exact setting-to-run mapping unknown |

## Recovered runs

Archive root: F:/Madden 05/FranchiseSim. Journal and archive folders share Run IDs where retained. "Years" counts Week 1 (Reg) saves, not full audits. Counts are raw rostered 90+ at Week 1 (32 clubs, active roster including injured, no free agents). Pinned means an installed database fingerprint was retained in the journal. The DLL and exact table contents are not assumed from that fingerprint. Build comparison below abbreviates the StreamedData.db fingerprint; full values live in the journals. Except for the trials described below, no keep/revert or causal verdict is assigned retrospectively.

| Test | Run | Years | StreamedData pin | OL 90+ opening / peak (season) / last | Last CB / OLB 90+ |
| --- | --- | ---: | --- | --- | --- |
| SIM-001 | Run-20261217-223302-30707 | 30 | 7f4d8f54 | 35 / 56 (2030) / 0 | 0 / 14 |
| SIM-002 | Run-20261218-104021-9377 | 30 | Unknown | 34 / 59 (2029) / 3 | 1 / 13 |
| SIM-003 | Run-20261219-203935-15711 | 30 | afcd5c41 | 23 / 66 (2031) / 8 | 5 / 23 |
| SIM-004 | Run-20261220-101236-11179 | 30 | 85553b48 | 21 / 168 (2032) / 135 | 0 / 0 |
| SIM-005 | Run-20261220-123605-6531 | 15 | ad0ca753 | 21 / 88 (2034) / 63 | 0 / 1 |
| SIM-006 | Run-20261220-131448-14114 | 15 | a85a02ee | 21 / 89 (2036) / 58 | 0 / 1 |
| SIM-007 | Run-20261220-134827-20704 | 15 | 243df86e | 21 / 82 (2034) / 51 | 0 / 2 |
| SIM-008 | Run-20261220-142010-26918 | 15 | 3b9517fc | 20 / 78 (2035) / 56 | 2 / 1 |
| SIM-009 | Run-20261220-170913-27279 | 15 | 2ce37e56 | 21 / 38 (2030) / 2 | 50 / 10 |
| SIM-010 | Run-20261220-210738-8402 | 15 | d0035f89 | 22 / 97 (2030) / 34 | 31 / 3 |
| SIM-011 | Run-20261220-233448-4521 | 15 | 9ee733a0 | 21 / 100 (2031) / 24 | 6 / 7 |
| SIM-012 | Run-20261221-105150-228341 | 11 | 3e8216de | 21 / 91 (2032) / 78 | 6 / 3 |
| SIM-013 | Run-20261221-183853-32076 | 15 | 3e8216de | 23 / 114 (2032) / 45 | 11 / 6 |
| SIM-014 | Run-20261221-192709-8765 | 15 | 5f7ce0a5 | 21 / 95 (2032) / 34 | 6 / 6 |

SIM-001 through SIM-011: Raw trends are recovered. Exact setting deltas, comparison parents and decisions are not all established. Recover a missing value from a pinned artifact, journal, or contemporary change record when relevant; never infer a setting from the score. SIM-012 stopped after 11 seasons and had manual roster moves; do not treat it as a clean duplicate of SIM-013 even though the DB pin matches.

## SIM-014 worked example: OL routine progression gate

Parent: SIM-013. Accepted baseline: none designated. Audit reference: v2.5.0; focused on RAT-02/RAT-03, RAT-07, PRG-02/03; CAP-05 monitored. No new OL quota set.

Change: In PLLO, raise only the low-tier performance threshold for tackles, guards and centers currently at 82-89 OVR. Nine cells across the three career phases; +70% rounded and capped one point below the middle threshold. Awards, draft inputs and aging unchanged by this edit. The other journal-pinned installed files match the parent. The initial save fingerprints differ and the older journals did not pin MaddenMods.dll. See Franchise/Player Progression/Tools/README.md for the reproducer; the archived pre-change input is Database/Research/Progression/Evidence Data/BeforeOlRoutineGateInstall.db.

Expected: Reduce the early/middle run-up without erasing late 95+ talent. Watch CB/OLB and cap to avoid mistaking a simultaneous shift for a direct OL effect.

Observed, Week 1 rostered OL rated 90+, average (range):

| Period | Parent | Candidate |
| --- | --- | --- |
| Year 1 | 23 | 21 |
| Years 2-5 | 82.3 (57-101) | 69.0 (48-90) |
| Years 6-10 | 112.0 (108-114) | 91.2 (88-95) |
| Years 11-15 | 73.4 (45-103) | 59.8 (34-88) |
| Year 15 | 45 | 34 |

Peak 114 -> 95. Year 15 OL 95+ fell 8 -> 5. Late CB 90+ average 6.0 -> 5.8; OLB 5.4 -> 5.0. Week 1 cap usage averaged 75.0% -> 72.8% over Years 11-15, using recorded team charges; Year 15 was 70.7% -> 66.6%. These are observations from different runs, not isolated downstream effects or a full audit.

CAP-05 uses the rolling three-season mean of Week 1 league-wide team charges, including dead money once. Both runs first fell below 85% in 2037 and stayed below through 2040. Year 15 represents 2038-2040; the comparison is descriptive, not a cap effect isolated to the OL edit.

| CAP-05 window | SIM-013 | SIM-014 |
| --- | --- | --- |
| Three years ending 2033, peak | 95.38% | 93.85% |
| Three years ending 2037, first below range | 82.18% | 81.07% |
| Three years ending 2040 | 71.78% | 68.86% |

Use the audit's stated window for each metric. Keep alternate windows, such as the five-season averages above, as diagnostic context.

Decision: Retest before promotion. The middle-year spike was lower, but late OL 95+ also fell. Do not promise the late tail will hold based on offline replay or change the unrelated CB/OLB settings based on Year 15 alone.
