# CITY news tickers

The ticker is `CITY.CYNP` in `DB_TEMPLATES.dat`, archive member 5. The native field has 64 bytes, including room for the terminator. Messages use one lowercase website without `www` or a protocol, and fit the 63-byte text budget.

[Outlet list](city-news-outlets.csv) maps all 102 CITY IDs to local or regional publications. Selections favor established outlets with relevant local coverage; there is no comparable audience ranking across all markets. Dodge City and Shadow Gate are fictional venues, so their tickers use a statewide Texas outlet and a Moldovan outlet, respectively. Hoboken and Giza have real news outlets for their listed locations, even though Madden uses them for special venues.

The text is original. Mexico City and San Juan are in Spanish; Montréal and Québec use French; the Netherlands and Germany use Dutch and German. The Moldovan and Egyptian tickers use readable Latin-script text because the game field does not support full Romanian or Arabic characters.

`python -B city_news.py` verifies the full list and checks binary round-trip without writing the table. Add `--apply` to update only the ticker cells and back up the previous CSV. Use the normal Database import to apply the result. Existing franchises retain their saved copies.
