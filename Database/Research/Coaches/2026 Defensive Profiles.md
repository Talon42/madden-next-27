Opening 2026 defensive coach profiles
=====================================

Research candidate only. Database CSVs, installed game, saves, runtime
and staging were left untouched. See Franchise/Sim Stats/Quick Sim
Defensive Coaching Design.md for what these preference indices would do.

Cutoff and sources
------------------

Roster identity is Database/Research/Coaches/2026-week1-coaches.csv,
anchored to the project's opening-week reference (ages at September 9,
2026). Source sample is NFL regular-season snaps through 2025, with no
2026 play data or post-opening staffing changes used. The dated role
sources can describe decisions that were already true at the opener.
This differs deliberately from the original documented offensive build,
which used 2026 in-season head-coach/team calls and recent NFL HC
history or deterministic draws for assistants. Its generated and
retired-player profiles share one deterministic hash family. The
documented offensive baseline does not establish universal OC-to-HC
inheritance. This defensive candidate implements the requested
team-defense inheritance on its own.

Play-level source: FTN Data via nflverse (CC BY-SA 4.0), joined to
nflverse PBP by (nflverse_game_id, nflverse_play_id). 2022-25 are
fully pre-opening samples. No vendor sources are blended to fill
holes. The derived CSV with FTN aggregates is distributed under
the same license. The source receipt pins all input assets and
local native files by SHA-256.

- FTN loader and attribution:
  https://nflreadr.nflverse.com/reference/load_ftn_charting.html
- FTN charting dictionary:
  https://nflreadr.nflverse.com/articles/dictionary_ftn_charting.html
- NFL participation source/cadence:
  https://nflreadr.nflverse.com/articles/nflverse_data_schedule.html
- Play-caller tenures and week splits (secondary cross-check):
  https://nfl2mindrill.com/play-callers
- Real NFL trends (different denominators; context only):
  https://www.nfl.com/stats/ngs/trends
- FTN license: https://creativecommons.org/licenses/by-sa/4.0/

Measures and exact mapping
--------------------------

1. Restrict to PBP regular-season run/pass records in Q1-Q3, absolute
   pre-snap lead <=14, down 1-4, 1-30 yards to go, and legal field
   position. Exclude kneels, spikes and nullified plays. The Run /
   Pass Focus sample uses first or second down, with 4..11 charted box
   defenders. The score is 7 minus defenders in box. More light
   boxes mean higher Pass Focus (CDTR). Light <=6 and heavy >=8 are
   diagnostic rates. Box size is a pre-snap alignment proxy, not
   charted defensive intent. Safety shells and defensive personnel
   are separate choices. Do not substitute 4-3/3-4 or man/zone,
   and do not use pass/run efficiency or opponent play mix as the
   coaching signal.
2. Contain / Pressure sample uses charted QB dropbacks with 1..11
   rushers. Score 1 if at least five rushed, otherwise 0. This is
   an extra-rusher input, not a pressure success statistic. The
   separate charted second-level blitz flag (n_blitzers>0) is a
   diagnostic. Keep definitions separate, since an exchange can
   send a second-level rusher while still rushing only four.
   Completion, sacks, takeaways and EPA play no role in the score.
3. Within each season, compare every snap against other defenses
   that faced the same offense in the same state. State uses down,
   distance bins 1-3/4-7/8-10/11-30, score bins trailing by 4-14,
   within 3, or ahead by 4-14 from the offense's view, red-zone
   flag (opponent 20 or closer), and for box size the charted
   offensive backfield count (capped at 3, missing separate).
   Drop the watched defense from each expectation. Require 25
   comparables, with backoff to league same state, then league
   same down/distance and backfield, then league overall. Compute
   observed minus expected. This adjusts for schedule and coarse
   box context. Same offense does not mean same personnel on
   each snap. No full personnel/shell join or player-talent
   isolation was performed. Defensive formations therefore
   remain a potential source of team/caller confounding.
4. Pool verified stints, using 0.65^(2025-season) and an additional
   weight of 0.75 for a different historical club. Use only
   explicitly listed older or partial stints. Require at least
   125 effective snaps per metric. Shrink the weighted sum of
   residuals by dividing it by effective snaps + 250. Multiply by
   25 CDTR points per adjusted lightness in defenders, or 140
   CDTA points per adjusted share of five-plus calls (1.4 points
   per percentage point). Translate measured scores by a common
   offset to mean 50 within 35..65, then round by largest
   fractional remainder with club key as deterministic tie-break.
   Keep no-history/insufficient roles at measured-missing neutral
   50. This gives exact equal-club mean 50 without pretending a
   five-plus-rusher rate is the in-game slider value.
