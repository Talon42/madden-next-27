"""Compile verified opening-roster NFL honors into the existing Gameplay history module."""
import argparse
from collections import Counter, defaultdict
import csv
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_INPUT = ROOT / "Rosters/Working Data/CareerStats"
BASELINE = Path(__file__).resolve().parents[1] / "Assets/player-awards-through-2025.csv"
FIELDS = ("poid", "first", "last", "mvp", "pro_bowl", "opoy_dpoy", "oroy_droy")
ALIASES = {"dariusleonard": "shaquilleleonard", "willanderson": "willandersonjr"}
SLOTS = {0: 0, 14: 1, 1: 2, 2: 2, 3: 3, 4: 3}


def read(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def key(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def make_baseline(root, dest, pro_bowl=None):
    crosswalk = read(root / "opening_identity_crosswalk.csv")
    by_name = defaultdict(list)
    by_gsis = {}
    poids = Counter(r["POID"] for r in crosswalk)
    by_poid = {}
    for r in crosswalk:
        if r["GSIS_ID"]:
            if r["GSIS_ID"] in by_gsis or poids[r["POID"]] != 1:
                raise ValueError("Duplicate opening identity")
            by_gsis[r["GSIS_ID"]] = r
            by_poid[r["POID"]] = r
            by_name[key(r["nfl_name"])].append(r)
    counters = defaultdict(lambda: [0, 0, 0, 0])
    ap = read(root / "nfl_ap_awards_2004_2025.csv")
    assert Counter((int(a["season"]), int(a["award_code"])) for a in ap) == {(y, c): 1 for y in range(2004, 2026) for c in range(5)}
    for a in ap:
        year = int(a["season"])
        name = key(a["player_name"])
        name = ALIASES.get(name, name)
        matches = [r for r in by_name[name] if int(r["first_evidence_season"] or 9999) <= year <= int(r["last_evidence_season"] or 0)]
        if len(matches) > 1:
            raise ValueError(f"Ambiguous award identity: {a}")
        if matches:
            counters[matches[0]["GSIS_ID"]][SLOTS[int(a["award_code"])]] += 1
    if pro_bowl is not None:
        seen = set()
        for row in read(pro_bowl):
            year = int(row["season"])
            r = by_poid.get(row["POID"])
            if (row["award_code"] != "14" or not 2005 <= year <= 2025 or not r
                    or (r["PGID"],r["PFNA"],r["PLNA"]) != (row["PGID"],row["PFNA"],row["PLNA"])
                    or not row["source_url"].startswith("https://")):
                raise ValueError(f"Invalid or mismatched selection: {row}")
            pair = (r["GSIS_ID"], year)
            if pair in seen:
                raise ValueError(f"Duplicate selection {pair}")
            seen.add(pair)
            if not int(r["first_evidence_season"] or 9999) <= year <= int(r["last_evidence_season"] or 0):
                raise ValueError(f"Out-of-career selection {pair}")
            counters[pair[0]][1] += 1
    pilot = {"JackLa00": (2, 0, 0), "GarrMy00": (0, 2, 0), "StafMa00": (1, 0, 0),
             "AndeWi01": (0, 0, 1), "BarkSa00": (0, 1, 1)}
    for player, want in pilot.items():
        for gid, r in by_gsis.items():
            if r["PFR_ID"] == player:
                a = counters[gid]
                assert (a[0], a[2], a[3]) == want
                break
        else:
            raise ValueError(f"Could not verify pilot {player}")
    with dest.open("w", newline="", encoding="ascii") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(FIELDS)
        for gid in sorted(counters, key=lambda gid: int(by_gsis[gid]["POID"])):
            r = by_gsis[gid]
            writer.writerow([r["POID"], r["PFNA"], r["PLNA"], *counters[gid]])
    print(f"{len(counters)} total opening players; sums {[sum(v[i] for v in counters.values()) for i in range(4)]}")


def compile_inc(source, dest):
    lines = ["// Generated from player-awards-through-2025.csv; do not edit.", "constexpr AwardRow awardRows[]={"]
    prev = -1
    for r in read(source):
        poid = int(r["poid"])
        counts = [int(r[f]) for f in FIELDS[3:]]
        names = [r["first"], r["last"]]
        if (not prev < poid < 32767 or not any(counts) or not all(0 <= n <= 22 for n in counts)
                or not all(re.fullmatch(r"[A-Za-z0-9 .'\\-]{1,31}", n) for n in names)):
            raise ValueError(f"Invalid authored awards row: {r}")
        prev = poid
        lines.append('    {%d,"%s","%s",{%s}},' % (poid, *names, ",".join(map(str, counts))))
    if prev < 0:
        raise ValueError("Empty source")
    dest.write_text("\n".join(lines + ["};", ""]), encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--make-baseline", action="store_true")
    parser.add_argument("--source-dir", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--pro-bowl", type=Path, help="Audited year/native-code/POID/PGID/opening name selections CSV")
    args = parser.parse_args()
    if args.make_baseline:
        make_baseline(args.source_dir, args.output, args.pro_bowl)
    else:
        compile_inc(BASELINE, args.output)
