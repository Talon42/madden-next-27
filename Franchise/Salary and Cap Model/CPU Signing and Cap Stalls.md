# CPU contracts and Cincinnati's cap stops

## Verdict

* **Below ask** — No downward bargaining loop found. Automated renewals request the native quote. Ordinary fills take the stored quote or try another player. The offseason CPU opens at the stored ask and can bid up against a leader. The manual offer evaluator and the CPU bid generator are different decisions.
* **Priority** — Position shortages, then a filtered choice by value, quality and price. Optional upgrades have a separate route. The cap warning alone cannot distinguish an unaffordable pool from a filtered-out alternative.
* **Coaches** — Yes for automation and candidate order. There is a concrete personnel-weight calculation. No demonstrated playbook, scheme or play-calling slider multiplier on the offer.
* **Reserve** — Worth a controlled test. Scheduled surviving contracts left $129,847,760 before new decisions. Camp had $277,760 and a missing tackle. A different center decision could have covered the observed tackle and quarterback charges. Whether that choice was optional at the time is unresolved. Camp was already too late to save the money.

## Evidence boundary

**Code** means static analysis of the US Patch 6 x86 gameplay capture at image base 0x400000. Addresses below are hex VAs, subtract 400000 for RVAs. Function descriptions are analytical labels. I followed query arguments, comparisons, calls and result writes. **Trace** means an existing log or operator observation, not an inferred execution of a static branch. **Save** means a checkpoint measurement. **Unresolved** includes all unobserved bid histories. No game launch, memory edit, new simulation or configuration change.

The installed mainapp.exe SHA-256 is `d809321038aefa0e0ceba439475820293f5dc17a5096a52d4f0e5dd4f133cfeb`. All five pins in Simulator/Run Data/Runs/Run-20261221-105150-228341/run.json match the test install, including MaddenMods.NEXT `ca4700c4decb5bc6374824e18d4c2cf5c14c315676022e896c9075cce1da2984` and data0/DB_TEMPLATES.dat `a9c4e949bd361278ec3de75c07ee0d5af0cdf0df19118d7ce92beba61c570f4c`. Current MaddenMods.dll is `66c9aa15e429bc409833a380fd5f5e4f502bd7d625f07e0876ae39d0ebd2dd43`, not independently pinned in that journal.

The instruction source is Gameplay/Kickoff/Research Captures/kickoff-before.text.bin SHA-256 `71629155da1f3f07d1f9d0698216883abcb178c61fa063d21dc652f4e7d8e208`, mapped at 401000, with its .data.bin at 894000 and installed query strings. All eight RookieScaleTrial.cpp guard sequences match at 72EFF0, 570CD0, 705320, 5636A0, 704C90, 6B5EB0, 704D30 and 72E750. This supports the address mapping, not byte identity of every live instruction or proof every branch ran. Use installed DRPS, not stale initialized values in capture RAM.

**Overrides and trace.** MaddenMods.log reports the drafted rookie scale and owner cash module active and specialist maintenance and market protection armed. Budgets/Source/RookieScaleTrial.cpp intercepts selected drafted calls, fixes four years and slot terms, and checks annual base floors for service 0–3. OwnerCashTrial.cpp changes owner accounting and formatting. I found no replacement veteran bid or cap test there. Depth Chart/Source/SpecialistRosterTrial.inl hooks 6E9DA0 and 6E97E0, sweeps eligible extra K/P before native cuts and on weekly paths, guards 44, and protects specialist supply during pool cleanup. Its reserve counts people. Schedule/Source/FullbackMinimumProbe.inl guards the zero denominator at 6EA069. The installed fullback minimum is zero. Tendency changes can feed PTEN, which the ranking code reads. Older paired saves below have different pricing and rookie context. Do not transfer their dollar levels or assume the retired QB curve is active.

## Paths confirmed by code