5. Confidence: high for measured input counts/league rates; moderate
   for a current caller with recent same-team charting; lower for
   transfers, short stints, and older history. CDTA is a relatively
   direct play-design proxy. CDTR is lower confidence because the
   box also responds to offensive surfaces and substitutions.
   Weights, conversion slopes, range and neutral padding are
   engineering choices for a matched simulation trial. Use
   the empirical counts and uncertainty for interpretation.

Coverage and candidate readback
-------------------------------

The 2025 controlled sample retained 16,670 of 16,710 early-down
eligible box snaps and 12,735 of 12,772 eligible dropbacks with
rush count. It averaged 6.333 box defenders, 63.58% light boxes
and 5.36% heavy boxes. Five-plus rushers occurred on 27.29% of
selected dropbacks, and a second-level blitzer on 29.63% of
eligible charted dropbacks under that distinct definition.
These are rates from the defined sample, not official season
figures covering all situations. Rate outputs for individual
staff in the candidate are raw observed values over their used
stints, while the residuals are weighted and the slider is
also shrunk and centered.

Of 32 opening team profiles, 25 have usable prior witnesses on
both measures. BUF, CLE, DAL, LAC, LV and WAS have no verified
pre-cutoff charted NFL calling stint in our selected history and
stay neutral for both measures. No 2025 Denver defense is
assigned to Jim Leonhard merely because he assisted there.
Jonathan Gannon has a 2022 Philadelphia witness and receives
the least recent weight. The 128 assigned native rows share
their team profile across HC/OC/DC/ST. ST inheritance is a
consistent team-context default for the otherwise unspecified
assigned role. New hires or promotions outside the opening
roster should keep their own saved values. Reapplying a
team-inheritance policy dynamically is a separate feature.

Opening exceptions to titled DC attribution:

- BAL uses Jesse Minter's Chargers samples, not Weaver's Miami
  sample. Ravens confirmation:
  https://www.baltimoreravens.com/news/jesse-minter-ravens-defensive-play-caller-coordinators
- MIA uses Jeff Hafley's Packers samples, not Sean Duggan.
  https://www.nbcsports.com/nfl/profootballtalk/rumor-mill/news/jeff-hafley-will-call-defensive-plays-for-the-dolphins
- NYJ uses Aaron Glenn's 2024 Detroit sample. TEN uses Robert
  Saleh's 2025 San Francisco sample. Their new titled DCs
  remain in the staff identity rows.
  https://www.newyorkjets.com/news/2026-combine-aaron-glenn-will-call-defensive-plays-this-season-02-24-2026
  https://www.nbcsports.com/nfl/profootballtalk/rumor-mill/news/robert-saleh-will-call-the-titans-defensive-plays
- SEA uses Mike Macdonald's Seattle sample rather than assigning
  his calls personally to Aden Durde. TB uses Todd Bowles as
  the continuing play caller with no named real DC. The native
  COPS=2 vacancy stand-in at CCID 70 retains its identity and
  inherits the club profile. Tampa evidence is less direct than
  the Baltimore/Miami announcements.
  https://www.cbssports.com/nfl/news/top-10-offensive-and-defensive-play-callers/
  https://www.joebucsfan.com/2026/09/alex-anzalone-fever-dream-start-in-week-1/
- HOU uses Matt Burke (2025 weeks 4-18), who opened 2026 calling
  the defense. A later Ryans change confirms who held the role
  at the opener and is excluded from the profile. NE uses Zak
  Kuhr's weeks 2-18. CHI's older Saints sample for Dennis Allen
  uses only weeks 1-8 to avoid the transition boundary.
  https://www.nfl.com/news/demeco-ryans-taking-over-defensive-play-calling-duties-from-dc-matt-burke-amid-texans-0-4-start
  https://www.si.com/nfl/patriots/news/new-england-patriots-mike-vrabel-praises-defensive-play-caller-zak-kuhr

