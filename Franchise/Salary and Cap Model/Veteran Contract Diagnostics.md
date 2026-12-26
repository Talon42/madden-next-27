VETERAN CONTRACT ECONOMICS AND INJURY AFFORDABILITY
================================================
Analysis: Trial54-Retry, Trial55-FA768, Trial65-FA768; audit v2.8.3.
Read-only diagnostic, not a new salary proposal. CAP-01/02/03/05,
MKT-01/02b/03/04, ROS-01/02 and RUN-01 are relevant.

Reproduce from the Salary and Cap Model folder:

    python -B contract_economics.py --run all
    python -B contract_economics.py --incident-only
    python -B -m unittest -v test_contract_economics.py

All 90 Reg/Post input saves are matched to their archived checkpoint hashes.
The incident check also verifies that the installed DRPS-containing
DB_TEMPLATES.dat matches the Trial65 run pin; it fails rather than silently
substituting changed roster minima. The output is under Model Outputs/Veteran
Economics; each career has summary.json, club_years.csv, contract_cells.csv,
observed_first_slot_contracts.csv and renewal_cells.csv. The separate week-8
case is incident65.json. These generated outputs are not source files.

Definitions
-----------
- Active cap charge: PLAY.PCSA, cross-checked against the active PSA+PSB slot.
  Effective team charge subtracts same-team verified IR charges and adds
  TCP0 once; TCP1 is next-year only. Cached TMSA discrepancy is separate.
- Observed contract AAV: PTSA / PCON, not current hit, cash spending or an
  ask. Inferred signing vintage is season minus (PCON - PCYL). Current-cap
  normalization and vintage-cap normalization are reported separately.
  Pre-2026 inherited deals have no known historical signing cap; do not
  extrapolate it. Next hit comes from the next saved slot, not next season's
  actual payment, and is divided by the next observed cap when available.
- Contract events are inferred from a coherent six-field player identity,
  age/service continuity, prior Post and current Reg, full remaining term,
  and slot/schedule changes. First-slot terms are only observed accepted
  contract proxies. Exact transaction dates, intermediate release/re-signs,
  demands, user actions and extension routes cannot be proven by two saves.
- First drafted renewal proxy: same team, prior expiring contract and draft
  slot, prior service equals prior elapsed term. Rookie term exceptions
  at Week 1 do not prove initial draft-signing bypasses. Other early
  renewal and extension labels are proxies, not observed transactions.
- Price/composition midpoint decomposition uses comparable cells and
  separates unmatched composition. Fine cells may be sparse. First-slot
  matched rates use common support, position/OVR/age/term bands, and
  minimum annual count weights. This is descriptive, not causal.

Findings
--------
CAP-05 target: 90% average, acceptable complete 3-year rolling 85-95%.

Trial       Whole 15-year mean  Last 5 mean
54-Retry           72.59%          65.78%
55-FA768           73.94%          69.64%
65-FA768           75.59%          71.89%

Trial65 player cap contribution (dead money excluded):
                         Opening   Last 5 yr
0-3 service years         19.04%    19.60%
4-7 service years         43.82%    28.71%
8+ service years          24.33%    23.08%
Total                     87.18%    71.39%

4-7-year club-player headcount fell 17.34 -> 15.40 per club even as
mean OVR rose 78.99 -> 80.09. Matched position/OVR midpoint decomposition
assigns +0.69 percentage points to composition and -15.80 to observed
within-cell effective costs. This is not a causal price estimate. The
opening and mature roster mix can still differ on unobserved dimensions.

All late Trial65 deals have observed vintage caps. Hypothetically dividing
late current charges by their signing-vintage caps instead of current caps
adds 5.47 points (only 1.91 in the 4-7-year group). It does NOT reproduce a
legal payment or constitute a recommended indexed contract. The gap to
90% is larger. 4-7-year contract AAV/cap contribution fell 48.51 -> 29.93;
actual stage-versus-AAV drag improved -4.69 -> -1.23 points rather than
worsening. Thus neither term latency nor backloading alone explains the
opening-to-mature gap. Imported contracts and native accepted economics
need separate controls.

