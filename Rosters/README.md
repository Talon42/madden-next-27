# Rosters · 2026 research

Proposed Standard module `rosters.2026`. Read-only discovery stage like Franchise/Schedule. No installer manifest, payload or game writes yet. No installation or rollback needed. Keep licensed material, future Madden 27 inputs and exports under ignored Local/.

[Open the offline atlas](Local/Stock/Atlas.html) or [browse current NFL teams and free agents](Local/Stock/NFL.csv). Current here means the original game season. Select an NFL row to see equipment, attributes, contract and linked records. Use Fields and select All for the complete index. Raw CSV headers are case sensitive.

See the [second-pass evidence and exceptions](Audit.md) and [before/after comparisons](Local/Stock/crosscheck.csv).

## Source map

US Patch 6 PC baseline. TERF member numbers below are zero-based. Both installed template members matched the hash-pinned stock copy despite a different outer archive. The installed DB_TEAMS.dat also matched stock. No saved roster was used.

* data0/DB_TEMPLATES.dat member 5 (sixth) contains PLAY, TEAM, DCHT, INJY, COCH, CITY, CPSE, STAD and TUNI. PLAY has 11,571 unique PGID values. TGID 1 through 32 select 1,728 NFL players. 1009 adds 281 free agents. Preserve other teams and original identifiers. Join TEAM on TGID. Depth slots use TGID, PPOS and ddep. Injuries carry INJL, INIR and INJT.
* Member 9 holds career PC and season PS records. Suffixes OF, DE, KI, KP and NG cover offense, defense, kicking/punting, returns and games. Join on PGID and keep SEYR for season rows. All ten tables resolve to PLAY. Sparse records and always-zero fields do not prove zero performance. PICO also contains player names, IDs and stats. Treat it separately. FANS shares a code but fails the player join.
* data0/DB_TEAMS.dat has 232 members. Every main PLAY row has an identical decoded copy. Additional_PLAY.csv contains 452 other rows, including teams 1010 and 1011 which resolve the 94 otherwise missing depth references. See team_members.csv for the per-member comparison. Confirm which copy each mode reads with isolated canaries before writing either archive. Coordinate whole-file conflicts with Franchise/Schedule and any other templates changes.

## Evidence and limits

Local/Stock/5 and 9 contain exact member.db files and CSVs for populated tables. fields.csv includes every descriptor, even for empty tables. Bit offsets start at the low bit of each little-endian record. firstRowOffset is member-relative. Raw exports preserve numeric bit patterns, including type 4, and decode NUL-terminated text as Latin-1. Type 2 is treated as signed in readable stat exports. Estimated year is 2004 plus signed SEYR. Check PGID 678, Peyton Manning. Six passing seasons from 1998 through 2003 sum to 24,885 yards, matching PCOF.caya.

[procwin's MIT-licensed Madden 05 PS2 dictionary](https://github.com/procwin/madden-db-tools/tree/7c036cbc043627291dd61e1b3bb565b394916d32) supplies candidate labels and value guides by code, never PC offsets. Keep the upstream LICENSE with local reference data. Contract dollars assume 10,000 per unit and pounds add 160. Check PVTS/PVSB/PVCO against PTSA/PSBO/PCON before changing them. Distinguish PSKI skin on PLAY from the PSKI table. PFEx and PSXP need PC asset validation. Grass and turf equipment have independent fields.

[FootballIdiot's older PC template work](https://www.footballidiot.com/forum/viewtopic.php?t=24444) suggested checking the sixth member. See [Audit.md](Audit.md) for revised meanings, hypotheses and disputed equipment labels. No runtime loading order, editing or gameplay tests yet.

## Rebuild from Rosters

Python 3.14 standard library and Node for the viewer logic smoke test. Supply your own stock files under ../Borderless Window/Game/data0 and installed comparison under ../../Madden NFL 2005/data0. SHA-256 pins are in extract.py. The DB reader checks directory, header and payload CRCs. Rebuilding replaces generated outputs only.

~~~powershell
git clone https://github.com/procwin/madden-db-tools Local/ref
git -C Local/ref checkout 7c036cbc043627291dd61e1b3bb565b394916d32
git clone https://github.com/keylimesoda/MaddenAmp Local/amp
git -C Local/amp checkout f10982720d17b934ec8cd7d3a4dee5e01f6f1acb
python extract.py
node test.cjs
~~~

The reference repositories are read as data only. Keep both local with their original licenses. audit.py reads the C# declarations without building or running the editor.

The viewer test uses a minimal DOM stub. It checks counts, player search, detail rendering, signed yardage and a season example. Open Atlas.html locally in a browser for visual review.