| Route | Selection, offer and acceptance | Affordability, retry and commit |
|---|---|---|
| CPU veteran review | 735340 → 735280 iterates clubs with holdouts or expired deals. The output pointers at 7352CC put CFRP in the tested slot and CFUC in the argument passed onward. With CFRP=1, 734700 precedes 734B30. Otherwise 732FD0 releases expired players. | The first pass can release or replace still-live contracts. The second handles expiring deals and holdouts. This is material even before UFA. |
| Live-contract pass | 734776 selects PCPH≠0, PCYL≥1, PFHO=0 with cap enabled. Skip if less than half the term remains. Below both PCPH-indexed PLPL and OVR thresholds, price the outside alternative via 72AB70. Otherwise ask 733360 and evaluate 732F30. | 7348D0 can release if current hit exceeds quoted first hit plus applicable remaining bonus. Rejection can release at 734ACF. Accepted and strictly cheaper after old bonus carry → 734670 → 733E50. No saving can leave the deal intact. |
| Expiry and holdout pass | 734D00 sorts PFHO descending, PCON ascending, PIMP descending. 734EF8 requests automatic bonus and term from 733360. 734F45 tests that offer with 732F30. | Failure can lead to a one-year zero-bonus tag via 7332B0/7346A0 for OVR≥88, no holdout, no prior team tag and the qualifying rejection flag. Otherwise release at 7350AB. Pass → 7351E3 → 733E50. No progressive discount or ordinary rejection raise here. |
| Offseason UFA | 72CD80 resolves outstanding offers and then visits teams in TMSA-descending cursor order. CFFA and FATM.STDO gate participation. 72A620/72A250 choose a target. 72D4FA copies the ask if FABD=1023, else 72D53F calls 72AB70 for a counter. 72BA40 validates through 72B430. | PSTA and FAPL hold pending offers. Up to five successful processing iterations per club per pass (72D454/72D587), with further target searches and a stop flag if exhausted. At resolution check first hit, make cap room if allowed, then check the 55 limit. 72CCE0 → 72C170 commits. 72C090 handles failed outcomes. |
| Optional weekly upgrade | 777659 tests OIMR and a caller flag, runs 6EFDF0 and clears OIMR. CFFA-enabled clubs with neither need result set can use 765E20 and a depth-based threshold scaled to 110% at 6F00ED. | 6F015E passes room and a quality vector to 72B140, skips zero room, checks count <55, and signs at 6F0211 via 72C170. No cap-clearing call on this branch. This is a separate place to test a preference. |
| Preseason and regular fill | 7775D0 checks teams. 71FC20 checks schedule, CFFR and TFCR then TFCA, calling 6EAFC0 with modes 0 then 1. 6E9420 counts, 6E9CC0/6E9A40 form masks, 72B140 selects and tests the quoted contract. | 6EB63B can make a roster slot, 6EB6A2 can seek cap savings, 6EB6DD commits via 72C170. A failed candidate can enter the exclusion list at 6EB72B. 777A9A/777AEB recheck needs. |
| Injury replacement | Injury processing at 6F730C/6F7542 writes INJY, reruns 6E97E0 and can set TFCA. The active-shortage pass uses injury-adjusted counts. | Same fill and signing machinery. 6EA210 can first move suitable injuries to IR, then seek releases. No separate injury discount or cap exception found. |
| User club CPU Sign | 660492–6604C1 saves CFFR, enables it, calls **71FC20** and restores it. This shares the automatic dispatcher, but retains user control. | The CFUC mask can veto an over-room fallback before 6EA210. The exact UI event at each historical stop was not instruction-traced. |
| Manual screen | 562654/562773 obtain quotes. 562270 dispatches a submitted offer to 733D70 (renewal), 72FAB0 (draft) or 72BA40 (FA). 733950 checks a submitted renewal, recomputes a term/bonus-specific demand, then checks morale and interest. | 733D70 replaces PLRS for eligible result codes 1–6. 561D65 → 735400 → 733E50 commits. FA uses PSTA with market-state checks. 561DAB → 72CCE0 is the UI-side commit call. A user can edit and resubmit. |
| Draft and restricted | 73040F automatic draft quote, 72F770 manual validation. RFA 74E840 reads coach flags and depth, uses a separate offer track. | Draft shortfall → 7304A4, roster slot → 730507, commit → 730543. RFA 74DFA0 branches to release/new club via 72C170 or incumbent via 734670, with pick handling. No inference of veteran acceptance from these paths. |