Common support first-slot AAV as percent of signing-year cap, 2027-30 vs
2036-40 (by position, OVR, age, term; Trial65):

Event proxy                   Early    Late     Early/Late overlap n
First drafted renewal         3.656    3.671        196 / 268
Other expiring incumbent      1.872    1.994        251 / 374
Early extension               4.094    3.030        126 / 113
Club-change new schedule      0.764    0.757        391 / 386
From FA                       0.592    0.593         32 /  36
All veterans                  2.144    1.998       1261 / 1404

First drafted renewal first-year cap charge is similarly stable 3.199 ->
3.214%. First-slot aggregate veteran charge declined 1.938 -> 1.772%.
Trials54 and 55 likewise show modest common-support all-veteran AAV
declines (2.014 -> 1.836%, 2.145 -> 2.024%). Early extension is the clearest
route to trace. This evidence does not establish a blanket offer discount
or prove numeric inflation is broken. Most rookie terms at Week 1 are
four years: 3012/3031 (54), 3016/3040 (55), 3000/3025 (65); exceptions
require transaction-level capture, not wholesale rookie repricing.

Specific Trial65 cap warning
----------------------------
Source: Trial65 CapWarning2027Week8.fra (hash recorded in incident65.json).
Cincinnati: 50 roster players, $319,271,968 cap, $316.30M player cap
charge, $2.50M current penalties, $471,968 room (99.85% usage). TMSA and
schedule reconcile; no IR cap relief. Both FS entries have injury rows
(Chuck Clark and Brian Cook); the applicable native group minimum has
PPIA=1. There are 34 FS free agents without injury rows, best OVR 73.
The minimum relevant service floor is $938,100; it does not establish
the native first-year charge, since a backloaded first-year slot can
differ. FAPL is empty. Owner flags show CPU assistance is enabled. The
earlier static trace identifies a user-owned-club room check, but this
save does not prove actual candidate-specific costs or branch outcomes.
User's B.J. Hill release (74 OVR, $12.98M current charge, $3.66M remaining
bonus) permitted advancement; projected room before any replacements was
$13.45M, and four healthy DT remained. The release's exact subsequent
native ledger movement requires a post-release snapshot. This is a
specific tight-room case, not evidence against league-wide underuse.

Controlled follow-up (not yet run)
---------------------------------
1. Preserve untouched inputs, pinned runtime/template, 6% cap and price
   growth, rookie scale, draft/progression settings, and transaction seed
   if verifiable. Compare the opening imported schedule to native new
   veteran contracts at matched OVR/position/service/age/term/role.
2. On disposable copies, capture before re-sign, after re-sign,
   before/after FA, draft signing, Camp, Reg and Post. Log actual offers,
   asks and selected branch, PESA/PEBO/PECL/PECS and signed terms/slots,
   signing-year cap, owner/CPU management flags, cuts, refusals, trades,
   and departed-player penalties. Track rookie initial signings separate
   from later FA deals. Reconcile team ledger at every checkpoint.
3. Distinguish candidate hypotheses: (a) constant cap-normalized asks
   and terms but vintage discount, (b) lower comparable AAV at
   inception because of pricing or actual negotiation, (c) fewer
   high-cost renewals because of roster turnover or early-extension
   choice. A pricing change requires branch-level evidence of lower
   signed AAV relative to comparable asks before and after inflation,
   plus a 15-/30-year sensitivity that does not worsen affordability.
4. Reproduce the exact Week-8 warning from untouched copies: capture
   native grouped eligibility/minima, each required candidate's actual
   first-year charge, cap available, owner flags and skip/refusal reason.
   Verify whether every eligible offer exceeds room or a cheaper
   candidate is excluded by logic. Compare identical baseline attempts;
   only if separately authorized, reproduce the single legitimate
   roster cut on a separate copy and reconcile current and following
   penalties. No cap bypass, price/floor edit, artificial reserve,
   silent cuts, or save mutation is part of this diagnostic.
