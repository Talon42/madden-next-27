# Team identity — 2026 research staging

> Historical research and staging notes, kept for reference. For current installed status and the supported edit/test path, start with the [README](../../README.md).

[Official NFL team directory](https://www.nfl.com/teams/) is the authority for display branding. These 32 rows are stable human-readable join keys, **not** Madden franchise/team IDs. Four legacy names are supplied as identification hints: Oakland Raiders → Las Vegas Raiders, San Diego Chargers → Los Angeles Chargers, St. Louis Rams → Los Angeles Rams, Washington Redskins → Washington Commanders. Treat branding, market, and stadium locality separately; two New York clubs play in New Jersey, for example.

## Integration gate
- Map each team key to exactly one existing stock franchise row using the project's existing schedule and stock Madden IDs. Don't recreate teams, change IDs, or convert strings by global search-and-replace.
- Inventory presentation surfaces (team selection, scoreboard, franchise menus, strings, logos, commentary). Handle audio and art as separate assets; changing a database name is not proof of new branding in every screen.
- Coordinate member and field ownership with the roster and franchise schedule; never replace a whole shared archive from a stale snapshot. Leave existing saves unchanged.
- Verify names and abbreviations on all 32 teams, particularly distinct LA and NY clubs and UI width for Los Angeles/Washington. This historical research folder has no standalone installer manifest. Current identity changes come from the shared Database exports; separate UI, art and audio surfaces still need individual verification.
