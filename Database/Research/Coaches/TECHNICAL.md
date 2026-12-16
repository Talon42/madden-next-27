# Franchise | Coaches

> Historical research and staging notes, kept for reference. For current installed status and the supported edit/test path, start with the [README](../../../Franchise/Coaches/README.md).

**Research staging only.** This is not an installer mod, game database, or save patch. It describes the 2026 opening-week staff, aligned with new franchise creation. Four rows per club: head coach, offensive coordinator, defensive coordinator, special teams. The free-agent coach pool is intentionally excluded.

## Source and interpretation

- [2026 NFL Record & Fact Book](https://static.www.nfl.com/image/upload/league/apps/league-site/media-guides/2026/2026-Record-and-Fact-Book.pdf) supplies most birth-date citations indexed by PDF page; some use earlier league media guides, official school bios or a labeled public player/coach reference. Age is computed as of September 9, 2026, not the day of research. Blanks mean unverified; they do not mean zero or default. Names and assignments are seeded from the [32-team staff index](https://gridironexperts.com/nfl-coaches-list/), which is not an official source; cross-check against the NFL book and club staff bios before installation. The [NFL hiring tracker](https://www.nfl.com/news/nfl-coaching-gm-tracker-latest-news-interviews-developments-2026-hiring-cycle) corroborates hires but does not cover every holdover.
- Carolina Week 1 DC was Ejiro Evero. [The club later named Todd Wash interim DC](https://www.panthers.com/news/panthers-announce-changes-to-defensive-coaching-staff). The interim appointment is not folded into the opening-week file.
- [Tampa Bay's staff directory](https://www.buccaneers.com/team/coaches-roster/) lists no dedicated DC. Bowles is head coach and oversees the defense. This source CSV does not duplicate him or invent a second role holder to fill Madden's required slot.
- Term is the reported deal length, not Madden years remaining; do not copy the raw value into a remaining-years field for incumbent coaches. Salary is only populated when independently sourced; no real-world figures are guessed. Team-confirmed announcements and NFL Network reports are classified separately.
- Team and league staff photography may be used as visual references, not redistributed by default. The included club staff directory index provides visual references, with name presence checked separately from historical assignments. A directory is not proof that every coach has a usable headshot. No portrait, model or asset key is currently mapped. The production candidate should use existing generic likenesses when verified game-safe or original/licensed assets, with asset IDs tracked independently of names.

## Native integration gate

Parent workspace's MaddenAmp 2005 PC referential sample has 32 slots each for COPS 0–3 (including ST); verify the exact Patch 6 schema, age encoding, salary units, name lengths and contract semantics against local data rather than assuming the sample is the live writer. Existing owner/franchise saves and free-agent coaches stay unchanged. Join on verified franchise/team ID and role, not on current city text. A 16-byte coach display-name field in a reference sample is not permission to truncate; test long/display names explicitly. Preserve native coach IDs and references unless a mapping test proves identity can be replaced. Resolve Tampa's required-slot behavior before any write; leave native slot intact in the first test candidate rather than double-assigning Bowles.

After schema verification, build an out-of-place candidate with archive/hash receipts, merge by database member/field where it shares an archive, compare all untouched rows, then test stock roster and new franchise staff UI, preseason sim, rollover, and coach retain/fire/hire. Keep an existing franchise as a read-only compatibility check.

## December 16 contract audit

See [the separate 32-team audit](../Legacy%20League%20Data/Franchise/Coaches/2026-head-coach-contract-audit.csv) for sources, confidence, end seasons and remaining seasons at the 2026 opener. All 32 head-coach assignments match the [2026 league-wide coaching list](https://statz.ai/nfl/head-coaches) and the [2026 hiring-cycle record](https://www.nfl.com/news/nfl-coaching-gm-tracker-latest-news-interviews-developments-2026-hiring-cycle) for the new hires. No staff assignments or coordinator records were altered by this pass.

24 head coaches have a sourced deal length; three more have a sourced end season, so we can still calculate remaining seasons for 27. Five teams have no exact current term or end year I could verify: Green Bay, Los Angeles Rams, New England, San Francisco and Washington. Do not substitute an older contract, an unverified range or a default as fact. News published after Week 1 is used only where it describes deals already in force at the opener. One-year differences can arise from counting the signing calendar year versus the first covered NFL season; this audit uses inclusive football seasons and labels calculated endpoints. A team-confirmed hiring is not the same as a team-confirmed contract term.

For Stefanski’s birth month, league guides differ: the retained May date appears in the Vikings-era official bio and newer reporting, rather than the April shown in an earlier Cleveland-era guide. Coaching pay, likeness asset keys, the free-agent pool and Madden contract-field encoding were not changed in this pass.

## Installed integration
The roster composition and Owner Mode stages are in [League Data](../../../Franchise/League%20Data/README.md). The local test build uses the sourced remaining terms (one year where unknown), and the separate records data seeds career wins/losses/ties through 2025. Existing saves, likenesses, salaries and the free-agent coach pool are unchanged. This folder contains the sources for this batch, not an independent installer writer.