5. Distinguish a native price obstacle (all valid replacement charges
   exceed verified room), a market-selection bug (affordable eligible
   candidate filtered), a roster-assistance route bug (legitimate release
   blocked), and an availability-classification problem (native injury
   logic disagrees with apparent deficit). Fix at the verified source,
   then retest against both the same incident and multiple seasons.
   Require no cap-blocking manual intervention (RUN-01) without masking
   CAP-03, no new roster shortages and no worsening late CAP-05.

No game, installer or live simulation changes are authorized by this study.

Native route follow-up (Trial65 pinned runtime)
----------------------------------------------
Run:

    python -B contract_economics.py --run all
    python -B native_finance_trace_plan.py
    python -B -m unittest -v

Renewal cells are now annualized across their complete periods: 2027-30
(4), 2031-35 (5), 2036-40 (5). Counts themselves are not divided. Opening
2026 is not an observed signing period. All 90 saves passed hash validation
again; finance regression suite 20/20.

Early-extension route. Patch 6 live-contract pass 734700 has SQL filter
PCPH != 0, PCYL >= 1, PFHO = 0. 734806-73481A skips remaining term below
half. 734955 sends an automatic renewal quote and 7349D2 evaluates it.
734A33 compares the existing PCSA with proposed first hit including old
bonus carry; 734A55 -> 734670 -> 733E50 commits only when strictly cheaper.
The separate normal review 734B30 queries PCYL = 0 OR PFHO = 1, sorts
holdouts and term/importance, then requests quote at 734EF8, accepts or
rejects at 734F45 and commits at 7351E3 (tag/release alternatives exist).

All 1,793 early-extension proxies across the three careers had lower
new first hits than their prior scheduled next hit. Trial65 613/613.
Only 200/613 saved relative to both prior current and next hit; comparing
only against prior Post PCSA misses the actual offseason rollover.
Trial65 no proxy had an already observed holdout, or less than half its
term remaining after rollover; three had personality zero in prior Post.
Trial54 also had one under-half-term proxy after rollover. These exceptions
are reasons not to claim every observed replacement came through 734700.
Same-team release/re-sign and intermediate holdout/term changes are unknown.

Trial65 veteran early-extension proxy economics, normalized to signing cap:
period       n    old next hit    new first hit   savings/team/year
2027-30     232       4.399%           3.759%           1.160pp
2031-35     208       3.302%           2.885%           0.542pp
2036-40     170       3.407%           3.014%           0.418pp

The stock savings-only route is consistent with the data. Its observed
savings decline rather than increase as the franchise matures, so it is
not a demonstrated cause of progressive underuse. Its matched lower late
AAV may reflect cheaper inherited schedules/selection, not declining
native offer prices. Preserve ordinary and early renewal separation; do
not raise the whole salary curve because early extensions are cheaper.

CIN legal price bound. The exact Trial65 week-8 save has 34 noninjured FS
pool players; min applicable SAYP.SMID is $938,100. Both club FS have
INJL > 9 (28,36). 6F62F0 checks INJY presence, 6F6C00 reads INJL/INJT,
and lengths outside 1-9 take the default factor 1.0; 6F5CD0 returns class
0. In 6E9420 this is counted unavailable (only class 1 is skipped; no
PLIA rows). So FS deficiency versus PPIA=1 is genuine.

The actual FAPL quote set is no longer in the incident file. However:
- 72C500 calls 72AB70 to make ordinary FA asks. 72ADEE calls final
  705320 clamp after term/bonus adjustment. 713D30 rounds the service
  floor to native $10k units, and 705320 bounds total >= floor * term.
- 704D30 builds a growing base schedule with geometric ratio
  1 + 1.5 * min(0.2, bonus / total). It stores the first base payment
  using nearest-integer rounding; 704E60 allocates integer bonus / term
  per year. 706EC0 calculates the first active cap hit from these slots.
