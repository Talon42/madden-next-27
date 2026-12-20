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
