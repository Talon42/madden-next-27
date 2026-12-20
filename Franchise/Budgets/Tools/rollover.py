"""Compare consecutive Madden 05 season snapshots without editing saves."""
import csv
import sys
from pathlib import Path

from audit_budget import records


def snapshot(path):
    data = Path(path).read_bytes()
    year = records(data, "SEAI")[0]["SEYR"]
    cap = records(data, "SLRI")[0]["SCAD"]
    players = records(data, "PLAY")
    teams = {}
    for team in records(data, "TEAM"):
        tid = team["TGID"]
        if tid >= 32:
            continue
        roster = [p for p in players if p["TGID"] == tid]
        charge = sum(p["PCSA"] for p in roster) + team["TCP0"]
        teams[tid] = (team["TSNA"], len(roster), cap - charge * 10000,
                      (team["TMSA"] - charge) * 10000,
                      team["TCP0"] * 10000, team["TCP1"] * 10000)
    return year, teams, records(data, "OTIS")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Pass earlier.fra later.fra")
    year, before, _ = snapshot(sys.argv[1])
    later, after, history = snapshot(sys.argv[2])
    if later != year + 1 or before.keys() != after.keys() or len(after) != 32:
        sys.exit("Expected consecutive years and matching team IDs")
    owner = {r["TGID"]: r for r in history if r["SEYR"] == year}
    out = csv.writer(sys.stdout, lineterminator="\n")
    fields = "team players room_usd stored_difference_usd current_penalty_usd future_penalty_usd"
    out.writerow(["id"] + [prefix + f for prefix in ("before_", "after_")
                             for f in fields.split()] + ["OWIS_raw", "OWES_raw"])
    for tid in sorted(before):
        row = owner.get(tid, {})
        out.writerow([tid, *before[tid], *after[tid], row.get("OWIS"), row.get("OWES")])
