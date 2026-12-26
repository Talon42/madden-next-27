# Franchise | Coaches

> Historical research and staging notes, kept for reference. For current installed status and the supported edit/test path, start with the [README](../../README.md).

**Research staging only.** This is not an installer mod, game database, or save patch. It describes the 2026 opening-week staff, aligned with new franchise creation. Four rows per club: head coach, offensive coordinator, defensive coordinator, special teams. The free-agent coach pool is intentionally excluded.

## Source and interpretation

- [2026 NFL Record & Fact Book](https://static.www.nfl.com/image/upload/league/apps/league-site/media-guides/2026/2026-Record-and-Fact-Book.pdf) supplies most birth-date citations indexed by PDF page; some use earlier league media guides, official school bios or a labeled public player/coach reference. Age is computed as of September 9, 2026, not the day of research. Blanks mean unverified; they do not mean zero or default. Names and assignments are seeded from the [32-team staff index](https://gridironexperts.com/nfl-coaches-list/), which is not an official source; cross-check against the NFL book and club staff bios before installation. The [NFL hiring tracker](https://www.nfl.com/news/nfl-coaching-gm-tracker-latest-news-interviews-developments-2026-hiring-cycle) corroborates hires but does not cover every holdover.
- Carolina Week 1 DC was Ejiro Evero. [The club later named Todd Wash interim DC](https://www.panthers.com/news/panthers-announce-changes-to-defensive-coaching-staff). The interim appointment is not folded into the opening-week file.
- [Tampa Bay's staff directory](https://www.buccaneers.com/team/coaches-roster/) lists no dedicated DC. Bowles is head coach and oversees the defense. This source CSV does not duplicate him or invent a second role holder to fill Madden's required slot.
- Term is the reported deal length, not Madden years remaining; do not copy the raw value into a remaining-years field for incumbent coaches. Salary is only populated when independently sourced; no real-world figures are guessed. Team-confirmed announcements and NFL Network reports are classified separately.
- Team and league staff photography may be used as visual references, not redistributed by default. The included club staff directory index provides visual references, with name presence checked separately from historical assignments. A directory is not proof that every coach has a usable headshot. No portrait, model or asset key is currently mapped. The production candidate should use existing generic likenesses when verified game-safe or original/licensed assets, with asset IDs tracked independently of names.

## Native integration gate

Parent workspace's MaddenAmp 2005 PC referential sample has 32 slots each for COPS 0-3 (including ST); verify the exact Patch 6 schema, age encoding, salary units, name lengths and contract semantics against local data rather than assuming the sample is the live writer. Existing owner/franchise saves and free-agent coaches stay unchanged. Join on verified franchise/team ID and role, not on current city text. A 16-byte coach display-name field in a reference sample is not permission to truncate; test long/display names explicitly. Preserve native coach IDs and references unless a mapping test proves identity can be replaced. Resolve Tampa's required-slot behavior before any write; leave native slot intact in the first test candidate rather than double-assigning Bowles.

After schema verification, build an out-of-place candidate with archive/hash receipts, merge by database member/field where it shares an archive, compare all untouched rows, then test stock roster and new franchise staff UI, preseason sim, rollover, and coach retain/fire/hire. Keep an existing franchise as a read-only compatibility check.

## December 16 contract audit

See [the separate 32-team audit](2026-head-coach-contract-audit.csv) for sources, confidence, end seasons and remaining seasons at the 2026 opener. All 32 head-coach assignments match the [2026 league-wide coaching list](https://statz.ai/nfl/head-coaches) and the [2026 hiring-cycle record](https://www.nfl.com/news/nfl-coaching-gm-tracker-latest-news-interviews-developments-2026-hiring-cycle) for the new hires. No staff assignments or coordinator records were altered by this pass.

24 head coaches have a sourced deal length; three more have a sourced end season, so we can still calculate remaining seasons for 27. Five teams have no exact current term or end year I could verify: Green Bay, Los Angeles Rams, New England, San Francisco and Washington. Do not substitute an older contract, an unverified range or a default as fact. News published after Week 1 is used only where it describes deals already in force at the opener. One-year differences can arise from counting the signing calendar year versus the first covered NFL season; this audit uses inclusive football seasons and labels calculated endpoints. A team-confirmed hiring is not the same as a team-confirmed contract term.

For Stefanski's birth month, league guides differ: the retained May date appears in the Vikings-era official bio and newer reporting, rather than the April shown in an earlier Cleveland-era guide. Coaching pay, likeness asset keys, the free-agent pool and Madden contract-field encoding were not changed in this pass.

## Installed integration
The roster composition and Owner Mode stages are in [League Data](../League%20Data/PC%20Integration.md). The local test build uses the sourced remaining terms (one year where unknown), and the separate records data seeds career wins/losses/ties through 2025. Existing saves, likenesses, salaries and the free-agent coach pool are unchanged. This folder contains the sources for this batch, not an independent installer writer.


2026 regular-season run/pass philosophy

Source: NFL.com official regular-season team passing and rushing statistics, captured December 19, 2026. The season is still underway; this is a season-to-date snapshot, not a final full-season total.
https://www.nfl.com/stats/team-stats/offense/passing/2026/reg/all
https://www.nfl.com/stats/team-stats/offense/rushing/2026/reg/all

Use dropbacks = official pass attempts + sacks; pass share = dropbacks/(dropbacks+rush attempts). This matches native BTES.tspa and tsra rather than ignoring sacks. Round the result to the nearest whole percentage point as COCH.COTR. Do not subtract another arbitrary offset: the controlled crossover measured +23 percentage points of actual pass share from +25 settings, and the four-point league-wide validation produced an almost exact match. The weighted current NFL share is 56.44%; unweighted 56.47%; the 32 rounded coach settings average 56.50.

Team           Att  Sacks Rush Pass %  COTR
49ers          421    21  409  51.94    52
Bears          438    28  418  52.71    53
Bengals        477    28  293  63.28    63
Bills          389    23  417  49.70    50
Broncos        428    19  344  56.51    57
Browns         415    48  346  57.23    57
Buccaneers     394    43  399  52.27    52
Cardinals      459    36  331  59.93    60
Chargers       415    50  385  54.71    55
Chiefs         444    16  345  57.14    57
Colts          411    30  379  53.78    54
Commanders     409    31  357  55.21    55
Cowboys        475    20  351  58.51    59
Dolphins       384    40  330  56.23    56
Eagles         439    47  322  60.15    60
Falcons        402    24  344  55.32    55
Giants         430    40  357  56.83    57
Jaguars        406    20  368  53.65    54
Jets           394    36  350  55.13    55
Lions          433    26  387  54.26    54
Packers        465    28  285  63.37    63
Panthers       470    39  338  60.09    60
Patriots       389    36  363  53.93    54
Raiders        451    35  330  59.56    60
Rams           454    23  380  55.66    56
Ravens         389    28  359  53.74    54
Saints         484    38  333  61.05    61
Seahawks       394    36  416  50.83    51
Steelers       440    35  316  60.05    60
Texans         482    28  328  60.86    61
Titans         418    27  331  57.35    57
Vikings        408    32  347  55.91    56

Head coaches use their own team’s current 2026 observed playcalling. Coordinators and special teams coaches retain independent offensive philosophies so future promotions do not clone their former head coach. Nineteen have recorded NFL head-coaching experience, including interim roles. The latest regular-season games actually coached determine COTR (no college seasons, playoff games or subsequent interim games). Sources: https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv and https://github.com/nflverse/nflverse-data/releases/tag/stats_team. The schedule coach field was corrected using official team announcements for Allen/Rizzi (2024 NO, 9/8 games), Ulbrich (2024 NYJ, final 12), Daboll (2025 NYG, first 10) and Fassel (2016 LA, final 3). Documented team pass share is a proxy for a coach’s philosophy, not an isolated causal coefficient.

Coach | Season | Club | Games | Att | Sacks | Rush | COTR
---|---:|---|---:|---:|---:|---:|---:
Brandon Staley | 2023 | LAC | 14 | 514 | 34 | 350 | 61
Brian Daboll | 2025 | NYG | 10 | 323 | 31 | 285 | 55
Brian Flores | 2021 | MIA | 17 | 615 | 40 | 442 | 60
Chris Tabor | 2023 | CAR | 6 | 177 | 22 | 178 | 53
Darren Rizzi | 2024 | NO | 8 | 262 | 15 | 187 | 60
Dennis Allen | 2024 | NO | 9 | 289 | 22 | 257 | 55
Frank Reich | 2023 | CAR | 11 | 409 | 43 | 267 | 63
Gus Bradley | 2016 | JAX | 14 | 548 | 30 | 334 | 63
Jeff Ulbrich | 2024 | NYJ | 12 | 417 | 27 | 250 | 64
John Fassel | 2016 | LA | 3 | 87 | 15 | 68 | 60
Jonathan Gannon | 2025 | ARI | 17 | 649 | 59 | 366 | 66
Josh McDaniels | 2023 | LV | 8 | 262 | 22 | 180 | 61
Matt Nagy | 2021 | CHI | 17 | 542 | 58 | 475 | 56
Mike McDaniel | 2025 | MIA | 17 | 479 | 38 | 432 | 54
Nathaniel Hackett | 2022 | DEN | 15 | 509 | 57 | 384 | 60
Raheem Morris | 2025 | ATL | 17 | 545 | 26 | 477 | 54
Steve Spagnuolo | 2017 | NYG | 4 | 176 | 5 | 116 | 61
Vance Joseph | 2018 | DEN | 16 | 588 | 34 | 393 | 61
Vic Fangio | 2021 | DEN | 17 | 541 | 40 | 455 | 56

For the 77 other assigned staff, generate a reproducible triangular draw (minimum 48%, mode 56.5%, maximum 65% pass) using Python Random seeded by "NEXT27-COTR-2026-v1|CCID|name"; round to nearest integer, redraw if it duplicates another assigned coach’s value on the same team. Real historical data may be outside that range or equal to a colleague. Draws are fictional stylistic estimates, not measured history. Free/unassigned coaches are unchanged. Current assignments are from 2026-week1-coaches.csv; the fictional Tampa DC vacancy also gets a draw. Authoritative values are the editable COCH tables; do not regenerate them at runtime.

Team | Role | CCID | Coach | COTR
---|---|---:|---|---:
ARI | HC | 30 | Mike LaFleur | 60
ARI | OC | 160 | Nathaniel Hackett | 60
ARI | DC | 226 | Nick Rallis | 57
ARI | ST | 227 | Michael Ghobrial | 54
ATL | HC | 97 | Kevin Stefanski | 55
ATL | OC | 96 | Tommy Rees | 60
ATL | DC | 112 | Jeff Ulbrich | 64
ATL | ST | 95 | Craig Aukerman | 51
BAL | HC | 24 | Jesse Minter | 54
BAL | OC | 126 | Declan Doyle | 56
BAL | DC | 127 | Anthony Weaver | 53
BAL | ST | 128 | Anthony Levine | 58
BUF | HC | 138 | Joe Brady | 50
BUF | OC | 223 | Pete Carmichael Jr. | 61
BUF | DC | 61 | Jim Leonhard | 60
BUF | ST | 125 | Jeff Rodgers | 56
CAR | HC | 50 | Dave Canales | 60
CAR | OC | 114 | Brad Idzik | 56
CAR | DC | 194 | Ejiro Evero | 63
CAR | ST | 116 | Tracy Smith | 57
CHI | HC | 124 | Ben Johnson | 53
CHI | OC | 220 | Press Taylor | 58
CHI | DC | 221 | Dennis Allen | 55
CHI | ST | 222 | Richard Hightower | 51
CIN | HC | 130 | Zac Taylor | 63
CIN | OC | 57 | Dan Pitcher | 50
CIN | DC | 201 | Al Golden | 51
CIN | ST | 173 | Darrin Simmons | 49
CLE | HC | 4 | Todd Monken | 57
CLE | OC | 169 | Travis Switzer | 55
CLE | DC | 10 | Mike Rutenberg | 59
CLE | ST | 68 | Byron Storer | 58
DAL | HC | 150 | Brian Schottenheimer | 59
DAL | OC | 108 | Klayton Adams | 53
DAL | DC | 85 | Christian Parker | 62
DAL | ST | 98 | Nick Sorensen | 58
DEN | HC | 3 | Sean Payton | 57
DEN | OC | 63 | Davis Webb | 54
DEN | DC | 197 | Vance Joseph | 61
DEN | ST | 224 | Darren Rizzi | 60
DET | HC | 14 | Dan Campbell | 54
DET | OC | 206 | Drew Petzing | 56
DET | DC | 0 | Kelvin Sheppard | 58
DET | ST | 110 | Dave Fipp | 57
GB | HC | 19 | Matt LaFleur | 63
GB | OC | 111 | Adam Stenavich | 58
GB | DC | 232 | Jonathan Gannon | 66
GB | ST | 104 | Cameron Achord | 55
HOU | HC | 31 | DeMeco Ryans | 61
HOU | OC | 147 | Nick Caley | 59
HOU | DC | 148 | Matt Burke | 49
HOU | ST | 149 | Frank Ross | 58
IND | HC | 5 | Shane Steichen | 54
IND | OC | 81 | Jim Bob Cooter | 61
IND | DC | 82 | Lou Anarumo | 55
IND | ST | 83 | Brian Mason | 49
JAX | HC | 115 | Liam Coen | 54
JAX | OC | 203 | Grant Udinski | 57
JAX | DC | 202 | Anthony Campanile | 51
JAX | ST | 137 | Heath Farwell | 61
KC | HC | 8 | Andy Reid | 57
KC | OC | 78 | Eric Bieniemy | 56
KC | DC | 190 | Steve Spagnuolo | 61
KC | ST | 80 | Dave Toub | 55
LAC | HC | 25 | Jim Harbaugh | 55
LAC | OC | 75 | Mike McDaniel | 54
LAC | DC | 93 | Chris O'Leary | 57
LAC | ST | 77 | Ryan Ficken | 58
LAR | HC | 23 | Sean McVay | 56
LAR | OC | 198 | Nathan Scheelhaase | 49
LAR | DC | 73 | Chris Shula | 50
LAR | ST | 131 | Ray Ventrone | 54
LV | HC | 87 | Klint Kubiak | 60
LV | OC | 233 | Andrew Janocko | 55
LV | DC | 234 | Rob Leonard | 58
LV | ST | 86 | Joe DeCamillis | 53
MIA | HC | 11 | Jeff Hafley | 56
MIA | OC | 240 | Bobby Slowik | 49
MIA | DC | 88 | Sean Duggan | 54
MIA | ST | 89 | Chris Tabor | 53
MIN | HC | 53 | Kevin O'Connell | 56
MIN | OC | 144 | Wes Phillips | 53
MIN | DC | 105 | Brian Flores | 60
MIN | ST | 195 | Matt Daniels | 61
NE | HC | 21 | Mike Vrabel | 54
NE | OC | 117 | Josh McDaniels | 61
NE | DC | 118 | Zak Kuhr | 57
NE | ST | 119 | Jeremy Springer | 53
NO | HC | 26 | Kellen Moore | 61
NO | OC | 132 | Doug Nussmeier | 60
NO | DC | 133 | Brandon Staley | 61
NO | ST | 134 | Phil Galiano | 59
NYG | HC | 16 | John Harbaugh | 57
NYG | OC | 225 | Matt Nagy | 56
NYG | DC | 139 | Dennard Wilson | 58
NYG | ST | 56 | Chris Horton | 50
NYJ | HC | 17 | Aaron Glenn | 55
NYJ | OC | 106 | Frank Reich | 63
NYJ | DC | 231 | Brian Duker | 59
NYJ | ST | 107 | Chris Banjo | 54
PHI | HC | 12 | Nick Sirianni | 60
PHI | OC | 90 | Sean Mannion | 58
PHI | DC | 91 | Vic Fangio | 56
PHI | ST | 92 | Michael Clay | 57
PIT | HC | 28 | Mike McCarthy | 60
PIT | OC | 238 | Brian Angelichio | 52
PIT | DC | 1 | Patrick Graham | 54
PIT | ST | 140 | Danny Crossman | 57
SEA | HC | 27 | Mike Macdonald | 51
SEA | OC | 135 | Brian Fleury | 59
SEA | DC | 64 | Aden Durde | 55
SEA | ST | 237 | Jay Harbaugh | 58
SF | HC | 193 | Kyle Shanahan | 52
SF | OC | 229 | Klay Kubiak | 56
SF | DC | 230 | Raheem Morris | 54
SF | ST | 204 | Brant Boyer | 60
TB | HC | 22 | Todd Bowles | 52
TB | OC | 69 | Zac Robinson | 58
TB | DC | 70 | M.Kiffin (fictional vacancy) | 51
TB | ST | 71 | Danny Smith | 60
TEN | HC | 29 | Robert Saleh | 57
TEN | OC | 141 | Brian Daboll | 55
TEN | DC | 142 | Gus Bradley | 63
TEN | ST | 143 | John Fassel | 60
WAS | HC | 236 | Dan Quinn | 55
WAS | OC | 235 | David Blough | 56
WAS | DC | 192 | Daronte Jones | 59
WAS | ST | 62 | Larry Izzo | 61

All 128 club staff identities are synchronized across STREAM.COCH.csv, TEMPLATES.COCH.csv and 32 club TEAMS copies. Verified exact CCID, name, role and matching opening franchise staff. No aggression, defense pass philosophy, RB split, age, contract or other fields changed. Test save 3_Coach2026 retains the same roster and schedule.

Native logic, crossover results and pace calibration: Franchise/Sim Stats/Technical Guide.md.

## Native coach philosophy

See Database/Research/Coaches/Coach Aggression.md for the exact quick-sim COTA gates, played-game decision record, head-coach loading paths, and verified played COTA rule predicates, the absence of CDTA operands in the stock played-game rule tree, and remaining verification limits.

Future franchise coaches
------------------------
Comparison of all 30 regular-season opening checkpoints in the December 19 joint draft/progression career found 222 newly appearing or renamed coach identities relative to the preceding season; every one had COTR=50. This includes genuine retired players (e.g. Travis Kelce and Trent Williams) and fictional replacements. Original coach identities retained their assigned styles. Native Patch 6 creates them via two separate COCH inserts: VA 0x710D48 passes the retiring player's name and new CCID (COTR argument at SQL-entry stack +0x9C); VA 0x721542 passes a newly allocated CCID and a placeholder name (COTR +0x54). Both hardcode 50 for COTR, COTA, CDTR and CDTA. Native table copies and subsequent promotions are not the generation routines.

The test-only coach personality hook changes only the COTR argument at these two calls. It uses a deterministic independent hash of CCID and the bounded native retiring-player name where available (fictional coach names are assigned after insertion). The mean of two discrete 0..17 draws plus 48, rounded upward on half points, gives a bounded triangular 48..65 pass share without advancing the game's RNG. Existing coach rows, coordinator promotions and manual philosophy settings are not touched. The fictional replacement uses the allocated ID, so reusing an ID can repeat a profile; it never inherits the prior team's profile. Source and focused tests: Franchise/Sim Stats/Source/CoachPersonalityPatch.h, CoachPersonalityTrial.cpp and Tests/CoachPersonalityTests.cpp. This is a candidate until an offseason rollover verifies created coaches on disk.

Offensive aggression profiles
-----------------------------
Source: NFLverse REG play-by-play (https://github.com/nflverse/nflverse-data/releases/tag/pbp) 2026 through 209 completed games (13-14 per team), plus the latest NFL head-coach/coordinator tenure years 2016, 2017, 2018, 2021-25. Verified 2026 schedule coach identities match all 32 opening head coaches. Eligible fourth-down choices: actual run/pass/punt/FG in Q1-3, absolute score margin <=14, 1-10 to go, own 30 or farther. Excludes obvious late desperation and null/no-play/penalty records. Stratify by yards to go (1,2,3-4,5-6,7-10) and opponent-end field coordinate (1-20,21-35,36-50,51-60,61-70). Estimate expected go count against the other teams in that football season, regularizing each cell with five same-distance observations. Set COTA=clamp(round(65+250*(actual-go - expected-go)/(eligible+30)),35,95). This shrinks small-sample estimates and anchors typical aggression at 65; values are modeled game-slider choices, not official NFL ratings. Coordinator history includes interim tenures with verified game ranges; the 77 others use a stable independent triangular draw 45..90, mode 65, seeded "NEXT27-COTA-2026-v1|CCID|name". CDTA is neutral 50 for every occupied assigned or unassigned coach row because Sol found no proven execution consumer. Newly generated and retired-player coaches already receive native CDTA=50 at both COCH insert calls; no hook rewrite needed. Run/pass and RB share unchanged. Fictional vacancy gets generated value. Source COCH tables synchronize the 128 assigned coaches; 8_CoachAgg2026 is a new same-seed controlled fixture, preserving the previous comparison seed.

Team | Role | CCID | Coach | COTA | Evidence (eligible / go / expected / shrink, with year/team/week range for former head coaches)
---|---|---:|---|---:|---
ARI | HC | 30 | Mike LaFleur | 58 | 2026 current team; 40 / 8 / 9.944 / -0.02777
ARI | OC | 160 | Nathaniel Hackett | 54 | HC tenure; 2022 / DEN / 1 / 16 / 53 / 6 / 9.684 / -0.04438
ARI | DC | 226 | Nick Rallis | 61 | generated
ARI | ST | 227 | Michael Ghobrial | 76 | generated
ATL | HC | 97 | Kevin Stefanski | 75 | 2026 current team; 41 / 12 / 9.187 / 0.03962
ATL | OC | 96 | Tommy Rees | 69 | generated
ATL | DC | 112 | Jeff Ulbrich | 75 | HC tenure; 2024 / NYJ / 6 / 18 / 41 / 14 / 11.192 / 0.03955
ATL | ST | 95 | Craig Aukerman | 62 | generated
BAL | HC | 24 | Jesse Minter | 63 | 2026 current team; 31 / 4 / 4.46 / -0.00754
BAL | OC | 126 | Declan Doyle | 58 | generated
BAL | DC | 127 | Anthony Weaver | 76 | generated
BAL | ST | 128 | Anthony Levine | 76 | generated
BUF | HC | 138 | Joe Brady | 77 | 2026 current team; 36 / 13 / 9.94 / 0.04636
BUF | OC | 223 | Pete Carmichael Jr. | 62 | generated
BUF | DC | 61 | Jim Leonhard | 58 | generated
BUF | ST | 125 | Jeff Rodgers | 66 | generated
CAR | HC | 50 | Dave Canales | 73 | 2026 current team; 40 / 12 / 9.766 / 0.03191
CAR | OC | 114 | Brad Idzik | 68 | generated
CAR | DC | 194 | Ejiro Evero | 64 | generated
CAR | ST | 116 | Tracy Smith | 83 | generated
CHI | HC | 124 | Ben Johnson | 63 | 2026 current team; 40 / 10 / 10.505 / -0.00722
CHI | OC | 220 | Press Taylor | 84 | generated
CHI | DC | 221 | Dennis Allen | 57 | HC tenure; 2024 / NO / 1 / 9 / 27 / 4 / 5.873 / -0.03285
CHI | ST | 222 | Richard Hightower | 77 | generated
CIN | HC | 130 | Zac Taylor | 64 | 2026 current team; 33 / 8 / 8.132 / -0.0021
CIN | OC | 57 | Dan Pitcher | 75 | generated
CIN | DC | 201 | Al Golden | 68 | generated
CIN | ST | 173 | Darrin Simmons | 75 | generated
CLE | HC | 4 | Todd Monken | 54 | 2026 current team; 38 / 6 / 9.024 / -0.04447
CLE | OC | 169 | Travis Switzer | 48 | generated
CLE | DC | 10 | Mike Rutenberg | 67 | generated
CLE | ST | 68 | Byron Storer | 72 | generated
DAL | HC | 150 | Brian Schottenheimer | 70 | 2026 current team; 37 / 11 / 9.715 / 0.01918
DAL | OC | 108 | Klayton Adams | 70 | generated
DAL | DC | 85 | Christian Parker | 60 | generated
DAL | ST | 98 | Nick Sorensen | 62 | generated
DEN | HC | 3 | Sean Payton | 58 | 2026 current team; 41 / 5 / 6.96 / -0.0276
DEN | OC | 63 | Davis Webb | 59 | generated
DEN | DC | 197 | Vance Joseph | 63 | HC tenure; 2018 / DEN / 1 / 17 / 50 / 5 / 5.716 / -0.00894
DEN | ST | 224 | Darren Rizzi | 64 | HC tenure; 2024 / NO / 10 / 18 / 24 / 5 / 5.255 / -0.00471
DET | HC | 14 | Dan Campbell | 87 | 2026 current team; 33 / 10 / 4.52 / 0.08699
DET | OC | 206 | Drew Petzing | 74 | generated
DET | DC | 0 | Kelvin Sheppard | 67 | generated
DET | ST | 110 | Dave Fipp | 73 | generated
GB | HC | 19 | Matt LaFleur | 73 | 2026 current team; 40 / 12 / 9.745 / 0.03221
GB | OC | 111 | Adam Stenavich | 56 | generated
GB | DC | 232 | Jonathan Gannon | 54 | HC tenure; 2025 / ARI / 1 / 18 / 31 / 2 / 4.707 / -0.04438
GB | ST | 104 | Cameron Achord | 63 | generated
HOU | HC | 31 | DeMeco Ryans | 57 | 2026 current team; 36 / 9 / 10.99 / -0.03015
HOU | OC | 147 | Nick Caley | 68 | generated
HOU | DC | 148 | Matt Burke | 85 | generated
HOU | ST | 149 | Frank Ross | 58 | generated
IND | HC | 5 | Shane Steichen | 61 | 2026 current team; 36 / 11 / 12.095 / -0.0166
IND | OC | 81 | Jim Bob Cooter | 56 | generated
IND | DC | 82 | Lou Anarumo | 65 | generated
IND | ST | 83 | Brian Mason | 68 | generated
JAX | HC | 115 | Liam Coen | 68 | 2026 current team; 35 / 11 / 10.278 / 0.01111
JAX | OC | 203 | Grant Udinski | 56 | generated
JAX | DC | 202 | Anthony Campanile | 64 | generated
JAX | ST | 137 | Heath Farwell | 80 | generated
KC | HC | 8 | Andy Reid | 64 | 2026 current team; 39 / 13 / 13.292 / -0.00424
KC | OC | 78 | Eric Bieniemy | 66 | generated
KC | DC | 190 | Steve Spagnuolo | 63 | HC tenure; 2017 / NYG / 14 / 17 / 15 / 1 / 1.437 / -0.0097
KC | ST | 80 | Dave Toub | 66 | generated
LAC | HC | 25 | Jim Harbaugh | 51 | 2026 current team; 40 / 3 / 7.054 / -0.05791
LAC | OC | 75 | Mike McDaniel | 64 | HC tenure; 2025 / MIA / 1 / 18 / 37 / 6 / 6.259 / -0.00387
LAC | DC | 93 | Chris O'Leary | 61 | generated
LAC | ST | 77 | Ryan Ficken | 71 | generated
LAR | HC | 23 | Sean McVay | 71 | 2026 current team; 34 / 10 / 8.505 / 0.02336
LAR | OC | 198 | Nathan Scheelhaase | 51 | generated
LAR | DC | 73 | Chris Shula | 59 | generated
LAR | ST | 131 | Ray Ventrone | 58 | generated
LV | HC | 87 | Klint Kubiak | 67 | 2026 current team; 31 / 6 / 5.504 / 0.00813
LV | OC | 233 | Andrew Janocko | 63 | generated
LV | DC | 234 | Rob Leonard | 64 | generated
LV | ST | 86 | Joe DeCamillis | 63 | generated
MIA | HC | 11 | Jeff Hafley | 71 | 2026 current team; 37 / 10 / 8.518 / 0.02212
MIA | OC | 240 | Bobby Slowik | 71 | generated
MIA | DC | 88 | Sean Duggan | 55 | generated
MIA | ST | 89 | Chris Tabor | 87 | HC tenure; 2023 / CAR / 13 / 18 / 22 / 9 / 4.477 / 0.08699
MIN | HC | 53 | Kevin O'Connell | 58 | 2026 current team; 39 / 7 / 8.839 / -0.02665
MIN | OC | 144 | Wes Phillips | 60 | generated
MIN | DC | 105 | Brian Flores | 55 | HC tenure; 2021 / MIA / 1 / 18 / 42 / 6 / 8.928 / -0.04066
MIN | ST | 195 | Matt Daniels | 82 | generated
NE | HC | 21 | Mike Vrabel | 78 | 2026 current team; 43 / 11 / 7.082 / 0.05367
NE | OC | 117 | Josh McDaniels | 64 | HC tenure; 2023 / LV / 1 / 8 / 20 / 4 / 4.262 / -0.00523
NE | DC | 118 | Zak Kuhr | 60 | generated
NE | ST | 119 | Jeremy Springer | 85 | generated
NO | HC | 26 | Kellen Moore | 62 | 2026 current team; 37 / 10 / 10.863 / -0.01288
NO | OC | 132 | Doug Nussmeier | 54 | generated
NO | DC | 133 | Brandon Staley | 72 | HC tenure; 2023 / LAC / 1 / 15 / 41 / 12 / 9.962 / 0.0287
NO | ST | 134 | Phil Galiano | 65 | generated
NYG | HC | 16 | John Harbaugh | 69 | 2026 current team; 36 / 10 / 8.832 / 0.0177
NYG | OC | 225 | Matt Nagy | 67 | HC tenure; 2021 / CHI / 1 / 18 / 47 / 15 / 14.275 / 0.00941
NYG | DC | 139 | Dennard Wilson | 72 | generated
NYG | ST | 56 | Chris Horton | 69 | generated
NYJ | HC | 17 | Aaron Glenn | 57 | 2026 current team; 50 / 8 / 10.693 / -0.03366
NYJ | OC | 106 | Frank Reich | 73 | HC tenure; 2023 / CAR / 1 / 12 / 33 / 10 / 7.991 / 0.03188
NYJ | DC | 231 | Brian Duker | 62 | generated
NYJ | ST | 107 | Chris Banjo | 70 | generated
PHI | HC | 12 | Nick Sirianni | 70 | 2026 current team; 39 / 10 / 8.495 / 0.02181
PHI | OC | 90 | Sean Mannion | 72 | generated
PHI | DC | 91 | Vic Fangio | 68 | HC tenure; 2021 / DEN / 1 / 18 / 54 / 12 / 11.002 / 0.01189
PHI | ST | 92 | Michael Clay | 69 | generated
PIT | HC | 28 | Mike McCarthy | 64 | 2026 current team; 46 / 7 / 7.294 / -0.00387
PIT | OC | 238 | Brian Angelichio | 64 | generated
PIT | DC | 1 | Patrick Graham | 65 | generated
PIT | ST | 140 | Danny Crossman | 61 | generated
SEA | HC | 27 | Mike Macdonald | 57 | 2026 current team; 34 / 5 / 7.031 / -0.03174
SEA | OC | 135 | Brian Fleury | 74 | generated
SEA | DC | 64 | Aden Durde | 64 | generated
SEA | ST | 237 | Jay Harbaugh | 65 | generated
SF | HC | 193 | Kyle Shanahan | 60 | 2026 current team; 30 / 8 / 9.261 / -0.02101
SF | OC | 229 | Klay Kubiak | 67 | generated
SF | DC | 230 | Raheem Morris | 69 | HC tenure; 2025 / ATL / 1 / 18 / 61 / 12 / 10.426 / 0.0173
SF | ST | 204 | Brant Boyer | 63 | generated
TB | HC | 22 | Todd Bowles | 65 | 2026 current team; 42 / 7 / 6.992 / 0.00011
TB | OC | 69 | Zac Robinson | 56 | generated
TB | DC | 70 | M.Kiffin (fictional vacancy) | 60 | generated
TB | ST | 71 | Danny Smith | 73 | generated
TEN | HC | 29 | Robert Saleh | 64 | 2026 current team; 39 / 9 / 9.253 / -0.00366
TEN | OC | 141 | Brian Daboll | 61 | HC tenure; 2025 / NYG / 1 / 10 / 30 / 7 / 7.85 / -0.01417
TEN | DC | 142 | Gus Bradley | 68 | HC tenure; 2016 / JAX / 1 / 15 / 40 / 5 / 4.193 / 0.01153
TEN | ST | 143 | John Fassel | 78 | HC tenure; 2016 / LA / 15 / 17 / 10 / 3 / 0.982 / 0.05046
WAS | HC | 236 | Dan Quinn | 49 | 2026 current team; 41 / 4 / 8.618 / -0.06504
WAS | OC | 235 | David Blough | 76 | generated
WAS | DC | 192 | Daronte Jones | 49 | generated
WAS | ST | 62 | Larry Izzo | 69 | generated

Opening coach COTR/COTA/CDTA values are staged in the canonical 34 COCH copies. The shared runtime assigns new retired-player and fictional coaches distinct offensive philosophies and retains neutral defensive aggression. Four retired-player coaches were verified in the 2027 rollover; fictional replacement creation remains a long-run validation item. See Franchise/Sim Stats/Technical Guide.md.

2026 injury-aware running-back usage calibration (proposal)
-----------------------------------------------------------
209 completed NFL games, 418 team-games through Dec 19 2026; NFLverse public weekly stats, PFR snap counts and injury reports, joined by GSIS-to-PFR ID where available, else unique normalized player/team/week identity. For each team pick top two RBs by season carries; condition on both recording offensive snaps and combined >=8 carries, neither explicitly Out/Doubtful in injury report. Exclude missing/ambiguous identities, compare minimum 10% and 20% snap share as sensitivity checks; within-game injuries and workload limits cannot be conclusively identified from game-level snapshots. Use the larger concurrent carry share to infer lead (season total rank can reverse due to injuries). 29 teams with at least four overlapping games averaged 29.2% secondary share, unweighted by team. Three teams have two matched games; estimates shrink toward league prior with four pseudo-games. Do not interpret sparse results as definitive coach tendencies. CRBT sets native lead-HB weight, not observed season carry share. In 1_PlayerEndA/B, both opening HBs had >=1 carry and combined >=8: CRBT 50 yielded mean actual lead 50.1% (7 teams), CRBT 70 61.1% (2), 79 68.4% (4), 85 73.1% (2), 90 77.8% (13). Earlier randomized crossover from 50->90 raised opening HB1 share 14.57pp, 17.72pp in eligible matched fixtures. First-pass inverse of observed response: CRBT=round(clamp(50+(targetLead-50)/0.6925,50,100)); estimate, not exact formula. Re-evaluate after rushing role allocation and matched pair. Existing opening roster depth must not be swapped solely to match names and no historical/created-coach changes have been applied yet.
Sources: https://github.com/nflverse/nflverse-data/releases/download/stats_player/stats_player_week_2026.csv (e9ddd87e38252fd5d10b1337767b2afe0cd5bc592e3e7939e3accec88c310422), snap_counts/snap_counts_2026.csv (6bd72fd2d2efd10614ec6b9ee61c19f3f9c47dd18086994aeffaef61488ce003), injuries/injuries_2026.csv (e6d0a5ac6609d90bab38a7ec240aebe70cf7e9df32716d1d85892e746d9d33a9), same release base. Each line gives inferred lead/secondary, matched games, observed lead%, shrink target%, proposed CRBT, and raw second-listed season-carry leader share at 10% and 20% snap thresholds (may reverse if role changes).
ARI Jeremiyah Love Tyler Allgeier games 6 raw lead 62.3 target lead 65.7 CRBT 73 snap sensitivity 62.3 65.7
ATL Bijan Robinson Brian Robinson games 6 raw lead 67.7 target lead 68.9 CRBT 77 snap sensitivity 32.3 33.3
BAL Derrick Henry Justice Hill games 13 raw lead 81.2 target lead 78.8 CRBT 92 snap sensitivity 18.8 18.8
BUF James Cook Ray Davis games 12 raw lead 91.8 target lead 86.6 CRBT 100 snap sensitivity 9.0 18.8
CAR Chuba Hubbard Trevor Etienne games 7 raw lead 87.9 target lead 81.7 CRBT 96 snap sensitivity 15.7 46.2
CHI D'Andre Swift Kyle Monangai games 7 raw lead 53.9 target lead 60.0 CRBT 65 snap sensitivity 46.1 46.1
CIN Chase Brown Samaje Perine games 13 raw lead 64.1 target lead 65.7 CRBT 73 snap sensitivity 35.9 35.9
CLE Quinshon Judkins Raheim Sanders games 6 raw lead 86.7 target lead 80.3 CRBT 94 snap sensitivity 11.0 10.3
DAL Javonte Williams Tyler Goodson games 6 raw lead 74.7 target lead 73.1 CRBT 83 snap sensitivity 25.3 26.7
DEN Jonah Coleman J.K. Dobbins games 6 raw lead 66.4 target lead 68.2 CRBT 76 snap sensitivity 36.5 43.4
DET Jahmyr Gibbs Sione Vaki games 12 raw lead 83.3 target lead 80.2 CRBT 94 snap sensitivity 16.7 20.0
GB Josh Jacobs Kaleb Johnson games 2 raw lead 53.7 target lead 65.1 CRBT 72 snap sensitivity 46.3 0.0
HOU David Montgomery Woody Marks games 7 raw lead 54.5 target lead 60.4 CRBT 65 snap sensitivity 54.5 59.8
IND Jonathan Taylor Seth McGowan games 11 raw lead 76.4 target lead 74.9 CRBT 86 snap sensitivity 25.5 30.6
JAX Bhayshul Tuten Chris Rodriguez Jr. games 10 raw lead 71.5 target lead 71.3 CRBT 81 snap sensitivity 28.5 34.1
KC Kenneth Walker III Emmett Johnson games 10 raw lead 87.6 target lead 82.8 CRBT 97 snap sensitivity 12.4 15.2
LA Blake Corum Kyren Williams games 13 raw lead 50.6 target lead 55.4 CRBT 58 snap sensitivity 49.4 47.5
LAC Omarion Hampton Keaton Mitchell games 13 raw lead 77.1 target lead 75.6 CRBT 87 snap sensitivity 25.9 27.1
LV Ashton Jeanty Mike Washington Jr. games 13 raw lead 61.1 target lead 63.4 CRBT 69 snap sensitivity 40.2 49.2
MIA Ollie Gordon II Jaylen Wright games 8 raw lead 79.1 target lead 76.3 CRBT 88 snap sensitivity 22.1 36.0
MIN Jordan Mason Aaron Jones games 9 raw lead 58.0 target lead 61.9 CRBT 67 snap sensitivity 58.0 58.0
NE Rhamondre Stevenson Corey Kiner games 13 raw lead 66.7 target lead 67.7 CRBT 76 snap sensitivity 35.7 38.3
NO Travis Etienne Kendre Miller games 2 raw lead 62.9 target lead 68.2 CRBT 76 snap sensitivity 37.1 50.0
NYG Cam Skattebo Devin Singletary games 7 raw lead 78.6 target lead 75.8 CRBT 87 snap sensitivity 23.7 26.8
NYJ Breece Hall Braelon Allen games 8 raw lead 59.8 target lead 63.5 CRBT 69 snap sensitivity 59.8 59.8
PHI Saquon Barkley Will Shipley games 8 raw lead 69.8 target lead 70.1 CRBT 79 snap sensitivity 26.9 15.4
PIT Jaylen Warren Rico Dowdle games 10 raw lead 64.6 target lead 66.4 CRBT 74 snap sensitivity 35.4 38.0
SEA Zach Charbonnet Emanuel Wilson games 2 raw lead 63.1 target lead 68.2 CRBT 76 snap sensitivity 63.1 63.1
SF Christian McCaffrey Kaelon Black games 14 raw lead 63.1 target lead 64.8 CRBT 71 snap sensitivity 36.9 40.5
TB Bucky Irving Kenny Gainwell games 11 raw lead 74.9 target lead 73.8 CRBT 84 snap sensitivity 25.1 26.4
TEN Tony Pollard Tyjae Spears games 7 raw lead 81.4 target lead 77.5 CRBT 90 snap sensitivity 18.6 18.6
WAS Jacory Croskey-Merritt Rachaad White games 8 raw lead 75.0 target lead 73.6 CRBT 84 snap sensitivity 27.5 27.5


Carry-split trial implementation
---------------------------------
Current HC and assistant calculations applied to the test build only; the validated previous sim/coach stage remains pinned, not promoted. Historical assistant inputs use the actual last NFL head-coaching tenure (including interim stints), 4-game league shrinkage, identical mutual-snap and injury-report criteria. Source weekly and injuries are NFLverse for the years below; PFR snap counts were already cached under Rosters/Working Data/CareerStats. Exact results (CCID, name, year, team, first/last week, eligible games, lead %, proposed CRBT, leading season pair, injury source):
HIST 160 Nathaniel Hackett 2022 DEN 1 16 5 62.4 73 Latavius Murray | Melvin Gordon inj_source True
HIST 112 Jeff Ulbrich 2024 NYJ 6 18 11 74.6 84 Breece Hall | Braelon Allen inj_source True
HIST 221 Dennis Allen 2024 NO 1 9 8 79.1 88 Alvin Kamara | Jamaal Williams inj_source True
HIST 197 Vance Joseph 2018 DEN 1 17 13 58.1 66 Phillip Lindsay | Royce Freeman inj_source True
HIST 224 Darren Rizzi 2024 NO 10 18 2 53.7 72 Alvin Kamara | Kendre Miller inj_source True
HIST 232 Jonathan Gannon 2025 ARI 1 18 8 51.5 61 Michael Carter | Bam Knight inj_source True
HIST 190 Steve Spagnuolo 2017 NYG 14 17 4 50.0 65 Orleans Darkwa | Wayne Gallman inj_source True
HIST 75 Mike McDaniel 2025 MIA 1 18 16 79.6 90 De'Von Achane | Ollie Gordon II inj_source True
HIST 89 Chris Tabor 2023 CAR 13 18 6 78.9 87 Chuba Hubbard | Miles Sanders inj_source True
HIST 105 Brian Flores 2021 MIA 1 18 5 62.8 74 Myles Gaskin | Duke Johnson inj_source True
HIST 117 Josh McDaniels 2023 LV 1 8 5 87.1 93 Josh Jacobs | Zamir White inj_source True
HIST 133 Brandon Staley 2023 LAC 1 15 11 69.8 79 Austin Ekeler | Joshua Kelley inj_source True
HIST 225 Matt Nagy 2021 CHI 1 18 12 89.1 100 David Montgomery | Khalil Herbert inj_source True
HIST 106 Frank Reich 2023 CAR 1 12 10 50.5 59 Chuba Hubbard | Miles Sanders inj_source True
HIST 91 Vic Fangio 2021 DEN 1 18 16 53.0 59 Melvin Gordon | Javonte Williams inj_source True
HIST 230 Raheem Morris 2025 ATL 1 18 17 66.7 75 Bijan Robinson | Tyler Allgeier inj_source True
HIST 141 Brian Daboll 2025 NYG 1 10 6 57.5 69 Cam Skattebo | Tyrone Tracy Jr. inj_source True
HIST 142 Gus Bradley 2016 JAX 1 15 9 60.0 69 T.J. Yeldon | Chris Ivory inj_source True
HIST 143 John Fassel 2016 LA 15 17 3 87.9 91 Todd Gurley | Malcolm Brown inj_source True

All 200 unique occupied coach IDs reconciled (474 copies, 34 source CSVs); 32 current and 19 historical coach profiles measured, 149 unknown/unassigned hashed triangular draws 55..100. The independent hash is implemented in Franchise/Sim Stats/Source/CoachPersonalityPatch.h (seed 0x43524254, CCID and up to 17 bytes of name, salts 0x71a2d3f5 and 0xc49e806b). Exact measured assignments:
RBSETTING 3 S.Payton 0 4 76 measured
RBSETTING 4 T.Monken 0 5 94 measured
RBSETTING 5 S.Steichen 0 10 86 measured
RBSETTING 8 A.Reid 0 9 97 measured
RBSETTING 11 J.Hafley 0 12 88 measured
RBSETTING 12 N.Sirianni 0 13 79 measured
RBSETTING 14 D.Campbell 0 19 94 measured
RBSETTING 16 J.Harbaugh 0 16 87 measured
RBSETTING 17 A.Glenn 0 18 69 measured
RBSETTING 19 M.LaFleur 0 20 72 measured
RBSETTING 21 M.Vrabel 0 22 76 measured
RBSETTING 22 T.Bowles 0 6 84 measured
RBSETTING 23 S.McVay 0 24 58 measured
RBSETTING 24 J.Minter 0 25 92 measured
RBSETTING 25 J.Harbaugh 0 8 87 measured
RBSETTING 26 K.Moore 0 27 76 measured
RBSETTING 27 M.Macdonald 0 28 76 measured
RBSETTING 28 M.McCarthy 0 29 74 measured
RBSETTING 29 R.Saleh 0 30 90 measured
RBSETTING 30 M.LaFleur 0 7 73 measured
RBSETTING 31 D.Ryans 0 32 65 measured
RBSETTING 50 D.Canales 0 21 96 measured
RBSETTING 53 K.O'Connell 0 31 67 measured
RBSETTING 75 M.McDaniel 1 8 90 measured
RBSETTING 87 K.Kubiak 0 23 69 measured
RBSETTING 89 C.Tabor 3 12 87 measured
RBSETTING 91 V.Fangio 2 13 59 measured
RBSETTING 97 K.Stefanski 0 14 77 measured
RBSETTING 105 B.Flores 2 31 74 measured
RBSETTING 106 F.Reich 1 18 59 measured
RBSETTING 112 J.Ulbrich 2 14 84 measured
RBSETTING 115 L.Coen 0 17 81 measured
RBSETTING 117 J.McDaniels 1 22 93 measured
RBSETTING 124 B.Johnson 0 1 65 measured
RBSETTING 130 Z.Taylor 0 2 73 measured
RBSETTING 133 B.Staley 2 27 79 measured
RBSETTING 138 J.Brady 0 3 100 measured
RBSETTING 141 B.Daboll 1 30 69 measured
RBSETTING 142 G.Bradley 2 30 69 measured
RBSETTING 143 J.Fassel 3 30 91 measured
RBSETTING 150 B.Schottenheim 0 11 83 measured
RBSETTING 160 N.Hackett 1 7 73 measured
RBSETTING 190 S.Spagnuolo 2 9 65 measured
RBSETTING 193 K.Shanahan 0 15 71 measured
RBSETTING 197 V.Joseph 2 4 66 measured
RBSETTING 221 D.Allen 2 1 88 measured
RBSETTING 224 D.Rizzi 3 4 72 measured
RBSETTING 225 M.Nagy 1 16 100 measured
RBSETTING 230 R.Morris 2 15 75 measured
RBSETTING 232 J.Gannon 2 20 61 measured
RBSETTING 236 D.Quinn 0 26 84 measured

Verified 462 changed CRBT cells in both source and test archive copies; all other cells and table extents unchanged. The matched 2_PlayerRB.fra differs from 1_PlayerStat only in 125 coach CRBT cells plus native bookkeeping; original save preserved. Existing generated-coach profiles are deterministic estimates, not attributed real-world data. No live engine carry-selection code changed.


The 462 CRBT cells are included in the December 20 canonical installer stage; all other archive table fields were unchanged. Native RB carry-selection code remains stock. The complete release runtime includes generated-coach CRBT preference; its synthetic/native guards pass, but new-coach RB insertion still needs in-game rollover validation. All 128 current coach profiles persisted in both approved 4_PlayerEnd seasons.

Offseason staffing stall
------------------------
The visible coaching menu is not the last hiring step. Advancing to
the offseason runs CPU hiring (RVA 3124F0) before draft generation
(RVA 32FF10). The stock hiring loop retries if it encountered a
vacancy, even if a complete pass could not fill it.

Post2029 in run 170913-27279 reproduces the stall intermittently. In
seven successive retry passes, Tampa Bay's special-teams job had 104
eligibility rejections per pass: 88 lateral moves by employed staff,
15 rejected by the owner check for a candidate already tied to an
offer, and one already on Tampa Bay's staff. No salary checks
rejected candidates. Live stack samples showed four otherwise
unattached candidates (COCH.TGID 1009) with a different club already
in OWSC.SCOT. The same checkpoint has also advanced and produced a
draft class. This is not evidence of a salary limit or fullback
draft-generation bug. The exact initial vacancy trigger
and the influence of earlier season results were not isolated.

Reproduce with the untouched Post2029 checkpoint and the desktop
observation-only build; choose Off-Season Schedule. MaddenMods.log
records offseason-stage, coach-hiring and coach-eligibility. Do not
compare counts across attempts without their separate entry markers.
The same checkpoint also reproduced a desktop-trial fallback failure.
Tampa Bay obtained a newly generated candidate and a valid market record:
salary 27 units, requested term two years, and allowed salary 13-379.
The trial sent 27 units for one year. The native submission returned 0,
but offer verification returned 0 (not booked) and no draft call began.
The UI can move on without updating the season on disk. Do not accept
a camp screenshot as proof of rollover; validate SEAI.SEYR and phase.
A replay matching that demand (27 units for two years) failed the
same offer verification, so term alone did not explain the failure.
The next desktop trial supplies a verified unclaimed candidate and
retries Madden's existing hiring pass rather than submitting an offer
directly. In a replay with two Tampa Bay vacancies, two ordinary
passes left the defensive and special-teams roles vacant. The trial
added free candidates 8 and 42. Madden claimed both for Tampa Bay,
both vacancies cleared, and draft generation returned successfully.
This verifies the CPU retry on that checkpoint, not the manual-team
path or long-run reliability. A replay that never uses the fallback
is not a fallback test.

No production hiring change was installed or staged.
