"""Compare a disposable 2026 franchise snapshot with the canonical matchups."""
import argparse
from collections import Counter
import csv
from pathlib import Path

from native_probe import special_tables
from plan import opening
from schedule_canary import runtime_ids, save_db


def check_save(data, reference):
    db = save_db(data)
    tables = special_tables(db)
    ids = {i: team for team, i in runtime_ids(db).items()}
    schedule = tables["SCHD"]
    state = next(tables["SEAI"].records(db, ("SEST", "SEWT", "SEWN", "SERW", "SEFP",
                                             "SNPW", "SNWP", "SEYR")))
    names = ("SEWT", "SEWN", "GATG", "GHTG", "GASC", "GHSC", "GSTA")
    rows = tuple(schedule.records(db, names))
    phase = {0: "PRE", 25: "REG"}
    games = Counter((phase[r["SEWT"]], r["SEWN"]+1, ids[r["GATG"]], ids[r["GHTG"]])
                    for r in rows if r["SEWT"] in phase and r["GATG"] in ids and r["GHTG"] in ids)
    expected = Counter(g for g in reference if g[0] in {p for p, _, _, _ in games})
    other = Counter((r["SEWT"], r["SEWN"]) for r in rows if r["SEWT"] not in phase)
    print(f"Active schedule {schedule.used}/{schedule.cap}, state: {state}")
    print(f"Active known games: {sum(games.values())}; other phase/week slots: {dict(other)}")
    print("Missing expected matchups:", sum((expected-games).values()))
    print("Unexpected matchups:", sum((games-expected).values()))
    if state["SEWT"] == 25:
        print("Week 18 is active:", sum(v for (p,w,_,_),v in games.items() if p=="REG" and w==18))
        print("Earlier preseason scheduled games retained in active table:",
              sum(v for (p,_,_,_),v in games.items() if p=="PRE"))
    good = (state["SEWT"] in phase and games and games == expected
            and any(p == phase[state["SEWT"]] for p, _, _, _ in games))
    return bool(good)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("disposable_save", type=Path)
    args = cli.parse_args()
    with (Path(__file__).resolve().parents[1] / "Assets/2026.csv").open(newline="") as source:
        reference = opening((r["phase"], r["week"], r["away"], r["home"])
                            for r in csv.DictReader(source))
    raise SystemExit(0 if check_save(args.disposable_save.read_bytes(), reference) else 1)
