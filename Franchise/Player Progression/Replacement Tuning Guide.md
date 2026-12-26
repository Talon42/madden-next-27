# Replacement Progression | Quick Tuning Guide

Players develop through an evolving individual learning tendency, age, experience, practice and playing time. This is primarily an ability-driven system: backups can develop without playing, exceptional performances give only small additional skill changes, and aging reduces athletic ability and older linemen's execution independently. Elite players have increasingly limited room to improve.

Current installed test build: Trial55. It retains the Trial53 writeback repairs and Trial54 WR gain, restores TE and DT, and partially restores CB. Live seasonal and annual save-level parity passed. Edit Source/ReplacementModel.h (and Tools/export_replacement_fit.py for positional scales); the same C++ model is used offline and in the game. Rebuild before testing a fresh franchise. All controls are compiled, not INI settings. Detailed formulas, source locations and recovery instructions are in Replacement Engine/Technical Reference.md; the NFL aging data is in Replacement Engine/NFL Aging Evidence.md.

## Main controls

| Lever                               | Current                              | Increasing it generally does                       |
| ----------------------------------- | ------------------------------------ | -------------------------------------------------- |
| Career learning budget              | 24                                   | More development across all positions              |
| Learning variability / annual shock | 2.2 / 1.0                            | More stars, busts and surprises                    |
| Typical learning bias / persistence | -0.75 / 0.72                         | More average growth / longer lasting career trends |
| QB minimum learning factor          | 0.45                                 | Fewer QBs stagnate                                 |
| Career pace / rookie allocation     | 0.76 / 65%                           | Spread development later / more rookie-year growth |
| Late development opportunity        | +0.035, pro years 4-7, OVR<85, z>0.5 | More late bloomers                                 |
| Learning age penalty                | 0.13 after 27                        | Learning slows faster with age                     |
| Elite taper / trait headroom        | Exponent 14 / 14                     | Weaker elite brake / stronger skill ceiling        |
| Preseason conditioning              | Up to +7 STA, target 80, factor 0.28 | More early-career stamina recovery                 |
| Physical wear multiplier            | 1.15                                 | Faster physical aging                              |
| Non-QB exceptional score            | 1.90 / 0.95 defensive proxy          | Fewer +1 skill bonuses                             |
| QB performance divisor              | 2.0, cap +/-2 THA                    | Smaller QB stat-based changes                      |
| Regression | 3.5x negative learning, service 0-7; non-QB up to extra 65% at OVR 75 or lower | More downside differentiation |
| Early high-OVR brake | Trial41 brakes retained; position players add up to 10% (85-95, service 0-3) and 12% (84-93, service 0-2) | Slower premature elite growth |
| Prime learning | 1-3.8x, position caps and multipliers; additional non-QB 20% brake at 95+ | More selective peak development |
| Elite skill brake | Trial41 40% brake at 94-98 retained; TE/CB extra 23%/15% across 88-95 | Fewer 99 OVR players |
| TE positive learning taper | 0% at 78 OVR, 60% reduction at 88 and above | Limits elite TE accumulation; exceptional catch reward unchanged |
| Prime middle band differentiation | +15% positive learning, pro 3-7, 75-84 OVR; 30% larger negative learning at 75-79 OVR | Reduces middle-band compression; QB/TE/K/P excluded |
| Prime established talent | Up to +35% positive, pro 4-8; ramp 88-93 and fade 95-98 OVR | Preserves late 95+ supply; QB/TE/LG/RE/DT/K/P excluded |

## Positional development

Skill allocation and starter-level learning adjustments are grouped for
both sides of each paired position. The shared curve averages the two
historical Trial48 raw curves before applying the new multiplier.

