# Average income

Edit the Average Income values in Database/STREAM.OWCI.csv, column CAVI. Madden joins OWCI.CYID to CITY.CYID. This column stores whole U.S. dollars. The update changes only CAVI. It does not change growth, population, or franchise economics.

- U.S. and Puerto Rico: Census 2020-2024 ACS mean household income. Divide table B19025 aggregate by B11001 households. Use the same active-market geography as population. Use the municipality or equivalent for other cities.
- Mexico City: 2024 INEGI mean total current household income, annualized. Glasgow: Scottish House Condition Survey 2022-2024, Table 19 (all dwellings).
- Canadian markets use Statistics Canada's 2024 mean total income for economic families and unattached individuals. This is a proxy and does not group unrelated people sharing a home as one household. Amsterdam uses 2025 preliminary mean disposable household income (after tax). Germany uses 2022 regional primary income (regional accounts sheet 1.1, including household-serving nonprofits) divided by private households in the [2022 regional census household table](https://www.destatis.de/static/DE/zensus/gitterdaten/Regionaltabelle_Haushalte.xlsx). These proxies should not be interpreted as perfectly comparable with U.S. pre-tax mean household income.
- Convert foreign amounts to nominal USD using the official annual exchange rate for the reference year (2024 for Glasgow's 2022-2024 survey). The row-level CSV lists the original inputs, geography, rate and source.
- Keep the special Dodge City, Giza, and Shadow Gate venue values as-is; no comparable local figure was verified within the time window. Unnamed OWCI slots are also untouched.

Run city_income.py with the source download folder to preview; --apply changes the CSV with a timestamped backup. No installer build is needed to review it.
