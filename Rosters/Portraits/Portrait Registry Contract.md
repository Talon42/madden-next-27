# Current portrait registry contract

The MODERN DEFAULT roster has 2,381 active real-player rows: all 32 teams
(55 players each) and 621 free agents. The 9,562 historical/fictional team
rows are not part of the user-facing portrait roster. The current exact
logical registry is Complete Portrait Matches Historical Safe.csv, SHA256
63aad3dba5b463bb40aaefa0970bc27e51a5841346d4ffbb4d45a74d15059ccb.

Player ID is native PLAY.PGID; portrait ID is native PLAY.PSXP. The current
Excel lookup in Artwork/Roster/Portraits/Portrait IDs.xlsx reports the
exact final logical IDs from the installed modern default DB pair. It is a
readable lookup, not a new mapping/assignment source. Use native PGID and
exact mirrored identity from the registry to validate an assignment; never
infer portrait assignment from player name alone.

Replacements contains 2,381 PNGs named by FINAL LOGICAL portrait ID
(e.g. 2652.png = Kyle Hamilton). Numeric names are logical PSXP, not native
archive ordinals or original acquisition IDs. Each device's installer should
validate filenames as unique nonzero logical registry IDs, and leave any
missing replacement unchanged. Do not accept ambiguous or duplicate names,
change a player ID, assign a portrait based on file order, or overwrite an
unrelated historical image. Existing ID replacement requires only artwork;
assigning a genuinely new PSXP requires both template and team/FA PLAY mirrors.

Native portrait resource index is logical PSXP + 1. Logical 0 is no portrait;
raw members 0 and 1 remain protected. The current archive has 2,655 raw
members (max valid raw index 2,654; max active logical ID 2,653), including
one unreferenced native blank filler at raw 1916. The 273 preserved original
members include all historical PLAY and record-holder portrait slots.
The currently validated 738 newly appended IDs are 1916 through 2653;
1,643 real players retain their original safe logical PSXP. Do not renumber
these to fill unused stock slots or collapse the reserved padding.

Current native default DB pair SHA256:
DB_TEMPLATES.dat 9d0835c2b645f4d206ec7a2867915429e9093f7172b908afd2cc9491f07ba5be
DB_TEAMS.dat     ce21e6c59bb6d9525e04684f2a179761c9c216da244e27a3e47f063cd3949bed

Use the installed, verified portrait cache runtime that supports raw index
through 2654. The original stock clamp (1910) cannot display the appended
portraits. Keep original game/runtime/database sources intact; perform local
artwork replacement only with exact source/receipt verification. No third-party
photo redistribution is implied by this roster metadata or by a public URL.
The tracked registry is derived factual identity/ID and provenance metadata only;
its NFLverse/NFL/ESPN source URLs are attribution and local reacquisition hints,
not image assets or permission to publish the linked photographs.
