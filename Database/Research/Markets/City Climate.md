# CITY climate audit

Edit `Database/TEMPLATES.CITY.csv` for venue-city climate. It maps to the CITY table in zero-based member 5 of `data0/DB_TEMPLATES.dat`. Owner Mode’s separate `STREAM.OWCI.csv` display data was not changed.

## Applied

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

**Next verification:** On an outdoor test matchup, isolate each of the four weather fields and compare the selection behavior with fixed city, week, and random seed. Check for priority, normalization, dome filtering, and January/September interpolation before designing a gameplay weather distribution. The NOAA percentages are climate evidence, not ready-to-import settings.

`python -B city_climate.py` refreshes the audit without changing canonical data. `--apply` revalidates the exact changed cells and backs up the CSV before writing any verified temperature updates.
