# Overtime evidence

The runtime checks exact stock instructions at the clock and transition paths. The possession tracker observes actual changes of possession, and the AI hook checks the offensive builder before changing an eligible decision. No regulation or manual-play restriction is intended.

| Case | Verified result | Limits |
|---|---|---|
| First possession touchdown; tying reply; next score | Live: 0-7, then 7-7; CPU touchdown at 2:25 ended 7-13 without an extra try | One complete sudden-death route |
| Tied opening red-zone drive | Live: CPU kicked from fourth-and-18 at 4:23 and preserved the reply | One play choice only |
| Trailing seven on reply | Live: CPU went for fourth-and-14; loss on downs ended game 7-0 at 4:00 | One field position/deficit only |
| Regulation, tied exchange, late clocks, 4-8-point deficit logic | Synthetic rule and x86 hook checks | Ask Madden and postseason are not fully established |
| Load a save made during overtime | Native save does not restore custom possession state | Begin validation before overtime |

Obsolete fixtures and raw logs are not retained. See the [current feature guide](README.md) for settings, source and test entry points.
