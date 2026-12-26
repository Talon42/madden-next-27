# Replacement progression engine: integration dry run

Status: research only. Do not patch or deploy. Parent SIM-018; prospective
candidate blendFinalBreak2. Applicable audit v2.5.0: PRG-01/02/03/03b,
RAT-06/07/08, RUN-01, ROS, REL-01/02. Draft, CPU roster logic, simulation,
salary and audit targets remain frozen.

## Findings from pinned native instructions

US Patch 6 mainapp.exe SHA-256:
D809321038AEFA0E0CEBA439475820293F5DC17A5096A52D4F0E5DD4F133CFEB
Installed runtime: D5A4134CD1F24B077F0400B2AB1458B1CC3A3432A104E2908CCB69CC7E903FD0
Installed StreamedData.db: E8786BC0D2028EDF79129328E8C6A6EC0BF15D7CFE6824729809A674F996217F

Addresses are captured 32-bit VAs, subtract 0x400000 for runtime RVA.
No live byte guard, patch, build, executable modification or process injection
was attempted. The installed executable matches the research pin.

Do not disable MOPT.OPLP: its gate controls both 76CA40 game development
and 76C6A0 annual routine, which increments age and service. Do not skip
entire offseason calls, game result processing, or PROR before-image copies.

1. In game-results chain 745392 and 7755DE call 707F80; 708006 calls 76CA40,
   which registers PRWE callback 769D20 via 76C9C2/76C9C7/76C9CC. The
   outer path prepares team context and PROR and unregisters the callback.
   PRWE pulls PLAY, PGNG and position-specific game rows. Its 16-byte
   descriptors carry value, table and field identifiers. The callback
   writes old PLPL/PPSP/PPGA, then PWRA skills, OVR, tendency, progression
   morale and notification. The dispatcher 6BF7A3 sees a dirty flag and
   stores at 6BF7E3.

   Read-only Unicorn proof: skip the old due/award branch at 769E8F
   (signature 807874010F8511020000), jump to normal commit cleanup 76A0AA;
   across 4,704 no-appearance synthetic award/counter cases, the 11
   skill fields, OVR, tendency and morale did not change and native
   counters still matched. This is the compatibility bridge, not the
   intended legacy-free implementation. Also emulated an observer-only
   PRWE callback with 1,200 row/null-row and dirty/null-dirty synthetic
   calls: row bytes unchanged; dirty cleared when supplied. This proves
   an isolated callback contract, not the entire native transaction.

   Recommended: preserve native outer registration, row traversal and
   PROR bookkeeping, substitute a capture-only callback for PRWE; use
   game key plus stable player identity for bounded raw evidence. Do
   not apply player skill growth per result and do not leave native PP
   bars presented as new progression. Verify read-only stat collection,
   null lifecycle, notifications and old counter display separately.

2. Offseason 7497DC calls 76C6A0, which copies PROR then registers PRYR
   at 76C466/76C46B/76C470. PRYR callback 76BD80 increments PAGE/PYRP at
   76BE17/18, updates PCPH, scales nine physical traits at 76BE70,
   then calculates OVR 70A750 and tendency 705C90, and commits.
   Emulated branch 76BE70 (signature 0FB60B0FAF0F) -> 76BEAD, bypassing
   just the scaling loop. 588 synthetic cases across 21 position slots,
   four ages and seven rating bands: age/service/phase preserved,
   all nine physical traits unchanged, OVR recomputed by native code.
   This test stops before the tendency call; still verify the whole
   live commit. Production candidate would substitute our aging math
   at the loop boundary with row pointer ESI and native increment,
   phase, recalculation and commit retained. Do not replace draft,
   retirement, injuries or owner/salary processing.

3. WeekStateRecovery.cpp already owns the end/week path call site
   749462 -> 7490B0 and start-week 7494AD/749751 -> 748EA0; 749477
   advances week. Extend its wrapper instead of competing detours.
   Apply practice at end of preseason 3, then regular 5/11/18 at
   completed-week boundaries after valid results and before advancing
   rosters/ratings for the next week. Resolve phase/index from SEAI +
   SCWE + finished SCHD, not display labels. Native early-team award
   exception is not a second custom checkpoint. Award practice even
   for bye/injured/reserve players; only supported opportunities feed
   performance. Use bounded first postseason evidence once within
   documented playoff checkpoints; Pro Bowl excluded. Verify season
   phase transitions, special week and advance-to-offseason paths.

## Raw evidence and state