## What a player costs

**Code.** Native units are SAMU dollars. For this run SAMU=10,000. Use integer arithmetic unless noted.

```text
floor = (SAYP[min(PYRP,18)].SMID + SAMU//2) // SAMU       # 713D30
cap   = (SLRI.SCAD + SAMU//2) // SAMU                     # 713CD0
total = clamp(total, years*floor, years*annual_ceiling)   # 705320
bonus_limit = max(0, min((40*total+50)//100, total-years*floor))
bonus_limit = (bonus_limit//years)*years                  # 704C90
first_hit = PSA[0] + PSB[0]                              # 706EC0, index 1
```

This bounds the generated contract total and bonus. It is not a universal minimum PCSA. 704D30 spreads total less bonus over geometric weights starting at 1 with ratio 1 + 1.5 × min(bonus/total, 0.20), using floating point, rounding earlier slots and leaving the remainder last. 704E60 uses integer bonus/years per slot. Signing bonus is included in PTSA. A multi-year deal can start below the service floor. A higher bonus can even reduce year-one cost.

* **Ask.** 71DA60 groups position. 713EF0/714060 load SADP by group and SRRI. 705030 interpolates salary and bonus anchors between ten-rating steps starting at 30, applies percentage multipliers, uses service floor and ceiling, and adjusts base by twice the annual bonus shortfall or excess (70525B–705298). 704EB0 supplies automatic bonus. A 99 rating can trigger recalculation from attributes via 70A750. 729C10/7046C0/73D100 use position, OVR and PCPH for term choice. The unrestricted fallback gives 1 year through 59, 2 through 74, then 3. 72B046 and 7335D5 adjust off-preferred lengths. I found no independent PAGE input in these two core quote calls. The saved current bands and SAYP already reflect inflation. Installed SAYR has 6% salary and cap entries. 713550 reads SAYR at 71357B and updates SLRI at 7136B1, SADP at 713809 and SAYP at 7138E6.
* **Incumbency.** 733360 reads old terms, holdout, timing, PPBS and team context. 733697 tests ROST or phase 25 at ≥40% of the schedule before a team-dependent adjustment. PPBS presence takes a 110% branch. The other live/holdout branch can raise annual total to at least 115% of old annual total and auto bonus to at least 110% of old annual bonus before bounds. At 734E49, CFUC=0, PYRP≥2, PIMP<85 and PFHO=0 permit a draw from 6F1130(1,101) against a PCPH byte (4/6/8 in the capture, strict less-than). ROST also gates a joint low PLPL/OVR skip (49/85, 59/80, 69/75 by PCPH). This draw changes consideration, not the accepted dollars.
* **Acceptance.** 7371A0 indexes PSIN by PCPH and OVR groups <60, 60–69, 70–75, 76–81, 82–89, ≥90. 7380CF loads PSMM and PSMI. 732F30 requires PMOR≥PSMM and interest≥PSMI. 72B140 checks morale when PPTI matches the team and checks interest on the quoted offer. 737230 computes a weighted sum across 17 PSFA factors capped at 100. If enabled, SCON priorities get +200/+150/+100 weight. Factor 0 at 735CB0 averages integer percentages of total and bonus versus a fresh same-term quote, with a zero-denominator fallback. Factor 2 at 735DF0 uses PLAY/DCHT competition and player OVR. These are score tests, not an acceptance coin flip. The manual renewal branch at 733C05 rejects below its recomputed demand and can return term feedback. FA validation at 72B6D8 similarly checks a fresh quote on the applicable branch. A different term or bonus can change that quote. **Unresolved** is the exact least acceptable tuple for an individual, including whether a lower manual total at different terms would pass. A score alone does not prove the CPU offers that amount.

### CPU bidding and timing