| Position | Base learning scale | Positive skill allocation | Trial55 starter gain |
| --- | ---: | --- | ---: |
| QB | 0.935 | AWR 60%, THA 40% | 0.72 |
| HB | 1.600 | AWR 42%, BTK 30%, CAR 20%, CTH 8% | 0.90 |
| WR | 1.081 | AWR 50%, CTH 35%, BTK 10%, CAR 5% | 1.06 |
| TE | 0.961 | AWR 70%, CTH 20%, RBK 10% | 0.96 |
| OT | 1.014 | AWR 40%, PBK 36%, RBK 24% | 1.90 |
| OG | 1.077 | AWR 60%, PBK 24%, RBK 16% | 1.00 |
| C | 1.077 | AWR 48%, PBK 25%, RBK 27% | 1.00 |
| DE | 1.011 | AWR 62.5%, TAK 37.5% | 1.35 |
| DT | 0.927 | AWR 60%, TAK 40% | 1.30 |
| OLB | 0.906 | AWR 62.5%, TAK 37.5% | 1.00 |
| MLB | 0.455 | AWR 55%, TAK 45% | 2.05 |
| CB | 1.357 | AWR 60%, TAK 22%, CTH 18% | 0.79 |
| FS/SS | 0.927/0.871 | AWR 55%, TAK 20%, CTH 25% | 0.72 / 0.78 |
| K | 0.423 | AWR 35%, KAC 40%, KPW 25% | unchanged |
| P | 0.478 | AWR 20%, KAC 45%, KPW 35% | unchanged |

Starter gain applies before existing headroom limits; ramps from zero
effect at 74 OVR to full at 83, holds through 94 and fades to half at
98. Negative learning remains on its existing skill allocations.
DE/OLB TAK uses two rounding slots (21.5% and 16%).

| Additional Trial55 control | Effect |
| --- | --- |
| Low-rating positive learning, service 0-3 | Up to +20%; ramp 54-60, full 60-65, fade 65-72 |
| Low-rating negative learning, service 0-7 | Up to 22% smaller losses; ramp 50-60, full 60-65, fade 65-74 |
| Elite positive learning | Up to +45%; ramp 91-97, full 97-98, none at 99 |
| Age 30+ mobility decline | Extra slope +0.13 for HB/DE/CB/FS/SS |
| Young low-mid OVR brake | Up to12% positive reduction at65-70 (service0-4; HB/OT excluded) |
| Age29+ mobility | Extra slope0.30 HB/WR/OLB/CB/FS/SS, 0.15 MLB, 0.20 TE; another0.0875 CB/S |
| QB career positive growth | Up to +55% young, -75% veteran; gradual age/service and OVR ramps |
| WR/DE/CB/S career growth | Up to +5% young, -20% veteran; MLB veteran taper only |
| QB annual accuracy/power | THA after29 slope1.05 cap4.5 (writeback verified); THP after32 extra0.28 cap2, wear-adjusted |
| Other annual technique | WR CTH / DE/CB/S TAK after29 slope0.25 cap2; LB TAK additional after29 slope0.375 cap3; technical writeback verified |

These controls exclude K/P. Older reference curves below are retained
as components of the previous calibration; paired sides no longer use
them independently.

Prime positive growth multiplier (service 3-8; outside prime apply half the difference from 1.0). The separate additional gain multiplier above is applied after these existing multipliers. Trial45 adds the positive learning curve below; Trial46 adds the career-specific factors that follow.

| Position | Multiplier | Position | Multiplier |
| --- | ---: | --- | ---: |
| QB | 1.00 | HB | 0.95 |
| WR | 1.20 | TE | 0.90 |
| LT | 0.90 | RT | 0.85 |
| LG | 1.00 | RG | 0.95 |
| C | 1.10 | LE/RE | 1.00 |
| DT | 0.83 | OLB/MLB | 0.82 |
| CB | 1.24 | FS | 0.97 |
| SS | 1.15 | K | 1.08 |
| P | 1.15 | | |

### Trial45 positive learning curve (Trial47 restores LG below)

| Position | Additional at 86+ OVR | Notes |
| --- | ---: | --- |
| LG | -30% | Taper fades 91-96 OVR to protect scarce elite tail |
| RE | -25% | Taper fades 91-96 OVR |
| LE | +10% | |
| LOLB | +12% | |
| MLB | +20% | |
| ROLB | -10% | |
| CB | +5% | |
| FS | -5% | |
| SS | +12% | Also +12% positive below 80 OVR |
| DT and others | 0% | DT physical recipe separately adjusted |

All above position factors ramp from zero effect at 76 OVR to full specified effect at 86 OVR.

### Trial46 career differentiation

| Position | Maximum extra positive early learning |
| --- | ---: |
| QB | +10% |
| HB | +18% |
| WR | +6% |
| TE | +24% |
| LT/LG/RG/RT | +19.2% |
| C | +28% |
| CB | +12% |
| FS/SS | +13.2% |
| DE/DT/LB/K/P | Unchanged |