Read-only SIM-018 Post2026/Post2040: all six BOFF/BOLN/BDEF/BKIC/BKPR/BTES
tables have zero duplicates by season, phase, week, SGNM, team and
player; every row joins a completed SCHD game/side. PGNG is empty after
games and Reg opening carries no preseason history. Capture game rows
during 707F80/PRWE or read persisted regular stats at the verified
checkpoint; collect context before it is overwritten. No team-only
grade for OL; no bonus for unsupported players. signals.py currently
exports donor residuals, confidence and slopes, not all coefficients
needed for a live scorer. Freeze/export position baseline scales,
feature order, standardization, ridge intercept/weights, and opportunity
definitions, then golden-vector parity-check Python and the eventual
C++ engine. This is a production prerequisite, not evidence that
archived donor residuals will be live-identical.

Across 15 Reg snapshots, 5,515 distinct composite identities, only
3,668 PGIDs; 1,294 PGIDs reused (up to five identities per slot), 710
POIDs reused, zero duplicate active PGIDs. Proposed identity (PGID,
POID, name, career-entry year, birth-year proxy) distinguished all
5,515 archived identities, with 25,538 consecutive matches including
3,021 team/FA changes. The date proxies are season minus service/age.
These are observed stability results, not guarantees about name edits,
position changes, generated-player ID or improbable collisions. Guard
against changed identities and initialize genuinely new players once.

No permanent fantasy potential table is required. Reconstruct the
evolving learning tendency with a franchise seed and hash-to-normal
draws keyed by stable identity, season, purpose; apply the .72 persistence
recurrence from entry. Independent wear and event rounding streams.
In-memory demonstration: same reversed-order/reloaded calculation
matched every one of 2,048 final-year club/FA players; different seed
separated all draws. Not an approved final RNG or native save test.

Exact model does need a transaction ledger: version + franchise UUID
and seed, season and identity, preseason reference attributes/OVR,
previous cumulative skill/bonus contribution, evidence totals and
consumed game/checkpoint keys. On a duplicate call, don't reapply.
Manual trades, free agency and depth changes preserve identity; no
state inheritance on ID reuse. Never regenerate a seed on load.
Do not overwrite manual edits with a cumulative target: add the
difference of old/new modeled contributions to current traits and
validate clipping. Native PROR is only last before-image; don't use
or repurpose it as lifetime state. Save/load and save-as must carry
the ledger, and older branches must restore the old ledger.

Prefer an embedded save-state record only if the native loader,
capacity/free chain, checksums, save-as and copied-save behavior
are verified. Existing ScheduleRanks.bin shows a guarded Saves-side
record-store precedent; if embedded state is unsafe, prototype a
versioned, checksum- and save-hash-paired companion record with
transactional publication, rollback and simulator copy support.
Do not key it by filename or season alone. Missing/mismatched state
must fail closed, not resume native awards on a partly custom league.
Do not add any permanent new loose installed file without Jacob's
explicit approval. First integration should require a fresh dedicated
franchise, while existing saves retain original mode; no conversion
until an explicit migration strategy is validated.

## Before authorizing a long run

Use one test-only module inside the existing shared MaddenMods.dll.
Guard pinned signatures and activate/suppress both writers atomically
only in the supported franchise mode. Export tuning constants and
verify precise Python/C++ numerical parity, deterministic fixture
tests, duplicate result/checkpoint, bye, injured/idle reserve, trade,
cut/sign, player-ID reuse, save/reload, save-as, manual edit and
progression option. Preserve native PROR, age, service, career phase,
real OVR and PTEN; refresh eligible CPU depth charts through the
existing pregame mechanism, preserve manual depth order.

Native manual Training Camp (550000) and injury PINJ transfer
(6F7297) are distinct permanent writers; do not accidentally remove
those or allow manual practice to double-count automatic development.
Retain manual camp as separate initially with CPU and user smoke
tests; explicitly decide how manual points interact with the learning
budget before release. No unrelated injuries, morale or stat engines
should be disabled for the replacement.

First live phase: observe-only shadow trace on a dedicated clone for
one short season and rollover. Validate actual game result entry
from sim and played paths, all scheduled checkpoints, raw stat
coverage, UI old vs new progression values, once-only ledger and
native annual/retirement ordering. Then guard native suppression and
apply replacement on a separate new test franchise, comparing
expected/actual raw writes. Only after short smoke passes run 15-year
tuning, then 30-year release-equivalent audit. Rollback restore exact
previous DLL and use a pre-replacement test save.

Reproduction inputs: Madden Mods/Franchise/Player Progression/Native Research/
Native.md, native.py, verify_native.py (Unicorn private-memory
harness, python -B verify_native.py), joint_talent.py; archived
Run-20261221-233336-24291 Reg/Post2026-2040. Native disassembly:
native.d(address,length), native.cc(address). Experiment formulas:
Replacement Engine/Decision.md, Checkpoint study.md, refine_final.py.
Isolated checks above modified only emulator memory; no patched
binaries, scripts for injection, game saves, installation or
installer outputs were made.
