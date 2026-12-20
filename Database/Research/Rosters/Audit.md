# Second-pass field audit

[Offline atlas](../../../Rosters/Working%20Data/Stock/Atlas.html) · [All 898 before/after comparisons](../../../Rosters/Working%20Data/Stock/crosscheck.csv) · [Full schema](../../../Rosters/Working%20Data/Stock/fields.csv)

Select **All** in the table list before filtering by evidence to search the full index. The 898 entries are table/field pairs across 65 tables in template members 5 and 9. They include empty tables. This scope excludes other members and DB_TEAMS-only schemas.

The first pass labeled 346 entries. The second supplies 356 additional labels or candidates, bringing coverage to 702. There are 196 unresolved. A populated label does not establish runtime behavior. The atlas separates 77 hypotheses and 12 disputed mappings from source-backed labels. Values and row offsets come directly from PC descriptors. Raw min/max retain bit patterns, decoded bounds interpret signed type 2, float type 4 and milestone keys.

## How to read the evidence

* **Amp** means an exact, case-sensitive field match in the corresponding [MaddenAmp record definitions](https://github.com/keylimesoda/MaddenAmp/tree/f10982720d17b934ec8cd7d3a4dee5e01f6f1acb/MaddenEditor/Core/Record). The reference and amp columns identify the file and symbol. Definitions span multiple years. A constant repeating the code supplies no expansion. For PMOR, use the earlier morale definition. Amp explicitly assigns the sleeve meaning to 2019.
* **PS2 dictionary** uses [procwin's Madden 05 dictionary and default exports](https://github.com/procwin/madden-db-tools/tree/7c036cbc043627291dd61e1b3bb565b394916d32). **PS2 + Amp** indicates both have a label, with no conflict flagged. Neither establishes the PC enum or units. Disputed rows retain the PS2 proposal and record the alternative. For PLAY, ps2Equal counts identical values among 1,734 NFL/FA rows matched by PGID and both exact names. PLHY is normalized to six bits. Matching names and IDs are selection criteria, so those three counts are automatic.
* **Code analogy** borrows a meaning from a different table. **Inferred** marks spelling differences, including lower-case L versus upper-case I on long punts. **Hypothesis** marks a proposed role from patterns, comments or community reports. **PC observed** and **PC decoded** describe properties measurable in the file. Empty tables furnish no sample data.

## Player decisions for translation

| Codes | Evidence and action |
|---|---|
| PTEN, PJER, PMUS | [PlayerRecord](https://github.com/keylimesoda/MaddenAmp/blob/f10982720d17b934ec8cd7d3a4dee5e01f6f1acb/MaddenEditor/Core/Record/PlayerRecord.cs) identifies tendency, jersey sleeve and muscle. All three agree in 1,734 matched records. PJER is constant in the PC NFL/FA pool. Test options before mapping. |
| PCEL, PUCL | [Operation Sports](https://forums.operationsports.com/forums/forum/football/madden-nfl-football/madden-nfl-old-gen/madden-nfl-old-gen-rosters/507522-madden-roster-editor-v1/page170) supports celebration chance in a later game. A signature celebration index is a separate hypothesis for PUCL. Only 35 NFL/FA players have nonzero codes and all have PCEL of at least 55. No animation map is established. |
| PSTM, PLHY, PLPL | Amp comments suggest sleeve temperature and last healthy year for the first two. PLHY is always -31 in the NFL/FA pool. PLPL is always 100 there. [Community proposals](https://www.footballidiot.com/forum/viewtopic.php?t=3629) and Amp comments do not settle PLPL. Preserve all three. |
| PVCO, PVSB, PVTS | Amp identifies previous contract years, bonus and total salary. They exactly mirror PCON, PSBO and PTSA for 2,009 NFL/FA players. A renegotiation test is needed to distinguish previous values from duplicate storage. |
| PSXP, PFEx, PIMP, POVR | Respectively 81, 1,733, 307 and 1,277 equal values out of 1,734. Check asset mappings and rating calculations by build. Version and roster changes can both cause differences. |
| PLTH, PRTH, PGSL, PTSL, TLHA, TRHA, TLEL, TREL, TLWR, TRWR, PMGS, PMTS | Equipment and body descriptions conflict. Keep raw values separate. Test knee vs thigh, turf vs team, sleeve selection and body sliders in isolation. |

## Database checks

* [Overall weights](../../../Rosters/Working%20Data/Stock/PORC_readable.csv) decode as IEEE-754 single precision. QB throw accuracy weighs 4, power 3.5 and awareness 3. These are relative weights. The [community PORC discussion](https://www.footballidiot.com/forum/viewtopic.php?p=27487) supports the table role. No full overall formula was established.
* [Coach preferences](../../../Rosters/Working%20Data/Stock/CPOM_readable.csv) cover 17 draft groups, three tendencies and three preference values. PRMO 255 decodes to -1. [Player](../../../Rosters/Working%20Data/Stock/PLML_readable.csv) and [coach](../../../Rosters/Working%20Data/Stock/CCML_readable.csv) milestone CLRF values decode into four-byte codes such as saya and CCWI.
* Career notes compare the sum of linked season rows, or the maximum for long plays, skipping all-zero pairs. Passing yards match 114/114, receptions 395/395, sacks 494/494 and games 1,507/1,507. This checks relationships, not scale. Tackles match 685/688. Preserve the career and season sources separately.

| PGID | Player | Career cdta | Sum of sdta |
|---|---|---:|---:|
| 487 | Ronde Barber | 469 | 471 |
| 641 | Donnie Edwards | 928 | 918 |
| 437 | Corey Fuller | 574 | 571 |

PICO has 63 distinct PRID values. OSRM is a display mode candidate based on GameOptionRecord. For OSRM 0, all 10 nonzero passing-yard comparisons match career totals. For OSRM 1, only one of four matches the latest season. Do not substitute PICO for the career or season sources.