Full effect in service 0-2, half in 3-4, none later. Gradually ramps in at 65-73 OVR, fades at 84-91. Separate 95-98 positive learning ramps 2.25x at 95 to 6x at 98 before the existing elite and trait ceilings; no extra gain at 99 or for specialists. This does not assign OVR or guarantee growth.

### Trial47 additional composition tuning

| Lever | Current value |
| --- | --- |
| Young positive ordinary learning | Up to +65%; ramp 64-70, full 70-74, fade 74-81 OVR |
| Career factor | Service 0: 30%; service 1-3: 100%; service 4: 20%; later: zero |
| Position factor | QB 50%, WR/TE 65%, other position players 100%, K/P 0% |
| Early elite brake | Extra 15% at 90-94 OVR, service 0-3 (not QB); ramp 83-90, fade 94-98 |
| WR/TE high-rating brake | Extra 25% / 30%; ramp 80-88, full 88-94, fade 94-97 |
| LG high-rating factor | Restore from 0.70 to 0.90; same 76-86 ramp, 91-96 fade |

The Trial46 +95-98 tail remains unchanged. All Trial47 development changes affect positive ordinary learning only, before existing elite and trait headroom ceilings.

### Trial48 base starter-to-elite tuning

| Lever | Current value |
| --- | --- |
| Young starter learning brake | -26% at 80-85 OVR; ramp 75-80, fade 85-91 |
| Career factor | Service 0-3 full; service 4 35% (max 9.1% cut); later zero |
| RE / MLB additional positive learning | Up to +8%; ramp 75-82, full 82-91, fade 91-97 |

Trial49 retains this base curve; the paired average and targeted changes above apply after it.

## Aging

For HB, TE, OL, WR, DE, DT, LB, CB and S, the existing persistent career wear draw below 0.80 (about 18% of players) is multiplied by 0.75; other draws by 1.04. Slow-aging players are selected by the original deterministic random draw, not by overall. AWR and retirement rules are unchanged.

| Attribute / group | Onset (first loss possible following age) | Annual slope |
| --- | --- | --- |
| SPD, AGI, ACC, JMP: HB | 26 | 0.50 |
| SPD, AGI, ACC, JMP: WR / DE | 27 / 28 | 0.44 |
| SPD, AGI, ACC, JMP: LB / CB / S | 28 / 27 / 28 | 0.50 / 0.46 / 0.52 |
| SPD, AGI, ACC, JMP: OL / DT / TE | Positional onset above | 0.52 / 0.65 / 0.54 |
| SPD, AGI, ACC, JMP: all other positions | Positional onset above | 0.32 |
| STR: DE / LB | 30 | 0.37 / 0.30 |
| STR: OL / DT / TE | 28 | 0.44 / 0.60 / 0.46 |
| STR: other positions | 30 | 0.22 |
| PBK / RBK: OL only | 28 | 1.15 (C 1.25), cap 5.5 per attribute before wear |
| THP | QB 34; others 32 | 0.27 |
| KPW | K/P 35; others 34 | 0.32 |
| INJ, free-agent STA | 28 | 0.17 |
| Rostered STA | 30 | 0.09, separate loss rule |

## Development checkpoints

| Checkpoint              | Practice and participation                                                                     |
| ----------------------- | ---------------------------------------------------------------------------------------------- |
| Preseason Week 3        | 35% of annual learning budget                                                                  |
| Regular Weeks 5, 11, 18 | Each adds 15% practice plus up to 13.33% game credit                                           |
| Playoffs                | Small cumulative performance change only, once per player                                      |
| Offseason               | Attribute-specific aging                                                                       |
| Full season workload    | 80% without game credit; up to 120% with full credit. OL/defense use half credit for depth #1. |

## Franchise files

| File                                    | Location / purpose                                                                                          |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| Name.fra                                | Saves/Saved; native franchise                                                                               |
| Name.fra.progression                    | Saves/Progression; matching development history                                                             |
| Name.fra.bak + Name.fra.progression.bak | Saves/Progression; previous verified pair, when available                                                   |
| Rename / overwrite / delete             | Source history follows rename or Save As; generated orphan files are cleaned up                             |
| Compatibility                           | Fresh test franchise; copy both save and state together; old native saves cannot be converted automatically |

