Madden 2005 defensive coach strategy
====================================

Question
--------

Do the head coach's run/pass defense slider (COCH.CDTR) or defensive
conservative/aggressive slider (COCH.CDTA) change the plays called, or
the outcomes of played games and Quick Sim? This research concerns the
US PC Patch 6 executable used by Madden NEXT 27.

Findings
--------

Mode                     CDTR                         CDTA
Quick Sim                Loaded, converted            Loaded, converted
Quick Sim event selector Zero reads in probe          Zero reads in probe
Played-game record       No CDTR loader identified    Loaded as raw 0..100
Played-game rule VM      No mapped CDTR operand       Zero operands in all 10 entries
Manual play selection    No slider dependence found   No slider dependence found

Quick Sim and franchise simulation

- The simulator registers 408580 (setup), 40A870 (step) and 4041E0
  at 611606, 63720C and 66F3B3 through 745080. Setup calls 408310 for
  both teams. SQL 80A840 reads COCH by TGID and COPS=0 (head coach)
  and loads COTR, COTA, CDTR, CDTA and CRBT. There is no coordinator
  fallback in that query.
- CDTR is written at 40843B to team+58h as 256-A(p). CDTA is written
  at 40845F to team+5Ch as A(p), where A(p)=floor((255*p+99)/100)
  on supported 0..100 inputs. Team stride is 251Ch. The x86
  conversion produced the following exact values in isolated memory.

  Stored slider         0    25    50    75   100
  CDTR run weight     256   192   128    64     1
  CDTA value            0    64   128   192   255

- 40A896 calls 4076B0 for event selection and 40A8BC calls 40A6A0
  for resolution. Pass dispatch at 40A7AA calls 409400, and rush at
  40A7B5 calls 40A570. The traced ordinary down, scoring-zone,
  short-yardage and conversion choices use the offense's COTR (+50h)
  or COTA (+54h) and situational state. The native selector probe
  crossed both five-tier defense sliders, both offense/defense side
  assignments, five situations and 256 deterministic draw settings.
  It made 64,000 comparisons to matched 50/50 and found zero reads
  of either field on either team and zero event changes. COTR
  changed first-down run/pass and COTA changed one-/two-point choices
  in positive controls. The following are synthetic draw counts
  out of 256 for one side, with offense COTR=55 and COTA=75.

  Situation                  Native events and counts at every defense tier
  Early first down           116 pass, 140 rush
  Early third and long       231 pass, 25 rush
  Scoring zone               121 pass, 135 rush
  Short fourth down           96 pass, 160 field goal
  PAT after score            235 PAT, 21 two-point attempt

- The static core scan from 403000 through 40A900 found no semantic
  read of either team member. No literal reference to the four
  absolute team-member addresses appeared. Watch the base register:
  408559 writes [ESI+5Ch] while ESI is biased by +24h. That instruction
  clears team+80h. Nearby +30h/+34h reads at 40946D, 409A33 and
  40870E are native team ratings TRDB/TRDL from SQL 80A8D0. The read
  hook covers the real addresses even if a tested branch aliases
  them through another register.
- Quick Sim directly chooses and resolves events. The trace does
  not establish a separate named defensive playbook call for every
  simulated snap. No defensive-slider input to pressure, sacks,
  coverage, rushing efficiency, takeaways, yards or points was
  established. The isolated test executes event selection only.
  Whole-game outcome resolution, rare indirect consumers and all
  patched runtime branches remain outside this test.

Played games and manual selection

- 517680 resolves the current offense and opposite defense by side
  and roster team. It queries the head coach, initializes a fallback
  of 50 and stores CDTA as the signed word at record+3Ch (slot 30)
  at 5177F5. COTA is at +3Ah (slot 29). Callbacks 517B80/517BD0
  use the loader on modes 0 and 2. No corresponding CDTR request was
  found in the played record loader.
- CPU defense entry 0 at 44CDF6 calls 518940 when the control check
  at 44CDE3/44CDEB permits CPU selection. 44CCAB and 44CE58 are
  additional contextual selection routes. 518982 evaluates the
  resource's defense entry in native VM 5180B0. 5185C0 dispatches
  decoded type and category/play through callback 517EA0. The
  category route at 517EEF calls 514270 and then 580CD0, using the
  side's loaded playbook. 580990 builds the group candidates, with
  the choice proceeding through 580C62 and 580C71..580CB2.