**Code.** 72C500 builds FAPL for the pool using a calculated rating, 72AB70, and 706EC0. The record contains PESA (total), PEBO (included bonus), PECL (years), PECS (year-one hit) and integer PSRR = rating² / total. A mode byte at E432C9 selects one year versus automatic term in this builder. The flags at 72DAB9 are stored after the build loop, so do not infer a one-year fill from the arguments to 72D7C0 alone. The actual Petersen and Sanders contracts rule out a universal one-year rule.

```text
if no leader: offer = (PESA, PEBO, PECL)
else:                                                  # 72AC8B–72AE97
    try rounded 105% of leader bonus, rounded up to whole term multiples
    require at least one additional bonus unit per year and room under bound
    if feasible: retain leader total and years
    else if leader APY > rounded 130% of ask APY and auto term and years < 7:
        extend one year at integer annual rates
    else: try rounded 103% of total, at least one unit more per year
apply bonus bound adjustment and quote clamp
```

This is the automatic same-term counter branch. If bonus exceeds the computed bound, the quote path first adds excess to total before clamping. The leader can change. 72A45E skips when integer leader APY + 1 exceeds rounded ask APY × (100 + FATM.FASP)/100. FASP is set from payroll order (roughly 33 × one-based rank / club count at 72D2E6), not a cash balance. The conditional draw at 72A44D can skip a controlled incumbent bidder with CFFA on when the challenger CFUC is zero (result ≤33). The check concerns the **leading team**, not necessarily the player's former team.

At 72B99C, higher interest wins, equal interest permits a greater total **or** greater bonus, otherwise status 15. 72BB19 handles displacement. 72CECE–72CF96 decrements FAHD. While positive, an early resolution can proceed for integer APY above floor(1.33 × integer ask APY), or total at least the ask with bonus at least the converted 1.2 × ask bonus. Otherwise the countdown continues. No evidence of systematically reducing the ask for lack of bidders. A lost bid, a delayed decision, a rejected offer and a cap failure are different outcomes.

### Ranking, roster checks and failure

**Code.** 71D7A7 loads DRPS.PPIR and PPIA, exposed by 71DE30 and 71DEA0. In installed DB_TEMPLATES member 9, the 17 PPIR counts sum to 44. In QB, HB, FB, WR, TE, T, G, C, DE, DT, OLB, MLB, CB, FS, SS, K, P order they are `2 3 0 4 2 4 4 2 4 3 4 2 4 2 2 1 1`. PPIA is `2 1 0 3 1 2 2 1 2 2 2 1 2 1 1 1 1`. 6E97E0 records the first short group in ascending order for each test. It compares counts to PPIR, then counts less the injury subset to PPIA. 6E9420 uses INJY and 6F81D0's injury class, with a PLIA exception. An injury row alone does not establish inability to play. The first reported group need not be the first signing.

6EAFC0 shuffles team order (6EB03B), reverses it across rounds and tracks excluded groups/players. 6E9CC0 first checks grouped starter counts from 8D502C via 6E9C70. 6E9A40 then uses PPIR or injury-adjusted PPIA according to the supplied vector. Offseason 72A620 also counts pending bids and uses multiple masks, including a quality comparison to a depth-derived benchmark at 72A395. It does not just take the highest OVR.

**Coach calculation.** 72B15D and 72D3D7 obtain the role-zero CCID. 720D80 reads ODCP. With ODCP=0 as in Camp2032, it loads CPSE.PPIM and CDPT indexed by PDRP. The other branch uses defaults. 72A090 copies these arrays. The SIPS callback registered at 72D72C uses the 8D74C8 field descriptors and writes PWRA at 72A07C. 729FE0 → 703470 supplies a team-relative rating. 7210C0 adds a signed lookup at E43118 indexed by 9×group + 3×CDPT + PTEN, flooring at zero. With E432C8 set, 721090 scales by PPIM/100 with rounding. Example saved CCID 4 has PPIM 87/CDPT 0 at CB and 90/2 at DT. These are ranking inputs, not percentages added to pay. 72A1FC orders by a supplied primary key then PWRA descending, or PWRA alone at 72A212. Exact equal-key database order is unresolved. No direct use of offensive/defensive playbook, COTA or run/pass percentage found in this calculation. A preference table does not establish which candidate it changed in the run.

