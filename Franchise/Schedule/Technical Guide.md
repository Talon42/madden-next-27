Schedule technical guide
========================

The canonical template owns member 3 OTIW/SCHD/SCHH and opening seed 12; the stock seed 7 is preserved. Module checks and pinned native call sites gate modern New Franchise and rollover. Source/OpeningCalendar.inl is the corresponding compiled reference; Assets/2026.csv validates the source schedule and is not a hot reload. Source/SchedulePrototype.inl handles phases and Source/RolloverRanks.inl carries standings. AWPL's 133-slot reserve prevents the proven Week 18 award-capacity stop.

Hypothetical broadcast edit: in Source/BroadcastPlan.h, MakePlan(), Detroit Thanksgiving start is encoded as pins[tw][find(schedule[tw],18)] = {0,780,1}. 780 minutes is 13:00. Change to 795 (13:15), with the same host/day/holiday; update corresponding broadcast tests and planning reference. Run python -B -m unittest discover -s "Franchise/Schedule/Tests" and the complete build/test rollback in Franchise/README.md. On a disposable authored 2026 franchise confirm a 15-minute change with unchanged total games, other holiday slots and stock behavior. Restore 780, the matching test changes and predecessor DLL to undo.

Tools/check_ingame.py --help describes the read-only save comparison. The native probe and canary helpers inspect or create new isolated archive fixtures in Build Output only, never publish. Research/Integration Evidence.md and Research/Installer Merge.md retain tested safeguards and historical evidence, not current stage commands.
