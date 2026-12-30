# Coach priorities — realistic defaults and cautious tuning

Research only, 2026-12-27. SIM055 all100 trial stopped before 15-year completion. No rules, DB, game, save or runtime changes here. See [exact mechanics](Coach%20Positional%20Priority%20Magnitudes.md), [CPU Signing](CPU%20Signing%20and%20Cap%20Stalls.md), audit v2.8.3 ROS/RAT/DRF/PRG/MKT/CAP.

## Exact accepted-alpha baseline, not SIM055

Read original rollback DB_TEAMS.dat SHA446a7c6b02bd00dc102519a8e7e03f1ac616547d2babdd02bd8a0eb3fb691d73, members0..31. Each table has17 CPSE records keyed to actual COPS0 head coach in corresponding COCH. All544 exactly match DB_TEMPLATES.dat member5 SHA6d90f1d2f8e79055be81e80614485e874c17edf75979b4d0fe4fcc226ab762bc (612 records: four additional full17-slot sets with CCID34/41/44/49). Archival TEAM IDs1..32 are not saved franchise0..31; do not discard team32. Distribution across all32 active heads; gate counts assume no prior draft pick in position and only the priority gate (other eligibility independent).

| Group | Mean | Median | Range | Initial R1 eligible >=76 | Initial R2/3 >=51 | After one R1 >=96 | After one R2/3 >=71 |
|---|---:|---:|---:|---:|---:|---:|---:|
| QB |92.63|92.5|90–96|32|32|1|32|
| HB |92.28|92|88–95|32|32|0|32|
| FB |65.34|66|58–71|0|32|0|1|
| WR |89.97|90|86–95|32|32|0|32|
| TE |70.75|70|67–79|1|32|0|10|
| OT |90.69|91|85–94|32|32|0|32|
| OG |84.13|84|80–88|32|32|0|32|
| C |70.09|70|68–72|0|32|0|10|
| DE |90.22|90.5|86–95|32|32|0|32|
| DT |89.81|90|86–95|32|32|0|32|
| OLB |89.38|89|84–96|32|32|2|32|
| MLB |90.28|90|86–95|32|32|0|32|
| CB |89.97|89|87–95|32|32|0|32|
| FS |80.81|81|76–84|32|32|0|32|
| SS |80.22|80|77–85|32|32|0|32|
| K |60|60|60 fixed|0|32|0|0|
| P |50|50|50 fixed|0|0|0|0|

Discrete frequencies (value: number of coaches), exact:
- QB 90:8,91:2,92:6,93:5,94:1,95:9,96:1.
- HB 88:1,89:1,90:7,91:4,92:4,93:4,94:3,95:8.
- FB 58:2,60:4,61:1,62:1,63:3,65:2,66:6,67:1,68:3,69:5,70:3,71:1.
- WR 86:4,87:1,88:6,89:4,90:5,91:2,92:3,93:4,94:1,95:2.
- TE 67:1,68:1,69:2,70:18,71:3,72:2,73:2,74:1,75:1,79:1.
- OT 85:1,87:1,88:2,89:2,90:9,91:8,92:2,93:4,94:3.
- OG 80:2,81:1,82:1,83:5,84:12,85:4,86:4,87:2,88:1.
- C 68:4,69:3,70:15,71:6,72:4.
- DE 86:2,87:4,88:2,89:3,90:5,91:6,92:7,94:1,95:2.
- DT 86:2,87:4,88:4,89:3,90:9,91:2,92:4,93:2,94:1,95:1.
- OLB 84:1,85:1,86:3,87:2,88:8,89:4,90:3,91:4,92:1,93:2,95:1,96:2.
- MLB 86:1,87:2,88:3,89:8,90:8,91:1,92:2,93:3,94:1,95:3.
- CB 87:1,88:10,89:6,90:5,91:3,92:1,93:3,95:2.
- FS 76:1,78:2,79:3,80:9,81:5,82:6,83:4,84:2.
- SS 77:4,78:3,79:4,80:7,81:6,82:4,83:2,84:1,85:1.
- K 60:32; P 50:32.

Existing alpha is already differentiated, especially specialists. In native 7-round draft R1 eligible at76, R2/3 at51, thereafter0; each pick already spent in group reduces effective priority by20, with another independent already-drafted starter-count mask and later roster/quality fallbacks. Absolute gate means equal100 radically expands the early filtered pool and repeated-pick eligibility. No direct player rating, salary, injury or playtime alteration.

## External positional valuation context

Official NFL Annual Selection Meeting reports for four recent drafts, official position labels, first round only:
| Draft | QB | RB | WR | TE | T | G | C | DE | DT | LB | DB | K/P/FB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2022 |1|0|6|0|5|3|1|3|2|4|7|0|
| 2023 |3|2|4|1|5|0|0|6|3|3|4|0|
| 2024 |6|0|7|1|8|0|1|2|2|2|3|0|
| 2025 |2|2|4|2|5|3|0|5|5|1|3|0|
| Total127 |12|4|21|4|23|6|2|16|12|10|17|0|