The canonical sources differ in population. STREAM has 200 rows
(128 assigned and 72 at TGID 1023). TEMPLATES is a 146-row subset
(18 unattached). The 32 TEAMS copies each contain the four staff
rows for the associated club. The mapper verifies the shared
coach IDs, names, teams, roles and coaching fields across all
34 files before producing one 200-row candidate keyed by CCID.
The game keeps TSNA SD/STL/OAK, and TEAMS files and opener keys
use LAC/LAR/LV. The mapper checks the translation and identifies
teams by native TGID. Existing candidate values can be joined
by CCID with these copy boundaries if later approved for an
actual table investigation. Do not create absent rows in copies.

Example pairs (CDTR/CDTA): MIN Flores 49/65, KC Spagnuolo
50/57, PHI Fangio 52/41, BAL Minter 53/44, DEN Joseph 50/59.
The team range is 44..54 for CDTR and 39..65 for CDTA. Keep
that narrower measured CDTR spread. Stretching it to fill
35..65 would exaggerate what an imperfect alignment proxy can
say about run/pass intent.

Seeded free-agent and generated coaches
---------------------------------------

Take equal-club 2025 single-season proxy scores using the same
residual, shrinkage and centering (32 incumbent club defenses).
Set radius to the nearest-rank 90th percentile of absolute index
deviation from 50 plus three, clamped 6..15. This realizes radius
7 for CDTR and 10 for CDTA. The proposed baseline is the empirical
league sample mapped to neutral 50. A fictional coach has no
literal 27.29% blitz slider. Each new draw is 50 plus the difference
of two independent uniform integers 0..radius. This centers the
distribution on 50 and puts relatively few coaches at the ends.
The estimated probability of either exact endpoint is about
3.1% combined for the radius-7 slider and 1.7% for radius 10,
assuming uniform streams. The seed result is always bounded
43..57 and 40..60. The 72 current unattached rows average
50.153 and 50.042 with these exact seeds. Both observed assignment
axes stay in those bounds. Sample 2024/2025 team-level adjusted
proxy Pearson r = -0.210 / -0.348 (32 clubs/year). This is a
modest team-level association, sensitive to scheme and roster.
There is insufficient evidence to force individual coach draw
correlation. Use independent salts.

Existing free-agent seed mirrors the established unsigned 32-bit
offensive Mix family. Start 0x4E455854 XOR CCID. Fold at most 17
native single-byte CLNA bytes, stopping at NUL, using XOR then
multiply by 16777619 modulo 2^32. Domain-separate each draw with
the exact salts in map_defensive_profiles.py. The candidate
provides a stable example, CCID 34 T.Kay is 47/52. Decode once
when preparing the database candidate. Use the value stored in
COCH when hiring, rehiring or reloading. No per-game or reload
calculation and no draw from the native RNG.

Future native insertion design only: reuse the two guarded SQL
call owners in Franchise/Sim Stats/Source/CoachPersonalityTrial.cpp
and the stable unsigned Mix in CoachPersonalityPatch.h. Retired
player insertion at VA 710D48 has CCID at entry +10h and CLNA
pointer at +0Ch. The fictional/vacancy insertion at 721542 uses
new CCID at +0Ch and no usable final name. With offsets measured
at the redirected function entry including return address,
use CDTA/CDTR at +A0h/+A4h (retired) and +58h/+5Ch (fictional).
The existing anchors are COTA/COTR +98h/+9Ch and +50h/+54h.
SQL witness layouts at 85C200 and 864B08 confirm the four
neighboring arguments and native push-50 sequences. Check
offsets after any saved-register and existing CRBT wrapper
arguments, and preserve SQL descriptors and call cleanup.
Use named seed for retired-player rows and ID-only seed for
fictional rows. A future insertion ordinal could decorrelate
reused IDs but requires a verified game-owned identity or
write-once serial; leave ID reuse deterministic in the first
design. Only true COCH creation may write the generated values.
Do not hook load, hire, promotion, save repair, profile getters
or existing row updates. The design requires signature checks
and native verification of both offseason insertion paths,
subsequent hire, reload and annual rollover before promotion.

Reproduce
---------

From the repository root with Python 3, networking and no third-party
packages:

  python -B "Database/Research/Coaches/map_defensive_profiles.py"

The default command reads source assets and reports the result.
Add --write-research to regenerate the candidate CSV and receipt
in this folder. Verify the receipt if an upstream rolling release
changes. No raw charts are written. Keep the league rate, ranges,
neutral mean, fallback and identity/copy checks before considering
runtime publication. Derivation and assignment are verified offline;
no Madden or live franchise was launched.