```text
for need mask in priority order:                        # 6EB38B–6EB5D5
    if cap enabled and room != 0:
        search PSRR (selector 1), PECS <= room, then PWRA tie order
    if no match:
        search PECS (selector 0), then PWRA, without price ceiling
    # 72B140 skips wrong groups, below-threshold quality if supplied,
    # excluded IDs, injury rows, applicable morale and interest failures
    if candidate over room and team marked CFUC: discard candidate
    if no candidate: mark attempted group(s), advance
    if roster count >= 55: try slot cut, refresh payroll on success
    if projected shortfall > 0: try 6EA210, require sufficient relief
    if failed: exclude player and retry where permitted
    else: sign the selected PESA/PEBO/PECL and recount
```

The primary selectors and PWRA secondary sort are explicit. PSRR is the value pass and PECS the cheap fallback. 6EB0BE uses 700C00 to populate the CFUC mask. 6EB5AD–6EB5D1 rejects a hit above room for a marked team. Thus turning on CFFR for CPU Sign does **not** confer every CPU cut permission. At 777B37 the unresolved group is tested against free-agent **count**, not another affordability test. With user and auto flags and a nonempty pool, codes 0x36/0x6D reach 707C40 → 65F7E0 → 8C8424. An empty pool produces position-coded outcomes instead. A cap warning is not proof every candidate failed solely on price. No automatic escape from all filters was found.

**Cap and cuts.** Manual FA 72B637 permits TMSA + first hit ≤ rounded cap when that validation branch runs. Pending offers are not committed payroll. At 72D03A the winning team must cover TMSA + first hit − cap. CFFA=1 permits attempted relief and slot clearing, otherwise a positive deficit or count ≥55 fails. 734B30 and 733950 replace the old hit, adding remaining old bonus divided by new years where applicable. 734700 has the separate savings rule above. No full-future-cap projection, owner-cash veto, or three-deal cushion was found in these checks. Current TCP0 already contributes to TMSA. Equality is allowed in the main current-year comparisons. The hard check uses rounded units, so also audit exact SCAD dollars.

6E9DA0 chooses the largest eligible surplus ratio above 100%, with later group winning equality, scans ascending OVR and skips IR in the examined branch. 6EA210 instead reads injury/IR, cap penalty setting, player hit, quality, PLPL and remaining bonus. It sorts injured hits high first, checks season timing (6EA901), can call 7531A0, then examines surplus releases by relief and further fallback passes. It can prefer a release that saves more even if a cheaper cut exists. The planner only dispatches its queued cuts when the shortfall is covered (6EAF0A). Full tie ordering across fallback passes remains unresolved. 7531A0 sets INIR and subtracts a 702340-derived amount from TMSA. Do not assume every IR move frees an entire signed deal.

72C170 builds PSA/PSB and writes PLAY at 72C32A, then assigns the player through 702160 → 700410, which updates TEAM. 733E50 writes renewal PLAY at 7340CE then TMSA by new minus old at 73411B. 746030 → 745800 moves to FA via 702180, adds remaining PSB including the current slot to TCP1 when enabled (705580), and clears deal fields. TCP1 is not charged again now.

## Worked examples and the actual run

**Save, historical comparison.** Using data.py read_save and tables on paired BeforeFA/AfterFA saves in Run-20261217-223302-30707 and Run-20261218-104021-9377, match POID and names plus unchanged PGID, opening TGID 1009 and FAPL row, ending club 0–31. Across 19 pairs, 2,934 matched signing observations, 871 unchanged total/bonus/term, zero with PTSA × PECL < PESA × PCON. These are repeated observations across builds, not independent players or a current-run acceptance trace.

