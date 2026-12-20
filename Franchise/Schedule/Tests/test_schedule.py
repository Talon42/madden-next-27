"""Offline verification; optional inputs are from the disposable install."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Tools"))

import argparse
from collections import Counter
import csv
from hashlib import sha256
from pathlib import Path
import unittest

from native_probe import archive_layout, expand_empty_schedule, special_tables
from plan import DIV_TEAMS, inspect, opening, resolve, rollover
from schedule_canary import archive_ids, canary, decode_stock, save_db


def csv_games():
    with (Path(__file__).resolve().parents[1] / "Assets/2026.csv").open(newline="") as source:
        return [(r["phase"], int(r["week"]), r["away"], r["home"]) for r in csv.DictReader(source)]


class MatchupTests(unittest.TestCase):
    def test_opening_exact_reference(self):
        rows = opening(csv_games())
        self.assertEqual(Counter(p for p, _, _, _ in rows), {"PRE": 48, "REG": 272})
        self.assertIn(("REG", 1, "Patriots", "Seahawks"), rows)
        self.assertIn(("REG", 18, "Cowboys", "Redskins"), rows)
        self.assertIn(("REG", 18, "Seahawks", "Rams"), rows)
        self.assertFalse(any(p == "REG" and w == 7 and "Redskins" in (a, h)
                             for p, w, a, h in rows))

    def test_reject_invalid_week_or_doubleheader(self):
        rows = csv_games()
        with self.assertRaises(ValueError):
            opening(rows + rows[:1])
        with self.assertRaises(ValueError):
            opening(rows + [("PRE", 4, "Ravens", "Lions")])
        with self.assertRaises(ValueError):
            opening(rows[1:])

    def test_ids_mascot_alias_and_uniqueness(self):
        clubs = [(t, i) for i, t in enumerate(t for g in DIV_TEAMS.values() for t in sorted(g))]
        washington = next(i for t, i in clubs if t == "Redskins")
        self.assertEqual(resolve([("Commanders" if t == "Redskins" else t, i)
                                  for t, i in clubs])["Redskins"], washington)
        with self.assertRaises(ValueError):
            resolve(clubs + [("Commanders", 50)])
        with self.assertRaises(ValueError):
            resolve(clubs[:-1])
        with self.assertRaises(ValueError):
            resolve(clubs[:-1] + [(clubs[-1][0], clubs[0][1])])


def test_disposable(archive, saved):
    raw, save = archive.read_bytes(), saved.read_bytes()
    initial_hashes = sha256(raw).digest(), sha256(save).digest()
    ids = archive_ids(raw, save_db(save))
    stock = decode_stock(save_db(save), ids)
    inspect(stock, 4, 17)
    ranks = {t: i for group in DIV_TEAMS.values() for i, t in enumerate(sorted(group), 1)}
    stock_byes = {(week, team) for week in range(1, 18) for team in ranks
                  if not any(p == "REG" and w == week and team in (a, h) for p, w, a, h in stock)}
    stock_series = {(a, h) for p, _, a, h in stock if p == "REG"}
    for season in (1, 2, 30):
        expanded = rollover(stock, ranks, season)
        inspect(expanded, 3, 18, "A" if season % 2 else "N")
        assert Counter(p for p, _, _, _ in expanded) == {"PRE": 48, "REG": 272}
        byes = {(week, team) for week in range(1, 19) for team in ranks
                if not any(p == "REG" and w == week and team in (a, h)
                           for p, w, a, h in expanded)}
        assert byes == stock_byes
        extra = [(a, h) for p, _, a, h in expanded if p == "REG" and (a, h) not in stock_series]
        assert len(extra) == 16 and all(ranks[a] == ranks[h] for a, h in extra)
        assert expanded == rollover(stock, ranks, season)
    invalid = {t: 1 for t in ranks}
    for source, order in ((stock, invalid), (stock[:-1], ranks)):
        try:
            rollover(source, order, 1)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid rollover input accepted")
    print("PASS: rollover, byes, rank pairing, alternation, and rejection on Patch 6 stock matchups")

    expanded_archive = expand_empty_schedule(raw)
    _, entries = archive_layout(expanded_archive)
    _, at, size = entries[3]
    assert special_tables(expanded_archive[at:at+size])["SCHD"].cap == 285
    result = canary(raw, save, opening(csv_games()))
    assert result == canary(raw, save, opening(csv_games()))
    assert initial_hashes == (sha256(archive.read_bytes()).digest(), sha256(saved.read_bytes()).digest())
    print("PASS: archive canary has matching CSV rows, guarded capacity and no input writes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock-archive", type=Path)
    parser.add_argument("--disposable-save", type=Path)
    args = parser.parse_args()
    if bool(args.stock_archive) != bool(args.disposable_save):
        parser.error("both disposable inputs are required for archive/rollover checks")
    if not unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(MatchupTests)
    ).wasSuccessful():
        raise SystemExit(1)
    if args.stock_archive:
        test_disposable(args.stock_archive, args.disposable_save)
