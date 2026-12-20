"""Plan the Christmas tripleheader without modifying matchups, saves or game files."""
import csv
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path

from plan import opening

CHRISTMAS_TIMES_ET = (13 * 60, 16 * 60 + 30, 20 * 60 + 15)
OPENING_CHRISTMAS = (("Packers", "Bears"), ("Bills", "Broncos"), ("Rams", "Seahawks"))


def week_one_thursday(year):
    """Projected calendar: regular-season Week 1 opens in Labor Day week."""
    september = date(year, 9, 1)
    return september + timedelta(days=(-september.weekday()) % 7 + 3)


def christmas_slots(season_index, regular_games):
    """Return (week, date, ET minute, away, home) for three games already scheduled."""
    if not 0 <= season_index < 30:
        raise ValueError("Season index outside Madden franchise range")
    year = 2026 + season_index
    day = date(year, 12, 25)
    week = 1 + (day - week_one_thursday(year)).days // 7
    if not 1 <= week <= 18:
        raise ValueError("Christmas outside the regular season")
    games = [(a, h) for phase, w, a, h in regular_games if phase == "REG" and w == week]
    clubs = [t for game in games for t in game]
    if len(games) < 3 or len(set(clubs)) != len(clubs):
        raise ValueError("Christmas week has too few games or a double-booked team")
    if season_index == 0:
        if not set(OPENING_CHRISTMAS).issubset(games):
            raise ValueError("The 2026 matchups in the validated CSV changed")
        selected = OPENING_CHRISTMAS
    else:
        # Deterministic rotation; no custom opponent or extra game is created.
        def key(game):
            return sha256(f"{year}:{game[0]}:{game[1]}".encode()).digest()
        selected = sorted(games, key=key)[:3]
    return tuple((week, day, minute, away, home)
                 for minute, (away, home) in zip(CHRISTMAS_TIMES_ET, selected))


if __name__ == "__main__":
    with (Path(__file__).resolve().parents[1] / "Assets/2026.csv").open(newline="") as f:
        games = opening((r["phase"], r["week"], r["away"], r["home"]) for r in csv.DictReader(f))
    for week, day, minute, away, home in christmas_slots(0, games):
        print(f"Week {week} | {day:%a %Y-%m-%d} | {minute//60:02d}:{minute%60:02d} ET | {away} at {home}")
