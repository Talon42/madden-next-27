# Kickoff tee evidence

Patch 6 initializes normal kickoffs at RVA 0x433C0 using a center-relative float (-20.0 for the 30) before adding the original setup adjustment through RVA 0x4BE90. The shared coordinate setter is 0x129500. The normal patch changes -20 to -15 and keeps native adjustment/field-direction handling. The separate safety setup at RVA 0x43420 initializes -30.0 and is checked, not modified.

| Case | Observation |
|---|---|
| Normal opening kickoff, stock | Painted field and UI spot both read 30 |
| Normal opening kickoff, changed value | Painted field and UI read 35; returning to 30 restored stock |
| Regular kickoff touchback | Stock receiving spot 20; separate module can set 35 |
| Nearby -20.0 initializers at 0x5C71B/0x5CF64 | Feed the shared setter but are not proven kickoff defaults; unmodified |

This is a tee placement mod, not a change to kick power, formation, safety kicks, penalties, or touchbacks. Read [feature settings](README.md) and the [shared runtime guide](../TECHNICAL.md) for implementation and tests.