2023 Miami forfeited one selection; official dual-role listing Travis Hunter is WR. LB includes rush edge as well as off-ball, DB merges CB/safeties; cannot translate these directly to legacy Madden MLB/OLB or safety-specific targets. QB/WR/T/DE/DT/DB jointly101/127 (79.5%); only4 RB and zero specialists or FB, but a strong RB can still be a first-round pick. Draft choice frequency is confounded by class talent, roster demand, market pay, pick ownership and scheme; not a causal slider calibration, not a hard quota. Longer-round K/P picks do exist (2024 fourth-round punter and sixth-round kicker; 2025 sixth-round specialists). Roster minimum1 K/P protects need anyway. Sources: [2022 league official Day1 report](https://static.clubs.nfl.com/image/upload/chargers/lpcihj74knukbj8ehrs6), [2023 Day1](https://static.clubs.nfl.com/image/upload/chargers/luiut45sxlizpakubwnu), [2024 Day1](https://static.clubs.nfl.com/image/upload/chargers/yugquuwgocyumgpy3hei), [2025 Day2 includes Day1](https://static.clubs.nfl.com/image/upload/chargers/piljy6e23letpekanvju), [2024 NFL draft tracker P](https://www.nfl.com/draft/tracker/2024/rounds/4), [2024 round6](https://www.nfl.com/draft/tracker/2024/rounds/6), [2025 round6](https://www.nfl.com/draft/tracker/2025/rounds/6). The prior NFL Contract Benchmarks also support pick-first rookie compensation, not position-based fixed rookie pay.

## Recommended next step

Keep exact alpha as preferred control: broad elite rating/progression, roster and finance were materially more stable than all100; the incomplete all100 run is not a controlled causal proof. In particular K60 and P50 are already low, and lowering P more cannot prevent roster rules from signing/reacquiring five healthy P if other ownership/retention rules permit. Do not fix healthy roster surplus by altering injury rates or universal drafting quotas.

If Jacob wants a **single modest test**, first identify whether baseline actual draft/FA position mix deviates from desired results. If too many early RB/oversupplied HB, subtract5 from every existing HB priority (mean87.28, range83–90), preserving coach-to-coach ordering/archetypes and eligibility before first R1 pick. For an adjusted score80 priority92→87 changes weighted score74→70, a four-point effect not a blanket player nerf; all32 still pass initial R1 threshold. Observe roster, elite/FA RB supply, cap and actual draft rounds compared with exact alpha. For specialist-specific trial only if evidence warrants, K60→55 would drop score80 from48 to44 while still passing R2/3; P stays50. To exclude K from early preferred R2/3 mask, use50 but that is a stronger absolute gate change. Keep both eligible through need/fallback. Test separately, not bundled.

A coherent alternative design if larger modernization is desired **later and only after evidence** (suggested centers / shallow coach personality band; no installation or hard quotas):
| Group | Illustrative center | Spread (low–high) | Reason |
|---|---:|---:|---|
| QB |93|90–95|Premium, avoid blanket repeat R1 threshold96|
| HB |84|79–89|Lower than QB/WR/OT; still permits exceptional early selection|
| FB |Keep65.34|Existing58–71|Removed legacy position; do not alter unrelated fallback|
| WR |91|87–95|Premium pass game|
| TE |74|69–80|Some coaches early preference, most Day2|
| OT |92|88–95|Premium protection|
| OG |83|78–88|Preserve interior quality with moderate ranking|
| C |74|69–79|Occasional early preference rather than virtually none|
| DE |91|87–95|Premium edge/PDRP|
| DT |89|85–93|Disruption/interior premium|
| OLB |87|83–92|Mixed rush and off-ball legacy grouping|
| MLB |83|78–88|Moderate relative to edge; no league quota|
| CB |91|87–95|Premium coverage|
| FS |80|75–85|Role-dependent safety priority|
| SS |79|74–84|Role-dependent safety priority|
| K |60|60 fixed|Current proven special tier; optional55 separately|
| P |50|50 fixed|Current proven specialist tier|

These centers and ranges are design proposals, not measured NFL percentages. For existing coach personalities, preserve existing signed deviation from position mean, round to nearest integer around chosen center and clamp within range (except unchanged FB/K/P). Preserve CDPT exactly; current actual CPOM archetype penalty −4..0 applies before priority multiplication, so smaller than a ten-point preference change at typical OVR80. Avoid arbitrary independent new RNG draws across17 positions or unrealistic club/coach stereotypes; native set inheritance already preserved across60 historical checkpoints. Decide whether higher person-specific 96+ values are needed only after actual multiple-first-round picks review. Avoid inventing specific franchise tendencies without observed acquisition evidence.

Rank example: baseline hypothetical raw80 prospect QB priority93 scores74; equal talent HB92 scores74; punt50 scores40. Under HB84 scores67; it can still win if enough raw talent or positional need/fallback. All100 gives every80 player score80 and strips differentiation; at R1, 100→80 after one pick still passes76 whereas baseline typical90→70 does not. This is why all-max was a substantially different experiment, not a neutral weighting control.

Evidence and reproduction: use existing db_reader.py archive_layout/directory/read_table/active_records on exact two Alpha Rollback archives under Franchise/Sim Stats/Build Output/SIM055 All Position Priority 100, DB_TEAMS members0..31 and template member5; verify CPSE.CCID joins role0 COCH with17 positions, and exact 544 mirror rows. The preceding mechanics report gives exact native formulas. Four cited league reports are actual first-round position labels, not inferred from finance data. Do not change canonical targets, source, data, or installed build without separate approval.