- The offline lower bound permits any 1-7 year contract and any bonus
  proportion, including impossible-to-negotiate combinations. It even
  uses a floor of 93 units instead of actual rounded 94, and makes
  conservative floating-point/rounding allowances. Finite low totals
  are exhausted and greater totals bounded by ratio intervals.
  Minimum first-charge lower bounds by term in $10k units:
       1:93  2:83  3:74  4:66  5:59  6:53  7:48
  CIN rounded cap room is 47 units. Therefore no normal legal FA quote
  for any of these FS can fit at the captured ledger, assuming the
  pinned clamp/schedule execute as verified statically. This is a
  stronger result than comparing room against the one-year floor alone.
  It does not establish which candidate native ranking considered.
- Enabled RookieScaleTrial ClampHook delegates to stock from 72ADF3,
  not draft UI caller 563475. Its other intercepts are draft-only;
  no installed source evidence of ordinary FA floor/term override.
  InjuryCapGuard intercepts stale IR membership inside 6EA210, after
  weekly control-mask price rejection; not a pre-selection discount
  or additional entitlement. Specialist maintenance addresses surplus
  K/P, not FS. MarketPriority's reserve analysis is offseason UFA-only.
- 6EB514 ranks PSRR within room, 6EB585 falls back to cheapest PECS
  without a price ceiling, then 6EB5AD/6EB5CC discards an over-room
  candidate if the CFUC mask bit is set. 6EB6A2 cap-relief planner is
  downstream of that gate. 777B37 checks the unresolved position's
  FA count, not its prices; nonzero count produces the 0x6D active
  warning for the applicable ownership/automation flags.

Disposable observation-only trace (not launched)
------------------------------------------------
native_finance_trace_plan.py reproduces the legal affordability bounds,
compares all 10 historical Trial65 run/runtime pins, and emits the exact
native VAs/RVAs, original capture bytes, field descriptions and input
SHA-256 in Model Outputs/Veteran Economics/native_finance_trace_plan.json.
All 10 pins matched when inspected. Static capture was independently
hash-verified, not assumed identical to currently loaded process memory.

After the active A/A run is closed, copy archived CapWarning2027Week8.fra
AND its matching .fra.progression companion to uniquely named disposable
trial saves under the existing Saves/Saved and Saves/Progression layout.
Hash both sources and both copies; do not overwrite the original or
current A/A saves. Confirm the exact game/runtime pins before loading.
For early extension, use a separate copy of archived Post2031 plus its
progression companion; save opening roster and ledger snapshots before
and after the offseason re-sign processing. Do not change management,
prices, roster policy, cap or injury settings.

Set observation-only breakpoints (or a separately built diagnostic
hook if the debugger cannot collect efficiently) at the exact listed
call sites. Validate the original instruction bytes or existing native
trampoline on the actual process before arming. Scope observations to
CIN in the incident and a small cross-position sample of renewals;
do not patch jumps, override returns or call game functions from probes.
Record ordered candidate IDs, group/room, selector request and result,
quote total/bonus/term, native first hit, interest/morale rejection,
CFUC bit, price rejection, possible downstream relief request/result,
commit, and warning code. Use bounded capture to avoid materially
changing game timing. Read outputs only after the game is paused or
at a settled save; no automatic input or repeated diagnostic callbacks.

Pass criteria:
1. Same incident ledger and both FS unavailable; native quote first hits
   exceed 47 units; observe correct stock over-room rejection or another
   explicitly recorded reason before warning. No new signings/cuts,
   no cap repair/waiver or rule change in the control. If this save
   instead resumes naturally, report it rather than force a warning.
2. On actual early- and normal-renewal paths, route tag from native
   caller plus accepted quote and old/new scheduled charge. Early pass
   must show strict first-slot savings including old bonus carry.
   Demonstrate actual accepted ask versus signed terms; compare
   like-for-like cap ratios in the separate normal route.
3. On shutdown, detach observation breakpoints only, close the disposable
   session, verify all 10 installation hashes and untouched source
   save/companion hashes. Retain test copies/logs under the authorized
   project research path. If a diagnostic runtime is later authorized,
   preserve exact original DLL/build receipt beforehand, test only on
   disposable branch, restore and hash-check before any other test.

No reserve, cap inflation, salary edits, candidate acceptance changes or
new permanent installed files are proposed. The affordability observation
already argues against a hidden cheap FS in this incident; live follow-up
is still needed to prove the exact native cause of why no relief was
attempted, and whether that reflects the intended human-club control
policy rather than a logic defect.