* In the second run, BeforeFA2027 Damar Hamlin (PGID 122, OVR 86, service 7) had no leader, a $1.52M rounded service floor, $7.65M ask over three years including $1.50M bonus, PECS $2.05M. The no-leader CPU branch would submit that package. AfterFA2027 Tampa Bay held exactly those terms. $6.15M base spread across three years yielded $1.55M first base plus $0.50M proration. No evidence that $7.65M was his absolute minimum.
* Same pair, Jaylon Carlies (536) went from $11.94M/3 with $2.34M bonus to $11.94M/3 with $2.46M bonus. The counter calculation gives round(234 × 1.05) = 246 units, divisible by three. First hit fell from $3.20M to $3.18M. Consistent with that branch, not proof of the number of offers.

**Save, Run-20261221-105150-228341.** CIN TGID 1. All four checkpoints reconcile active PSA + PSB at PCON − PCYL to PCSA, and sum PCSA + TCP0 to TMSA. Dollars below use exact SCAD.

| Checkpoint | Players | PCSA | TCP0 | TMSA | TCP1 | Room |
|---|---:|---:|---:|---:|---:|---:|
| Post2031 | 51 | $397.50M | $4.88M | $402.38M | $1.59M | $693,376 |
| Camp2032 | 45 | $425.39M | $1.59M | $426.98M | $7.35M | $277,760 |
| Reg2032 | 45 | $425.58M | $1.59M | $427.17M | $7.87M | $87,760 |
| Post2032 | 45 | $424.97M | $1.59M | $426.56M | $9.22M | $697,760 |

**Rollover bridge in $M.** Match POID plus names. Advance each unexpired schedule one slot with no other changes. Split by whether the schedule persisted, changed or disappeared. This is an accounting counterfactual, not a timestamped balance.

| Cohort | Count | Post base + bonus | Scheduled next base + bonus | Camp base + bonus |
|---|---:|---:|---:|---:|
| Same schedule | 28 | 148.86 + 41.84 | 171.85 + 41.86 | 171.85 + 41.86 |
| Changed before expiry | 3 | 34.31 + 4.33 | 39.35 + 4.33 | 46.91 + 8.23 |
| Unexpired departures | 9 | 28.94 + 5.66 | 32.77 + 5.66 | 0 |
| Expired, returned | 5 | 99.02 + 6.61 | 0 | 108.07 + 8.56 |
| Expired, departed | 6 | 21.56 + 6.37 | 0 | 0 |
| Incoming veterans | 4 | 0 | 0 | 23.65 + 3.88 |
| Drafted rookies | 5 | 0 | 0 | 7.50 + 4.88 |

$403.073376M cap grew to $427.257760M. Expirations removed $133.56M. The other 40 contracts rose $31.86M in base and $0.02M in bonus to $295.82M. Replace old dead money with $1.59M. That leaves **$129.847760M**, with only 40 players. Subtract $116.63M of returnees (Burrow alone $86.64M), $11.46M incremental for Mims, Langham and Heyward, $27.53M of veteran arrivals and $12.38M of rookies, adding back $38.43M in unexpired departures. Result **$0.277760M**. The nine departed schedules have $6.95M of remaining bonus after advancing. Camp TCP1 is $7.35M. The $0.40M difference is unresolved. Departures do not prove releases or exclude transient deals, trades or retirement.

**Save, individual first charges in $M.** Returning expirations were Burrow 86.64, Lew 11.56, Fairchild 10.30, Knight 6.33 and McPherson 1.80. The changed live deals moved from their projected slots to Mims 21.16 → 25.19, Patrick Langham 15.66 → 17.02 and Heyward 6.86 → 12.93. Those changes added $7.56M of base and $3.90M of annual bonus. The savings-only branch at 734A33 alone cannot explain the increases. Incoming veterans were Wilkinson 14.41, Hughes 6.47, Caleb Rogers 3.46 and Franklin-Mye 3.19. Draft rounds 1–5, each pick 28, were Calvin Rogers 5.29, Douglas 2.39, Nelson 1.71, Armstrong 1.54 and Johnson 1.45. The largest unexpired departures by projected charge were Lawrence 18.79 and Strickland 8.16.

