# Franchise market modernization (2026)

> Historical research and staging notes, kept for reference. For current installed status and the supported edit/test path, start with the [README](../../README.md).

Historical source definitions, not a staging recipe. Team keys in these evidence files are join keys, not native Madden IDs. The current game uses canonical Database CSVs.

- `market_sources.csv` maps 32 clubs to metropolitan markets and representative NOAA stations. Both New York clubs and both Los Angeles clubs share market data. This is an editorial choice: the spending and fan market is not always the stadium municipality. Example: the 49ers use the San Francisco–Oakland metro as the club-market stand-in, not the separate San Jose metro that contains Santa Clara. Use Stadiums data for venue-specific geography and field weather.
- `markets_2026.csv` records the historical comparison using the [2020–2024 American Community Survey 5-year summary](https://www.census.gov/programs-surveys/acs/data/summary-file.2024.html): B19013 for median household income and its 90% margin of error, in 2024 inflation-adjusted USD; B01003 for total population. The 5-year figures are published period estimates, not a 2026 point-in-time census. The original comparison used the [Census summary-file download directory](https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/), not a keyed API.
- Climate comes from [NOAA/NCEI U.S. Climate Normals](https://www.ncei.noaa.gov/products/land-based-station/us-climate-normals), 1991–2020 annual in Fahrenheit/inches, plus January and September average temperatures from the [monthly normals download](https://www.ncei.noaa.gov/data/normals-monthly/1991-2020/access/). The station name and coordinates identify the climate sample, not the city center or stadium. Blank snowfall is no reported value, not zero.

## Apply the research
Use the canonical CITY and owner-market tables through Database/README.md. Do not turn Census city income, CBSA or annual snowfall directly into a gameplay value. Native units, lookup keys and shared city rows matter. A one-row example: Seattle city ID and venue ID must resolve to the same intended venue before changing a weather input; keep roof flags unchanged and compare actual kickoff results with a matching untreated venue. Weather game outcomes, owner-mode markets and Census measures are separate evidence.

This folder retains City Climate, City Income, City News and City Population and Relocation notes, controlled result tables, and the small source snapshot CSVs. Refresh scripts with documented outside inputs are optional research, not installer prerequisites. The replaced old league-wide composer and its snapshots are not required.