- The member-44h census decoded 1,117 instructions over the five
  stock defense entries, with zero CDTA or COTA operands. Across
  all ten stock rule entries, all 58 aggression predicates read
  offensive COTA. Four raw 9Eh bytes resemble a CDTA operand, but
  each belongs to a sound ID. The native VM probe compared output
  type, sound and selected category/play over all five defense
  entries, all five CDTA tiers, 45 situational combinations and
  false/true playbook-query returns. Across 2,250 calls it observed
  zero CDTA reads and zero output changes. This verifies the
  earlier finding for the stock played rule tree. It covers the
  actual native VM and its selected category/play operands, with
  the external playbook-query callback stubbed.
- At 5189AE the program copies the whole context, including CDTA,
  so that copy alone does not demonstrate that football logic
  uses it. The earlier direct-call review found immediate
  consumers of the returned result words and no semantic reads of
  the copied aggression. A manual selection may supersede the
  CPU or coach-assisted choice. There is no evidence here of an
  effect on manual controls or in-play defensive player AI.

Separate controls and UI

- CDTY is a separate base-front setting. Quick Sim calls 514C70 at
  4081FD. Its helper 709200 reads CDTY and distinguishes values
  below 50, which reaches a different defensive personnel setup.
  Played defense weighting at 51A5B0 queries CDTY via SQL 814308
  and combines it with opponent/play context. Changing 4-3/3-4 can
  change personnel or weighting and must be controlled separately.
- CPID and CDID are offensive and defensive playbook selectors.
  SQL 858068 and callers 70797E/707A1A provide head-coach defaults
  where the caller supplies playbook sentinel 3Fh. The played
  selector uses the loaded book's group and play records, so book
  selection can alter available formations, calls and weights.
  The CTCI template path also copies CPID/CDID and sliders to COCH
  at 56DCA0. Templates and coach creation are persistence paths.
- Team Management text at 5588B0 queries both defenses and offenses
  but reloads COTR and COTA at 558A53/558A5A for the defensive
  label branch. The resulting defense descriptions come from the
  offensive slider bins. This stock label bug has no demonstrated
  path into play selection. See Build Output/Coach Philosophy
  Display Review.md for label and data examples.

Previous seasons and statistical limits
---------------------------------------

The prior 2_CoachA/B crossover used one 32-club full factorial per
arm and complementary assignments for COTR, COTA, CDTR, CDTA and
CRBT. The recorded pair covered 272 matched games and 544 reconciled
team-games per arm. CDTR was 35/65 and CDTA 35/85. The documented
offensive positive control, COTR 40 to 65, shifted pass-play share
by +23.06 percentage points (clustered SE 0.34). See Technical
Guide.md, "First coaching crossover" and "Coach crossover results
and native data consumers." The published table does not supply
the opponent-defense coefficients.

The four named crossover files could not be located in the current
save directory or loose files under F:/Madden 05. The nearby archive
Run-20261219-203935-15711 uses slot ProgCareer27 in its current
metadata, but its Reg2026/Post2026 COCH rows contain CDTR 43..58 and
CDTA 55..90, outside the two crossover treatment sets. The slot name
therefore cannot identify the historical B arm. A read-only check
of the retained T76ModerateA 30-season run found CDTA=50 in all 32
head coaches in both Reg2026 and Reg2055. CDTR was 43..58 at opening
and 26 of 32 were at 50 in Reg2055. These archived exposures cannot
give a causal estimate for either slider, and no defensive stat
coefficient is reported from them.

Relevance and remaining work
----------------------------

The evidence supports keeping the existing defensive slider values
as they are. CDTA is database/UI-wired and unused by the traced
played rule tree and tested Quick Sim selector. CDTR is database/
UI-wired and loaded in Quick Sim, with no gameplay consumer
identified. Use these scoped findings when interpreting coaching
screens or considering new tuning. A complete absence claim would
need native watchpoints during both event resolution and selected
played snaps, with the current mod runtime active.

