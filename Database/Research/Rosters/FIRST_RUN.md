# Original standalone roster prototype

Historical, not installable or current. The first RL5 conversion kept 1,932
club players and 300 free agents, reused 2,009 native portrait slots, and
cleared inherited stock player history. Appearance and contracts were only
first-pass legacy approximations. It expanded temporary templates to 75 PLAY
and 22 INJY slots per team; those were candidate capacities, not a proven game
limit. See Conversion Evidence.md for the stock and pipeline evidence.

The prototype replaced template members 1, 2, 5 and 9, requiring a paired
DB_TEAMS.dat and composition with the controller's template edit. The schedule
uses member 3. This separate catalog/manifest is retired because independently
shipping those archive replacements could override newer database fixes.
The fixture-era standalone writer is retired. Rosters/build_roster.py keeps
only shared archive functions; Database/README.md owns import and stage.
