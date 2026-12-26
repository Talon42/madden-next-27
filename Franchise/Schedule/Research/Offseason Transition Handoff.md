Offseason allocation: PROR and stale fixture boundary
====================================================

Question: why did certain roster-heavy test saves stall or omit new prospects at the end of preseason/offseason? Native annual progression clears PROR and inserts the eligible PLAY roster again. It includes active and unsigned players but not retired/inactive/prospect records. The before-image must have enough slots. The validated expanded capacity is 4096 for the relevant template schema, not an invitation to copy old archives into an install.

Separate wide-money migration tests revealed a broken PLAY free chain when a historical converter grew rows and treated the native final deletion flag as padding. Clean CRCs and enough PROR slots do not validate a corrupt migration. See Database/Research/Budgets/Long Franchise Audit.md for queue/free-slot boundary findings and Franchise/Player Progression/Native Research/Native.md for the related native PROR selectors.

Reproduce safely on a clean matching build: inspect the native PROR count and PLAY free chain in disposable successive saves and confirm prospect allocation/rollover. Kept Research Inputs are historical evidence only. Old capacity canaries do not feed the installer; current storage changes use the canonical database workflow.
