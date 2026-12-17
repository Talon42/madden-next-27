# CITY climate audit

Edit `Database/TEMPLATES.CITY.csv` for venue-city climate. It maps to the CITY table in zero-based member 5 of `data0/DB_TEMPLATES.dat`. Owner Mode’s separate `STREAM.OWCI.csv` display data was not changed.

## Current temperature baseline: 2006–2020

- CYAJ (January mean) and CYAS (September mean) are whole degrees Fahrenheit. All 32 teams and 97 of the 102 CITY rows use this period. The 82 U.S. and Puerto Rico records use [NOAA 15-year station normals](https://www.ncei.noaa.gov/access/us-climate-normals/). Santa Clara and San Jose use San Jose airport, since the former station has no 15-year file.
- The other 15 records use [NASA POWER monthly MERRA-2](https://power.larc.nasa.gov/docs/services/api/temporal/monthly/). For each city center, average all 15 January means and all 15 September means separately, then convert to Fahrenheit and round once. These are grid estimates, not station readings.
- [Row-by-row audit](city-temperatures-2006-2020.csv) lists the source, old and new values, and exceptions. Maitland, Dodge City, Hoboken, Giza and Shadow Gate keep their game-specific temperatures. No weather weights or Owner Mode display fields changed.
- Run city_temperatures_2006_2020.py to validate the sources or add --apply to refresh the canonical CSV with a backup.

## Historical 1991–2020 audit

- `CYAJ` (January mean temperature) and `CYAS` (September mean temperature) use whole degrees Fahrenheit, rounded to the nearest integer. Source: [NOAA NCEI 1991–2020 Monthly Climate Normals](https://www.ncei.noaa.gov/access/search/data-search/normals-monthly-1991-2020/), field `MLY-TAVG-NORMAL`. The existing league-data staging uses this same format.
- Matched 82 of 102 CITY rows, including all 31 city IDs shared by the 32 active clubs. Changed 94 temperature cells across 54 cities; the other verified values already matched. For example, Santa Clara’s September mean moves from 65°F to 70°F using the San Jose station rather than the prior Bay Area proxy.
- [City by city audit](city-climate-audit.csv) records each CITY ID, station and source URL, old and new temperatures, weather observations and reason for any deferral. The location match uses the actual city/venue rather than copying an old franchise market based on the team's name. A weather station is a representative location, not field-level measurements.

## Flagged, not changed

| Fields or rows | Why |
|---|---|
| `CYRP` and `CYSP` | NOAA wet days (at least 0.01 inch of precipitation, including melted snow) and snow days (at least 0.1 inch of snowfall) are separate, potentially overlapping daily observations. They are not rain-only or kickoff probabilities. The audit shows September, December, and day-weighted September–January frequencies. Blanks mean missing, not zero. |
| `CYFP`, `CYWP`, `CYFW`, `CYWW` | Fair/wind outcome rules, thresholds, and the annual value's units are not verified. In the captured CITY table, only 90 of 102 fair/rain/snow/wind groups total 100; totals range from 88 to 125. Do not normalize, subtract the NOAA percentages from 100, or replace a windy condition with an average wind speed. |
| 15 international cities | Needs locality-appropriate climate normals and station checks. No nearby U.S. extrapolation. |
| Five novelty or practice rows | Maitland, Dodge City, Hoboken, Giza and Shadow Gate also serve special venues. Their stock climate was retained. |
| Other city fields | Identifiers, time zones, geography, population, economics, newspaper text and UI/owner settings were untouched. |

**Weather verification:** On an outdoor test matchup, isolate each of the four weather fields and compare the selection behavior with fixed city, week, and random seed. Check for priority, normalization, dome filtering, and January/September interpolation before designing a gameplay weather distribution. The NOAA percentages are climate evidence, not ready-to-import settings.

`python -B city_climate.py` refreshes that historical audit without changing canonical data. Do not reapply the older baseline. `--apply` revalidates the exact changed cells and backs up the CSV before writing any verified temperature updates.
## Madden 08 weather research

[FootballIdiot's controlled comparisons](https://www.footballidiot.com/forum/viewtopic.php?start=40&t=17331) are from Madden 08 PC, not Madden 05. The Jacksonville comparison held CYWP=0, CYRP=10 and CYSP=5. Fog appeared 4/18 at CYFP=100 versus 2/32 at CYFP=25; that suggests fog/cloud cover rather than a simple fair-weather share. CYWP=0 still produced wind, so zero is not a verified off switch. Rain, wind and cloud effects were not mutually exclusive. CYFW/CYWW as early/late-season variability and CREG as a modifier remain test leads. CTMD was initially speculated to be dew point and later identified as City Team Desire; the relocation audit found evidence consistent with the latter.

Do not load these as four independent percentages or normalize the fields to 100. First hold outdoor venue, week and settings constant in Madden 05 and vary CYFP alone, then compare fog/cloud rates. Test CYWP and seasonal fields separately. Leave the Madden 05 values unchanged until confirmed.

## Madden 05 save-only test

WeatherTest is Arizona-controlled at regular-season Week 1. For a repeatable outdoor test without advancing the week or relying on State Farm's roof, use Vikings at Bears at Soldier Field (Chicago CYID 0). The first pass changes only CITY.CYFP from 35 to 100 in WeatherTest.fra. The save's own CITY table and table CRC were verified; the schedule and all other settings, including Chicago wind/rain/snow, were held fixed. The baked template and other saves were not edited. Original bytes are retained in Database/Backup for rollback.

At the pregame screen and kickoff, log visible fog/cloud cover, the exact weather label if available, and temperature/wind for context. Exit without saving, compare with the same matchup at CYFP=0, and repeat both ends to see if outcomes vary between launches. A single clear or foggy appearance is not a probability estimate, and identical results don't prove the save fields are unused.

### Corrected test matchup

Use the user's Week 2 Seahawks at Cardinals game at State Farm Stadium. The saved schedule matches that matchup (native SEWN=1); do not advance based on the internal week number. Glendale (CYID 6) CYFP was raised from 85 to 100. Chicago was restored to 35. Keep the roof setting identical across both runs; if the roof is closed, an unchanged result cannot distinguish a roof effect from a CYFP effect. Reload WeatherTest for the high run; leave the game without saving after the kickoff observation. Low comparison and observed results are pending.

Glendale high run (CYFP=100): Jacob reported partly cloudy at kickoff. Roof position was not confirmed. The same unplayed matchup is now prepared at CYFP=0, with no other field changes; comparison pending.

Glendale low run (CYFP=0): Jacob again reported partly cloudy at kickoff. One observation at each endpoint produced no visible difference. This does not distinguish random selection, roof or venue behavior, cached weather, or a field read from another source. Do not change baked-in CYFP. Next use an outdoor matchup and a visible temperature readout as a positive control for reading the saved CITY row before repeating the weather comparisons. No further save changes were made.
The Glendale kickoff weather card showed 82 degrees, SE 3-7 mph, 85% humidity, and Fair, with visible sky. Positive control: set only Glendale CYAJ and CYAS to 40 in WeatherTest and rerun the same matchup; no production updates.
Temperature positive control: the same matchup showed 31 degrees (vs. 82), N 0-4 mph, 38% humidity, and Fair after both temperature fields were set to 40. This confirms a saved CITY temperature input affects kickoff, but does not isolate the contribution of either month. Rain trial: restored Glendale CYAJ=57 and CYAS=89 and changed only CYRP from 3 to 100 relative to the 82-degree baseline. The edited save was compared byte-for-byte with that single-field change. Baked-in tables are unchanged.
Glendale rain run (CYRP=100, normal temperature anchors restored): kickoff card read 82 degrees, SW 0-5 mph, 84% humidity, and Fair; no visible rain in the supplied frame. CYRP=100 did not guarantee rain in this run. The wind and humidity differed from the baseline, so the environment was not identical between launches. This does not identify the units, odds, or whether the generator reads CYRP. Next identify the CITY fields read by the kickoff weather generator before more single-game tests. No production change.


### September-only temperature test

In the same unplayed Week 2 Seahawks at Cardinals matchup, Glendale CYAS alone changed from 89 to 40 relative to the 82-degree baseline. CYAJ remained 57, CYRP was restored to 3, and CYFP held at 0. The kickoff card showed 35 F, N 0-4 mph, 27% humidity, and Fair. This isolates a September temperature effect; the prior both-anchors result was 31 F. Separate launches vary, so the 4-degree difference does not quantify January's contribution or prove interpolation. No baked-in tables changed.

Madden NFL 2005 line producer Phil Frazier described [rain starting and stopping during play](https://www.tweaktown.com/gaming/2090/madden_nfl_2005_interview/index.html). A Fair card is a kickoff observation, not a full-game rain log. Trace the precipitation inputs before further single-game replays or assigning field units.


### Native Patch 6 weather path (read-only)

The archived local US Patch 6 code snapshot (text SHA-256 71629155da1f3f07d1f9d0698216883abcb178c61fa063d21dc652f4e7d8e208; snapshot begins at RVA 0x1000) gives a better test target than CYRP. Listed addresses are RVAs, not file offsets.

- Weather initialization at 0x35500 reads GINF.SGID/GWPG/GWTG/GWWG/GTOD and STAD (roof/climate control STRY and venue flags). Its gated call at 0x3575B enters the city-generated branch at 0x34380. This branch resolves STAD.CYID by SGID. The initializer also has a separate path carrying preset GINF weather; STRY=1 clears weather inputs in this initializer. The two saved Glendale venue rows, SGID 6 and 43, both have STRY=0, consistent with the open native venue observed in the test.
- At 0x34456 the branch calls 0x340E0, which queries CITY.CYAS, CYAJ and CYTV and derives temperature using a season factor plus random terms. That matches the independent September-field canary. The CITY CYTV input is also used by that routine in the magnitude of the random temperature terms in this path; that does not establish a TV-award scale for the field.
- At 0x34475 it queries CITY.CYFW and CYWW. The native code blends them as FW + factor * (WW - FW), then multiplies by 0.01 to feed RNG comparisons (0x342A0, 0x34300) and writes weather state. This is a genuine weather-generation input, not sufficient to label either column as a direct rain or snow percentage. The branch also uses CYFW separately on a second random path at 0x34210.
- The CYRP/CYSP SQL references located in this snapshot belong to a CITY fetch followed by an update (0x16F6B7 and 0x16F6FF). Neither field is queried in the identified city-generated kickoff branch. This explains why a CYRP-only canary is a poor way to force rain; it does not rule out other paths or other uses of these columns. Forecast output at 0x211B00 reads GINF.GWTG, so distinguish the displayed condition from precipitation during play.

Next canary: hold the venue, 57/89 temperature anchors, kickoff and legacy weights fixed. Compare the Glendale stock seasonal pair CYFW/CYWW=2/8 to a high/high pair (within the verified packed ranges) in WeatherTest only. Record both kickoff and live precipitation; inspect the generated state if the card still says Fair. Do not promote any weather-field changes to the template yet.


Seasonal-pair in-game check: Week 2 Seahawks at Cardinals, Glendale CYFW/CYWW 100/100 versus baseline 2/8, with CYAJ/CYAS restored to 57/89 and the other weather fields held at baseline. The kickoff card showed 84 F, NW 12-16 mph, 92% humidity and Rain, with visible rain streaks. The baseline kickoff was 82 F and Fair. This validates the pair as a precipitation control in this matchup; it does not quantify odds, isolate either field, or confirm snow or rain duration. WeatherTest remains at 100/100 for observation. No baked-in tables changed.


### Stock seasonal fields vs. station wet-day frequencies

[Row-by-row comparison](city-seasonal-weather-comparison.csv) joins all 102 city IDs to the existing NOAA audit. There are verified September and December station frequencies for 82 cities, including all 31 active CITY IDs. The other 20 have no comparable station in this audit; snowfall gaps are also left blank rather than treated as zero. These are [NOAA 1991-2020 daily-event normals](https://www.ncei.noaa.gov/access/search/data-search/normals-monthly-1991-2020/), used here as a comparison only. The approved 2006-2020 temperature values are unchanged.

| Market | Native CYFW / CYWW | Sept. / Dec. wet days | Dec. snow days |
|---|---:|---:|---:|
| Glendale | 2 / 8 | 8.3% / 12.9% | unavailable |
| Seattle | 17 / 28 | 27.7% / 59.4% | 4.8% |
| Orchard Park | 16 / 19 | 36.3% / 57.1% | 39.4% |
| Tampa | 21 / 8 | 42.7% / 19.4% | 0% |
| Green Bay | 13 / 55 | 32.3% / 33.9% | 28.7% |
| Denver | 7 / 14 | 20.0% / 14.2% | unavailable |

The two numbers are not direct conversions: for the 31 active city IDs the average absolute numeric gaps are 14.7 and 17.3 points when compared to September and December wet days. The trend is opposite in eight cities and flat in two. Across all 82 matches it is opposite in 18 and flat in 25. Airport wet days count any measurable precipitation within 24 hours, including water equivalent of snow; an outdoor football game occupies only a few hours. December is a late-season comparison, not a proven end-point for every game mode. Equal source stations can also have differing native values (the two Inglewood rows), so don't force identical stock presets based on venue naming.

Recommendation: keep stock weather values until the conversion is calibrated. Use hourly data during approximate game windows as the target, preserve the game's separate roof behavior, and measure fair/rain/snow behavior from the native generator or deterministic fixtures. Compare a dry outdoor market, a wet outdoor market, a cold outdoor market, and a roof control before importing any league-wide values. No user replay is needed for the comparison.


### Kickoff roll and forecast classification

Live attach on 2026-12-16 was blocked by Windows (OpenProcess returned access denied), before breakpoints were installed. No actual RNG observations were captured. The test save had already been restored byte-for-byte to its original weather values.

The decoded Patch 6 path establishes two distinct decisions. At 0x34475-0x344AC, the engine computes p = 0.01 * (CYFW + season_factor * (CYWW - CYFW)). At 0x342A0-0x342FA it draws a random float U (scaled by 0.85 on one branch), compares it to p, returns zero if U > p, otherwise draws V and returns (p - U) + V * (1 - (p - U)). Nearby follow-up rolls set the weather trend. The RNG is dispatched through the game generator; this check does not establish how reloads seed it or provide sample rolls. In the unscaled branch, if U is uniform, p is approximately the initial wet-gate odds, not the final displayed rain or snow rate.

At 0x35848-0x35875, the initializer writes GINF.GWTH (read by the forecast formatter at 0x211B00). A final weather scalar above 0.01 yields wet weather; the code chooses rain above 32 F and snow at or below 32 F using the current weather state's signed temperature byte. At or below the 0.01 weather threshold it writes the dry forecast code. Roof/preset handling and subsequent weather evolution are separate. Thus CYFW/CYWW tune the shared precipitation gate; temperature then splits that into rain and snow on this path. There is no independent CYRP/CYSP roll in this routine.


### 2006-2020 candidate values for all CITY rows

[Recommendation CSV](city-weather-recommendations.csv): 15 direct hourly city rows, 67 NOAA station estimates, 15 NASA POWER grid estimates, and five special rows kept at stock. Active-club coverage is 31 CITY IDs for 32 teams. Canonical CSV and the installed archive are unchanged.

- Hourly: [ERA5 via Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api), sampled September and January Sundays in 2006-2020 at representative 1, 4 and 8 PM Eastern kickoff slots for North America (local equivalents for international sites). The hour ending at kickoff counts as wet at 0.254 mm or more of liquid-equivalent precipitation. The three-hour sensitivity window runs from one hour before to two after the sample. Snow observations use 0.1 cm, as a diagnostic only; the game uses generated temperature to choose rain versus snow.
- Daily fallback: matching [NOAA 2006-2020 station normals](https://www.ncei.noaa.gov/access/search/data-search/normals-monthly-2006-2020/) or [NASA POWER/MERRA-2 corrected daily precipitation](https://power.larc.nasa.gov/docs/services/api/temporal/daily/). Scale daily frequency by the median observed kickoff/daily ratio at independent North American stations: 0.3154 for September and 0.2898 for January, 11 and 12 sites respectively after excluding low-frequency denominators. This conversion is a heuristic, especially overseas. Wilmington substitutes for Dover's missing wet-day field. Five special rows keep their stock weather without fabricated data.
- Round the kickoff estimate to the nearest whole point as the provisional seasonal wet gate, not guaranteed game odds. This is not a roof adjustment. Lower-confidence shifts of 20 or more points are flagged explicitly; verify those before applying them.

Glendale's 2/5 keeps precipitation unusual. Orchard Park's 9/10 comes from 8.7% September and 10.1% January wet kickoffs; in January the sensitivity window was wet 21.2% of the time and 8.1% of kickoff slots had measurable snow. That is climate evidence, not Madden output; colder generated temperatures convert a share of the wet events to snow. Seattle is 17/24 and Tampa 27/8, preserving different seasonal patterns. No temperature fields were changed.


Test build: city-weather-tuned.csv was applied to TEMPLATES.CITY.csv and DB_TEMPLATES.dat member 5. All 102 CITY rows matched on readback after excluding per-source identity tokens; only 182 CYFW/CYWW values changed. Temperature inputs, roof settings, other tables, and existing saves were left alone.


### Seeded kickoff backtest

Run python -B replay_kickoff_weather.py in this folder for 20 listed fixtures per city plus 20,000 estimation draws. The default compares CHI/BUF/ARI/NE/SEA. Use --clubs to change the selection, --seed for another reproducible stream, --gate-scale .85 for the alternate gate branch and --roof for a dry indoor control. Stock and tuned share the exact same fixture draws. Temperature uses the CITY anchors and CYTV variation but omits the mode/time adjustment; it labels wet outcomes and does not enter the intensity formula. Wind is reported in native bands, not mph. This models the decoded city kickoff branch, not the game's RNG seeding, presets, venue switching, or midgame evolution.

Seed 2026, 20 fixtures each: Chicago 4 rain/1 snow, Buffalo 4 rain/1 snow, Glendale all Fair, Foxborough 3 rain/1 snow, Seattle 4 rain. The larger tuned samples predict 3.4% wet for Glendale, 20.7% for Seattle, and 12.6% snow in the final quarter of modeled season progress for Buffalo. Mean normalized intensity on wet draws was about 0.50-0.55 across the five markets; the city tuning changes frequency much more than wet-event intensity. The alternate gate preserved those qualitative results. The 31 active CITY IDs passed a 10,000-draw-per-city sweep and the explicit roof control stayed dry. Green Bay is the biggest example to spot-check rather than recalibrate from these predictions alone: late synthetic snow fell from about 49% stock to 16% tuned.

### Linear rank comparison for active NFL city records

[Rank table](city-precipitation-rank.csv) covers 31 active CITY rows (32 teams), using 2011-2020 NOAA GHCN daily precipitation. Unflagged values of at least 0.01 inch count as wet days. Require at least 98% coverage in every year; scale the few missing days within each qualifying annual total, rather than count them as dry. Denver Centennial and Boston Logan substitute for incomplete Denver International and Foxborough records. Both Inglewood entries share a station and a tied midrank.

Map the driest-to-wettest midpoint linearly from 2 to 26; then retain the existing direction of the city's seasonal spread, capped at six points either side. The rank table offers one set of CYFW/CYWW pairs for annual liquid-equivalent inches and another for the frequency of Sep-Jan wet days. These are alternative candidate settings, not applied game values. The decoded unscaled initial wet gate is approximately linear in its blended threshold when the underlying draw is uniform; final game weather need not match that line exactly.

Annual volume puts Miami Gardens and New Orleans above Seattle, because volume counts heavy events and out-of-season weather. Sep-Jan wet-day frequency instead puts Seattle and Orchard Park first and second. For game feel, the wet-day rank is the better of these two simple proxies; retain the kickoff-hour calibrated build until deciding how to balance that rank against the wind linkage.

### Stock range and agreed climate target

Use September-January wet-day frequency rather than annual accumulated inches for the next calibration. The [stock-versus-tuned sweep](city-weather-stock-vs-tuned.csv) used 100,000 seeded draws per city with matched random inputs and season progress. All 31 baseline CYFW/CYWW pairs matched both the local stock template seed and the pre-market-edit backup. Classification is wet versus dry, so the modeled temperature was held fixed. This is the city-generated path with roof and preset overrides excluded.

On the normal branch, stock ranged from 0% (Houston, 0/0) to 34.16% (Green Bay, 13/55). The next-lowest was the Chargers' original San Diego slot (4.53%), which now points to Inglewood. Seattle was 22.64%, Arizona 5.09%, and Green Bay reached 49.56% during the final quarter of season progress. Current tuning ranges from 2.08% (Raiders) to 20.55% (Seattle); Green Bay is 15.04%. Equal-weight average across city records changed from 14.32% to 10.37%. The alternate 0.85 roll branch preserves the extremes but raises the rates. No city or game values changed during this comparison.

### Football-season ranking installed

Applied city-weather-season-ranked.csv to the 31 active city records only. Thirty records changed (54 CYFW/CYWW values); the other 71 city records, temperatures, stadiums and saves were unchanged. The CSV records 100,000 matched draws per city, no roof/preset overrides, on both supported model branches. The normal-branch mean was 14.12% ranked vs 14.32% stock and 10.37% for the first tune. The full range narrowed to 2.08-26.21% vs 0-34.16% stock, while the central 80% widened to 4.06-24.13% vs 5.09-22.61% stock. Zero-weather cities: 0 ranked vs 1 stock. Below 5%: 4 ranked vs 2 stock. At least 25%: 2 ranked vs 1 stock. The scaled branch peaked at 30.75% overall and 34.73% in the final quarter of season progress, both Seattle. Buffalo was 25.18% overall (29.60% scaled). Seattle retains a lower early-season wind input than Chicago, Buffalo and Foxborough.

### Conservative stock-bounded tune

The final test build uses 60% stock and 40% football-season ranked target, with each input capped at ten points of change from stock. Houston's stock 0/0 is retained. The full rank pass above is historical; it has been superseded. Only the 31 active CITY rows were considered in this adjustment; saves and roof/temperature settings were untouched. See city-weather-season-conservative.csv for the 100,000-draw estimates and city-weather-50-game-fixtures.csv for 50 stock and 50 tuned games per city.

Normal initial weather path: stock mean 14.32% vs conservative mean 14.11%. Stock full range 0-34.16% vs conservative 0-30.19%; 10th-90th percentiles 5.09-22.61% vs 4.53-21.08%. Each version has one zero venue value. Four city rows are below 5% instead of two; only one city is at or above 25% in either version. Seattle rises to 24.13%, Buffalo to 20.54%, Arizona has 4.53%, and Green Bay drops to 30.19%. The alternate scaled branch ranges up to 35.53%, vs 40.22% stock; in the final season quarter it peaks at 48.32% vs 58.45% stock. These estimates exclude actual roof and preset-weather overrides.


## Conservative relocation weather

Updated 66 non-active city rows using 60% stock and 40% city climate estimate; no NFL re-ranking was applied to relocation markets. Each field stays within 10 points of stock unless that would restore an original value above 45, which is capped at 45 (Anchorage). All active cities and five special rows were verified unchanged, as were temperature and all unrelated fields. See city-weather-all-conservative.csv. Applied to the canonical CITY table and main test installation; existing saves unchanged.

### CYTV pilot: Pittsburgh vs. Los Angeles

The pilot sampled 984 September-January Sunday kickoff hours per market (1, 4 and 8 PM Eastern, 2006-2020) from [ERA5](https://open-meteo.com/en/docs/historical-weather-api), using the local station coordinates as grid proxies. For each sample, subtract the mean for the same kickoff hour within 14 calendar days in the other years. This removes normal season and time-of-day changes without counting them as volatility. This is an offline climate comparison, not a live test of Madden's final temperature; Pittsburgh's airport and LAX are venue proxies.

Pittsburgh measured 9.99 F residual standard deviation (10th-90th percentile -12.15 to +14.29 F), versus 4.06 F in Madden's isolated stock CYTV=19 draw. Los Angeles measured 5.94 F (-7.02 to +8.26 F), versus 2.42-3.24 F under the corresponding stock rows at 10/11/15. Raw dispersion matches are CYTV 46 and 28 respectively, both beyond the observed 0-21 range in stock CITY. For two independent integer draws 0 through h, with h=floor(CYTV/2), the isolated standard deviation is sqrt(h*(h+2)/6).

The city ordering is right in stock, but the isolated temperature variation is compressed. Don't import the raw matches: separate mode/time adjustments and the snowfall cutoff are relevant. A conservative next pass would measure all active cities first, partially close the gap, and check changes in borderline winter snow against the unchanged precipitation rolls. This pilot did not alter the canonical table, installer or test build. See city-temperature-variation-pilot.csv.

### League-wide kickoff temperature variation

The league pass measured 31 active city rows (32 teams): 21 from ERA5 hourly kickoff samples, 2006–2020, and 10 from NOAA daily midpoint proxies, 2011–2020. It closes 30% of the measured variation gap, adds at most eight CYTV units (four degrees to either end of the draw), and preserves stock zeroes. See city-temperature-variation-league.csv and city_temperature_variation_league.py.

Thirty CYTV cells were updated in the editable CITY table and main test build. Readback verified all 102 records and no unrelated CITY changes. In 30,000 paired late-season draws per market on the wetter model branch, wet frequency was unchanged and the largest modeled snow shift was 1.50 percentage points (Cincinnati). Pittsburgh moved from CYTV 19 to 27 and Buffalo from 21 to 29. This is offline verification, not a live gameplay test.
