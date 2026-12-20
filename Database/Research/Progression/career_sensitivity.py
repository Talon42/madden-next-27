"""Read-only historical career sensitivity; no game, save, or table writes."""
import argparse
from collections import defaultdict
from pathlib import Path
from statistics import mean
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Franchise" / "Player Progression" / "Tools"))
from check_calendar import database, load


def clip(v):
    return min(99, max(0, v))


def project(paths, entries, gains, start, end):
    scenarios = [(d, m) for d in entries for m in gains]
    values = defaultdict(list)
    for root in paths:
        prior, states = {}, {}
        years = []
        for path in sorted(root.glob("Reg*.fra")):
            year = int(path.stem[3:])
            years.append(year)
            rows = load(database(path.read_bytes()), "PLAY")["PLAY"]
            current, new = {}, {}
            for r in rows:
                if r["TGID"] not in {*range(32), 1009}:
                    continue
                key = (r["POID"], r["PFNA"], r["PLNA"], r["PCOL"])
                if key in current:
                    raise ValueError(f"Duplicate identity in {path.name}: {key}")
                v = r["POVR"]
                current[key] = r
                if key in prior and r["PYRP"] == prior[key]["PYRP"] + 1:
                    delta = v - prior[key]["POVR"]
                    new[key] = [clip(old + (delta * m if delta > 0 else delta))
                                for old, (_, m) in zip(states[key], scenarios)]
                elif year > years[0] and r["PYRP"] == 0:
                    new[key] = [clip(v + d) for d, _ in scenarios]
                else:
                    new[key] = [v] * len(scenarios)
                if (0, 1.0) in scenarios:
                    assert new[key][scenarios.index((0, 1.0))] == v
            if start <= year <= end:
                club = [(r, new[k]) for k, r in current.items() if r["TGID"] < 32]
                for j, scenario in enumerate(scenarios):
                    o = [v[j] for _, v in club]
                    q = [v[j] for r, v in club if r["PPOS"] == 0]
                    values[scenario].append((mean(o), sum(v >= 90 for v in o),
                        sum(v >= 90 for v in q), sum(v >= 85 for v in o),
                        sum(v >= 80 for v in o), sum(v < 65 for v in o)))
            prior, states = current, new
        if not years or years != list(range(years[0], years[-1] + 1)):
            raise ValueError(f"Missing regular-season checkpoints: {root}")
        print(f"{root.name}: {years[0]}-{years[-1]}")
    print("Entry  Positive annual delta   Mean   90+  QB90+   85+   80+  <65")
    for d, m in scenarios:
        result = values[d, m]
        if not result:
            raise ValueError("No checkpoints in requested evaluation period")
        print(f"{d:5.1f} {m:22.2f} " + " ".join(f"{mean(col):6.1f}" for col in zip(*result)))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("runs", type=Path, nargs="+")
    ap.add_argument("--entry", type=float, nargs="+", default=[0, 2, 4, 6])
    ap.add_argument("--gain", type=float, nargs="+", default=[.75, 1, 1.25])
    ap.add_argument("--years", type=int, nargs=2, default=[2046, 2055])
    a = ap.parse_args()
    if any(m < 0 for m in a.gain) or a.years[0] > a.years[1]:
        ap.error("Gain factors must be nonnegative and years consecutive")
    project(a.runs, a.entry, a.gain, *a.years)


if __name__ == "__main__":
    main()
