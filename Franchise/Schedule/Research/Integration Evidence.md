Native schedule integration evidence
====================================

Question: modernize a stock 16-game franchise without corrupting stock-origin saves or allowing multiple archive writers.

Findings:
- Opening seed 12 with dedicated New Franchise selection leaves stock seed 7 intact. Year-zero selectors observed at RVAs 0x35FE42 and 0x3726B2. Opening matchup truth is the validated 2026 CSV and matching constexpr game plan, not an editable live calendar.
- PRE has 3 weeks, 48 games. REG has 18 weeks, 272 games with 17 per team. The native runtime verifies eligibility and fails closed on mismatched row groups. Schedule rank persistence uses a single per-franchise binary and does not migrate loose prior files.
- Expanded Super Bowl uses raw week 21. Owner weekly records and postseason need separate validation; a schedule display alone does not establish weekly income or awards.
- Week 18 early-stop cause was a full award allocation table, corrected by reserving 133 AWPL slots. That result is independent of the extra-matchup pairing itself. The exact test template is retained under Research Inputs as a read-only dependency of progression evidence.
- Modern kickoff slots use regional/holiday constraints; tests check calendar validity rather than treating Week 18 slots as an unbounded generic primetime pool.

Evidence and reproduction: Assets/2026.csv, Source/OpeningCalendar.inl, Source/SchedulePrototype.inl and Scope guards; run Tools/validate.py and Tests/ from the repository root as documented in Technical Guide. Use a disposable modern same-phase save for native readback and a stock-origin negative control. Named legacy snapshots live only in Research Inputs if referenced by a documented Database study; retired installer candidates and one-off traces are not kept.

Still unknown: not every relocation, manually edited schedule or late career has been replayed. Existing stock saves are not a schedule migration target.
