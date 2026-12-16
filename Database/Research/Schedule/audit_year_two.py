"""Read-only Patch 6 comparison of the Year 2 seed tables."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"Franchise"/"Schedule"))
from collections import Counter
from native_probe import archive_layout, directory, read_table, special_tables
from schedule_canary import save_db


def audit(root):
    db = save_db((root / "Saves/Saved/SchedulePreseason4.fra").read_bytes())
    tables = {n: read_table(db, a, b) for n, a, b in directory(db)[1]
              if n in ("MOIN", "MOPT", "SEAI", "TEAM", "STTM", "SCHD")}
    def rows(name, fields):
        return tables[name].records(db, fields.split())

    for name, keys in (("MOIN", "MPSA MCSA"), ("SEAI", "SEYR SEWT SEST SEWN SSYE"),
                       ("MOPT", "OPBA")):
        print(name, next(rows(name, keys)))
    print("Active phase/week counts", Counter((r["SEWT"], r["SEWN"])
                                             for r in rows("SCHD", "SEWT SEWN")))
    ids = {r["SLNU"]: r["TGID"] for r in rows("STTM", "SLNU TGID") if r["SLNU"] < 32}
    hosts = {r["TGID"] for r in rows("TEAM", "TGID TAth") if r["TAth"]}
    for suffix in ("stock.rollback", "dat"):
        archive = (root / "data0" / ("DB_TEMPLATES." + suffix)).read_bytes()
        _, off, length = archive_layout(archive)[1][7]
        seed = archive[off:off+length]
        t = special_tables(seed)["SCHD"]
        games = [r for r in t.records(seed, t.fields)
                 if r["SEST"] == r["SESI"] == 0 and r["SEWT"] == 25]
        slots = Counter(r["SEWN"] for r in games if r["GDAT"] == 4)
        print(suffix, len(games), "GDAT=4 missing", sorted(set(range(16))-slots.keys()))
        print("GFTG hosts", [(r["SEWN"], ids[r["GHTG"]]) for r in games if r["GFTG"]],
              "TAth hosts", sorted(hosts))
        # First condition in the native deletion at 374453, plus its week cutoff.
        kept = [r for r in games if r["SEWN"] < 17 and
                not (r["GDAT"] == 3 and 750 <= r["GTOD"] <= 1097)]
        print("Host keys after pruning at flagged week",
              [(w, team, sum(r["SEWN"] == w and ids[r["GHTG"]] == team for r in kept))
               for w in sorted({r["SEWN"] for r in games if r["GFTG"]})
               for team in sorted(hosts)])


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture_root",type=Path,help="existing saved diagnostic fixture (read-only)")
    audit(parser.parse_args().fixture_root)