If Jacob authorizes a native check, start with a single disposable
matched game before committing to season simulations.

1. Name a parent, Defensive Strategy Week 1 Control, from a single
   untouched test save. Pin its save and paired progression state,
   current mainapp, data, MaddenMods.dll and MaddenMods.NEXT hashes.
   Clone into the 50/50 control and four additional tiers per
   factor (0/25/75/100). Change only the tested defending club's
   COPS=0 CDTR or CDTA in each copy. Keep the other defensive
   field at 50. Verify the diff and loaded values. A 5x5 crossover
   is useful only if a separate trace suggests interaction.
2. Hold opponent and own offensive sliders, coach identity and
   ratings, coordinators, CPID/CDID, CDTY, roster, depth charts,
   settings, controller assignment, venue and opening injury state
   fixed. Repeat 50/50 reloads to determine whether native game
   seeds repeat. Pair by seed if controllable, otherwise randomize
   arm order and block by fixture and independent replicate. Swap
   home/away and repeat against different offensive tendencies.
   For manually played snaps use the same opponent formation,
   personnel, selected offensive play, down/distance, clock and
   score. Run CPU defense and coach-assisted/manual routes as
   distinct samples. Record injury/depth changes, retain all games
   in the primary analysis and report a healthy-lineup sensitivity.
3. Watch the two 32-bit fields after setup separately for each
   team through 4076B0 and the native resolution routines. Record
   code address and operation, separating context copies from
   decisions. In played games watch +3Ch through VM and result
   consumers. Record actual defensive group/play ID, formation,
   rushers/blitz, coverage and pressure by matched snap. Use COTR
   as the Quick Sim positive control and a documented defensive
   playbook change as a separate played-call control. Compare
   0/100 first and run the intermediate arms if the read trace
   leaves a behavioral question.
4. For Quick Sim collect both sides' SCHD, BTES, BOFF and BDEF rows
   by season/week/game/team and reconcile them. Measure opponent
   pass share with sacks included in dropbacks, rush attempts,
   completion and yards per pass attempt, yards per rush, sack
   and interception rates, fumbles lost, total takeaways, pass
   and rush yards, plays and points allowed. Include third-down
   and red-zone outcomes where available. Keep pass and rush
   yards separate and identify gross vs net passing yardage.
   Report paired changes from 50 and 95% intervals by tier,
   blocking or clustering by game/fixture and replicate. Set
   equivalence margins and replication count from 50/50 variation
   before interpreting a null result.
5. Use SIM-01, SIM-02a/b, SIM-03a/b, SIM-04a/b, SIM-05a/b,
   SIM-06, SIM-07a/b and DEF-01/02 as existing audit context.
   League bands are guardrails for a later league run. Keep the
   audit's existing definitions and targets. Keep the result as
   research unless a specific effect is reproduced and accepted.

Reproduction
------------

From the repository root run under Python with Capstone and the
existing Unicorn supplied to the Native Research tools.

  python -B "Franchise/Sim Stats/inspect_defensive_strategy.py"

This research script uses the project hash-checked native.py and
inspect_coach_rules.py. It writes no output files and only executes
bounded x86 routines in isolated Unicorn memory. Expect the exact
five converted tier rows, zero CDTA operands, 2,250 invariant
played VM calls and 64,000 invariant Quick Sim comparisons. Quick
Sim stubs the RNG and the down-attempt stat sink. Its repeated
quantile draws isolate input dependence and do not model the
native random stream or represent league frequencies.

The installed mainapp.exe SHA-256 matched the Patch 6 pin
d809321038aefa0e0ceba439475820293f5dc17a5096a52d4f0e5dd4f133cfeb.
The installed data0/GAMEDATA.dat matched stock SHA-256
17b53274d0ac18a31be6282fa8412a4eef9c11d89123e6a4b59b8d6ea97cd8e6.
The captured native image and member 44h are verified on import.
For native function disassembly and earlier coach-script traces,
see Database/Research/Coaches/Coach Aggression.md. For save field
definitions and reconciliation, see Prediction Model/extract.py
and read archive members in memory with the existing db_reader.

No native franchise run was performed. The test installation,
saves, runtime source and staging were untouched.

