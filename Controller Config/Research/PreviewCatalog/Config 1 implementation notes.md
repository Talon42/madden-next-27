# Xbox Config 1 release work

The requested source of truth is [Config1Bindings.json](../../Config1Bindings.json). It defines a clean Xbox controller mapping with no duplicate buttons within a gameplay category. Start/Select refer to physical Menu/View; L3/R3 are stick clicks. Receiver order is the order of the three receiver rows in stock Config 1, then the two existing LB/RB receivers. LT/RT remain unchanged.

## What is proven

- The stock user profile UCTR field stores a single Custom mapping. A checksum-valid edit in a disposable profile changed Custom but left built-in Config 1 stock, so do not install a replacement profile.
- A temporary first-party test launcher changed the native generic controller table for the exact Patch 6 child process only. Built-in Config 1 displayed Menu/Pause and View/Timeout in the disposable game without editing the executable or saves. The separate named launcher in the test install is only that earlier two-action experiment, not the full layout or release.
- Raw controller polling and the default button-caption lookup use the same active generic binding table. A single static permutation cannot satisfy the requested layout: the physical X button must select a receiver in Passing but Dive in the other contexts; the underlying stock logical slots differ. L3 likewise has different context requirements. Editing captions or changing the lookup order alone would show incorrect prompts.
- A [contemporary hands-on PC review](https://www.tweaktown.com/gaming/2130/madden_nfl_2005_pc_review/index.html) independently describes changes to bindings being linked across categories. The exact current requirements above are taken from the controller mapping and local tests, not the review.

## Next implementation and acceptance test

Identify where the engine selects the active gameplay role and resolve actions with the appropriate native map at that point. Ensure Controller Configuration and the actual receiver icons report the same physical mapping, including before/after the snap and when a completed pass or handoff changes the ball carrier. Never ship a menu-only caption rewrite in place of real controls. Verify in a clean installed game with a fresh profile, using Config 1; cover passing by each of the five buttons, Y icon toggle, L3 throwaway, R3 pump fake, rush/receiving/blocking/defense checks, Menu pause and View timeout. Verify a cold relaunch and leave keyboard and mouse unaffected. No reWASD, new saved profile, input changes from third-party tools, or remapped triggers.
