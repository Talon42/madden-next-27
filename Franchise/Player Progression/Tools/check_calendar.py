"""Read-only Patch 6 progression calendar and checkpoint inspection."""
import argparse
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Rosters"))
from build_roster import member
from db_reader import active_records, directory, read_table, u32

SKILLS = "PAWR PCTH PCAR PTHA PKAC PBTK PTAK PPBK PRBK PKRT PSTA".split()
CLUBS = range(32)
PLAYOFFS = {50: "Wild Card", 75: "Divisional", 100: "Conference",
            125: "Super Bowl", 150: "Pro Bowl"}


def database(data):
    """Locate and guard the native DB extent; the shared reader checks CRCs."""
    at = data.index(b"DB\x00\x08")
    end = at + u32(data, at + 8)
    if end > len(data):
        raise ValueError("Truncated DB payload")
    return data[at:end]


def load(data, *tables):
    extents = {name: (start, end) for name, start, end in directory(data)[1]}
    out = {}
    for name in tables:
        start, end = extents[name]
        table = read_table(data, start, end)
        out[name] = list(active_records(data, table, table.fields, name))
    return out


def calendar(scwe, schedule):
    phases = {9: {row["SEWN"]: row for row in scwe if row["SEST"] == 9},
              0: {row["SEWN"]: row for row in scwe if row["SEST"] == 0}}
    by_week = {}
    for row in schedule:
        phase = 9 if row["SEWT"] == 0 else 0
        if row["SEWT"] not in (0, 25, *PLAYOFFS):
            continue
        by_week.setdefault((phase, row["SEWN"]), []).append(row)
    print("Phase          Index   Games   Clubs  PPRD  PRAR  Assessment")
    for phase in (9, 0):
        items = phases[phase]
        keys = sorted(set(items) | {week for p, week in by_week if p == phase})
        for week in keys:
            games = by_week.get((phase, week), [])
            actual = {g[key] for g in games if g["GSTA"] for key in ("GATG", "GHTG")}
            # Seed playoff rows are unassigned; do not mislabel their zeros as Bears.
            clubs = sum(team in CLUBS for team in actual)
            row = items.get(week)
            period, flag = (row["PPRD"], row["PRAR"]) if row else ("-", "-")
            after = [w for w, r in items.items() if w >= week and r["PRAR"]]
            finish = min(after, default=31)
            if not row and games:
                note = "missing progression period"
            elif not games:
                note = "no game rows"
            elif finish == week:
                note = "flagged week; participating teams eligible"
            elif finish == week + 1:
                nxt = by_week.get((phase, finish), [])
                if any(not g["GSTA"] for g in nxt):
                    note = "early award possible; next-round teams unresolved"
                else:
                    future = {g[k] for g in nxt for k in ("GATG", "GHTG")}
                    missing = sorted((actual - future) & set(CLUBS))
                    note = (f"early candidate club IDs: {','.join(map(str, missing))}"
                            if missing else "no early candidate in this snapshot")
            else:
                note = "scores only; not an award week"
            label = ("Preseason" if phase == 9 else
                     PLAYOFFS.get(games[0]["SEWT"] if games else 25, f"Regular W{week + 1}"))
            print(f"{label:14} {week:5} {len(games):7} {clubs:7} {period:5} {flag:5}  {note}")
    print("Eligibility, not measured execution. Completed saves can resolve postseason slots")
    print("that were still placeholders when the earlier game result was processed.")


def save(path):
    result = load(database(path.read_bytes()), "SEAI", "SCWE", "SCHD", "MOPT", "PLAY", "PROR")
    se, opt = result["SEAI"], result["MOPT"]
    if len(se) != 1 or len(opt) != 1:
        raise ValueError(f"Unexpected SEAI or MOPT record count: {path}")
    print(f"{path.name}: season={se[0]['SEYR']} SEST={se[0]['SEST']} "
          f"SEWN={se[0]['SEWN']} SEWT={se[0]['SEWT']} OPLP={opt[0]['OPLP']}")
    players = {r["PGID"]: r for r in result["PLAY"] if r["TGID"] in CLUBS}
    originals = {r["PGID"]: r for r in result["PROR"]}
    teams = {players[i]["TGID"] for i in originals.keys() & players.keys()}
    print(f"  Club PLAY rows={len(players)}; matched PROR={len(originals.keys() & players.keys())}, "
          f"clubs={len(teams)}; PPGA histogram={dict(sorted(Counter(r['PPGA'] for r in players.values()).items()))}; "
          f"PPSP nonzero={sum(r['PPSP'] != 0 for r in players.values())}")
    return result, players, originals


def compare(a, b):
    after = save(b)
    before_tables, prior, old = a
    after_tables, latest, new = after
    if before_tables["SEAI"][0]["SEYR"] != after_tables["SEAI"][0]["SEYR"]:
        print("  Season changed: weekly and annual effects cannot be separated.")
    ids = [i for i in prior.keys() & latest.keys()
           if (prior[i]["POID"], prior[i]["TGID"]) == (latest[i]["POID"], latest[i]["TGID"])]
    changes = Counter(latest[i]["TGID"] for i in ids
                      if any(prior[i][field] != latest[i][field] for field in SKILLS))
    refresh = Counter(latest[i]["TGID"] for i in ids if i in new and old.get(i) != new[i])
    print(f"  Adjacent: {len(ids)} matched club players; PWRA trait changes={sum(changes.values())}, "
          f"PROR new/changed={sum(refresh.values())}; PROR can be rewritten with identical values.")
    print("  Team ID         PWRA trait changes     Visible PROR changes")
    for club in CLUBS:
        if refresh[club] or changes[club]:
            print(f"  {club:7} {changes[club]:25} {refresh[club]:24}")
    return after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--templates", type=Path, help="DB_TEMPLATES.dat, reads members 3 and 12")
    parser.add_argument("saves", nargs="*", type=Path, help="ordered .fra checkpoints for one franchise")
    args = parser.parse_args()
    if not args.templates and not args.saves:
        parser.error("provide --templates and/or .fra checkpoints")
    if args.templates:
        archive = args.templates.read_bytes()
        template = load(member(archive, 3), "SCWE", "MOPT")
        print(f"{args.templates.name}: SCWE member 3 with NEXT opening schedule member 12; "
              f"template OPLP={template['MOPT'][0]['OPLP']} (check saved option independently)")
        calendar(template["SCWE"], load(member(archive, 12), "SCHD")["SCHD"])
    if args.saves:
        print("Saved checkpoints (ordered):")
        first = before = save(args.saves[0])
        for next_path in args.saves[1:]:
            before = compare(before, next_path)
        if first[0]["SCWE"] != before[0]["SCWE"]:
            print("Warning: starting and ending SCWE differed; showing final snapshot below.")
        print("Final saved calendar:")
        calendar(before[0]["SCWE"], before[0]["SCHD"])


if __name__ == "__main__":
    main()