Executable live observer (exclusive session only)
--------------------------------------------------
The optional native_finance_live_probe.py uses WOW64 hardware execute
breakpoints at four pinned instruction addresses, no code changes,
WriteProcessMemory, injection, or runtime/file modification. It attaches
to an existing validated mainapp.exe PID only. Requires access to the
same-user 32-bit game process from 64-bit Python. Existing breakpoints
are rejected. Restores each original hardware debug register and drains
pending trap events before detaching; DebugSetProcessKillOnExit(FALSE)
prevents terminating the game as a normal debugger teardown side effect.
It does not launch Madden or drive UI.

After the root/operator has closed other test runs and obtained exclusive
control, copy CapWarning2027Week8.fra and the matching .fra.progression as
FINW8A.fra under Saves/Saved and FINW8A.fra.progression under
Saves/Progression. Never overwrite existing saves. Load that disposable
franchise through the ordinary game UI. Verify it is at Week 8 and that
the active save name is FINW8A. Execute from Salary and Cap Model:

    python -B native_finance_live_probe.py --pid <mainappPID> --seconds 90 --label Week8ObservedA --disposable-confirmed --disposable-save FINW8A

The tool checks both original and cloned save/companion SHA-256, exact
image path, all ten Trial65 archive/runtime pins, capture SHA, and each
live code signature. If any fails, it refuses attachment. It records
read-only register/stack state to the new ignored JSONL file in Model
Outputs/Veteran Economics. Wait for its ready event before pressing
Sim to reattempt the Week 8 action. Stop automatically at the CIN
0x6D active warning or 90-second timeout; bounded observation of only
the price gate, controlled rejection, relief dispatch and warning.
A newly occurring different shortage or natural advance is evidence,
not a reason to force the expected result. Preserve logs even if no
warning occurs.

The archived incident was captured AFTER the original warning but
BEFORE the user's release; it is not guaranteed to replay the same
pending action when loaded. This trace is an observation on a disposable
copy, not proof of an identical RNG path. If no native event repeats,
the static proof and captured ledger remain the principal result.
After detach, verify the log's restore event has no failures and
detached event, then verify the original save/companion and installation
hashes unchanged. Do not terminate the debugger while attached.

An initial synthetic timeout test exposed a pending-trap race. It was
corrected by draining owned queued hardware exceptions after restoration.
The retained synthetic fixture exercises one and four concurrent
hardware sites, new worker threads, warning-style event-triggered
detach, no-event timeout, and timings near racing breakpoints. All
subsequent tests returned the exact expected call counts and exit 0.
Reproduce explicitly from an x86 developer prompt, with the source
path absolute or relative to the destination:

    cd "Model Outputs/Veteran Economics/HardwareProbeSmoke"
    cl /nologo /W4 /Od /Fe:native_finance_probe_smoke.exe "../../../native_finance_probe_smoke.cpp"
    cd "../../.."
    python -B native_finance_probe_smoke.py

The runnable smoke fixture is research only and not installed. It is
never executed by the normal finance unittest suite or in a live game.

Live observation attempt result
-------------------------------
FINW8A exact Week 8 clone and companion were created and both copied hashes
matched the pinned source. The in-game File Management confirmation named
FINW8A, then displayed 2027 Week 8 Bengals vs Titans, unsimulated. All
10 Trial65 installation pins and four live instruction signatures passed
pre-attach. Windows DebugActiveProcess refused attachment (WinError 87).
Independent read-only CheckRemoteDebuggerPresent returned TRUE for the game
process: it already has a debugger. No second debugger can attach safely.
The observer did not reach ready; no simulation click was sent. The game
was quit without saving, and we did not attempt to detach or bypass its
existing debugger. The exact live candidate/relief/warning branch remains
unobserved. Logs Week8ObservedA.jsonl and Week8ObservedA-console.txt are
retained in the ignored research output. Static affordability proof and
archived roster/ledger observations remain the basis for conclusions.