**Trace and save, failed fill.** Camp role-zero COCH for CIN had CFUC=CFFR=CFFA=CFRP=1. Camp had three tackles against four, three centers against two and four DTs against three. Frank Petersen (RT 73, two years pro) was in the FA pool. His eventual $3.58M/2 with $540K bonus charged $1.37M + $270K = $1.64M. The rounded cap provided 28 units versus 164 needed. His service floor was 152 and his two-year total cleared 304 despite first base of 137. Even the zero-service one-year floor was 126. The intervention notes record Jamal Johnson's $1.45M cut. With $1,727,760 available on otherwise unchanged balances, Petersen fits, leaving $87,760. TCP1 grew $520K. This is the exact net change, not proof Petersen was the first rejected target.

Week 17 had 41 active and QB/HB/G/OLB short. Caleb Rogers' $3.46M release was followed by advancement. The net endpoint addition was Shedeur Sanders, $18.65M/5, $1.90M bonus, $2.85M first hit. Room rose $610K and TCP1 rose $1.35M. That does not establish the live Week 17 room, four signings, or an exact recovery sequence. The Week 1 ledger is not a stall snapshot.

From Week 1 to Post in 2028, $658,256 → $188,256. Mayes/Hilliard/Brown removed $3.54M, Browning/O’Connell/Rattler added $4.01M, TCP1 rose $620K. The operator observed another stop after O’Connell signed. In 2029, $53,920 → $243,920 after Crockett out ($1.21M), Langham in ($1.02M), TCP1 +$520K. A below-floor first hit is possible. See [operator notes](../../../FranchiseSim/Run-20261221-105150-228341/Interventions.md).

**Optionality bound, not an observed order.** Lew, Hughes and Caleb Rogers occupied three center spots at camp. Omitting Hughes' $6.47M hit while retaining the other two and adding Petersen without cutting Johnson would leave $5,107,760. Adding Sanders at his eventual charge would leave $2,257,760. Omitting only Rogers would instead leave $2,097,760 after Petersen, short of Sanders. These static comparisons ignore substitution, availability, roster changes and the loss of a spare center. They show leverage, not that Hughes was the third signing. The entire rollover balance cannot be called optional.

## Narrow next test

1. **Control first.** On a future authorized short replay, start before the offseason choices, not at Camp2032. Capture CIN-only ordered events at the live review/renewal, UFA bid and resolution, optional upgrade, fill and release/IR calls. Log phase/week, CFUC/CFFR/CFFA/CFRP, group counts and masks, PGID, ask, offer, PSMM/PSMI and score, reject reason, PECS versus actual first hit, TMSA and TCP0/1 before/after. Include the first passing alternative and failed relief amount. At 777B49 record the remaining group and pool count. This separates a forced second center from an optional third, and a blocked user cut from an empty market. Historical identical ordering may not reproduce.
2. **Candidate only if supported.** First shadow a soft preference at the discretionary choice before 72D549 and at 6F01B6, including pending first hits and the cost of outstanding mandatory holes. Test only the event that actually consumes the buffer. Prefer deferring surplus depth or taking an affordable alternative if projected room after required fills falls below 3 × 713D30(0), **$3.78M** in 2032. No second inflation factor. Actual one-year floors for 0/1/2/3/4–6/7+ are $1.26/1.43/1.52/1.62/1.72/1.84M. Three cheapest floors do not guarantee three available veterans. The observed two hits alone total $4.49M. Recheck before commitment, never veto mandatory compliance, manual offers or override cap validation. If only live deals or essential renewals exhausted room, test the earlier renewal/extension choice or cut priority instead. A late spending brake cannot undo committed hits.
3. **Pass conditions.** Matched short transitions through the warning with fewer stalls/forced cuts, group and active requirements met, no cap breach and reconciled player, team and penalty ledgers. Compare MKT-01 by route, position, tier, annual pay, bonus and first hit. Preserve CAP-05 league Week 1 target 90%, rolling three-season 85–95%, no per-team floor. Existing 2030–32 usage was 91.68%, 93.48%, 93.14% (mean 92.77%). A short replay can test mechanics, not certify the rolling result. Keep CAP-03 exceptions separate, including the unrelated Post2032 TGID 7 TMSA residual of −$2.46M, equal in magnitude to Kent’s IR charge.
