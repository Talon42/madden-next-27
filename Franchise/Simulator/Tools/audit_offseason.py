"""Read-only comparison of actual Madden offseason checkpoints (no simulated transitions)."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from simulator import directory, read_table, need, stable_read
from db_reader import active_records, free_chain

def checkpoint(data):
    tables = {k: read_table(data, a, b) for k, a, b in directory(data)[1]}
    def rows(k, *f):
        return list(active_records(data, tables[k], f, k))
    m, = rows("MOIN", "MCSA", "MPSA")
    s, = rows("SEAI", "SEYR", "SEWT", "SEWN")
    l, = rows("SLRI", "SCAD", "SMAD")
    play = rows("PLAY", "TGID", "PGID", "POID", "PPOS", "PCSA", "PCYL", "PFNA", "PLNA")
    team = [r for r in rows("TEAM", "TGID", "TMSA", "TCP0", "TCP1") if r["TGID"] < 32]
    ids = {r["TGID"] for r in team}
    need(ids == set(range(32)) and len(team) == 32, "Expected 32 unique clubs")
    by_id = {r["PGID"]: r for r in play}
    need(len(play) == len(by_id), "Duplicate player ID")
    prospect = {k: r for k, r in by_id.items() if r["TGID"] == 1015}
    positions = Counter(r["PPOS"] for r in prospect.values())
    sum_charges = Counter()
    for r in play:
        sum_charges[r["TGID"]] += r["PCSA"]
    payroll = [{**r, "player_sum": sum_charges[r["TGID"]],
                "residual": r["TMSA"] - r["TCP0"] - sum_charges[r["TGID"]]}
               for r in sorted(team, key=lambda x: x["TGID"])]
    picks = {r["DPNM"] for r in rows("DRPK", "DPNM") if r["DPNM"] != 511}
    def links(table):
        records = rows(table, "PGID")
        ix = {r["PGID"] for r in records}
        return {"rows": len(records), "unique_ids": len(ix),
                "outside_pool": len(ix - prospect.keys()), "prospects_missing": len(prospect.keys() - ix)}
    scout = {t: links(t) for t in ("DRPL", "SPLA")}
    flags = []
    if any(r["residual"] for r in payroll):
        flags.append("payroll_does_not_reconcile")
    # Only gate the pre-draft states where the native pool is expected to exist.
    if m["MCSA"] in (14, 15, 16, 18, 19):
        if len(prospect) < len(picks):
            flags.append("fewer_prospects_than_draft_picks")
        if set(positions) != set(range(21)):
            flags.append("prospect_position_coverage_incomplete")
    if m["MCSA"] in (18, 19) and any(
        s["rows"] != s["unique_ids"] or s["outside_pool"] or s["prospects_missing"]
        for s in scout.values()
    ):
        flags.append("scouting_links_do_not_match_pool")
    return {"sha256": sha256(data).hexdigest(), "phase": m | s, "salary_rules": l,
            "payroll_units_usd": 10_000, "teams": payroll, "draft_picks": len(picks),
            "prospects": len(prospect), "positions": dict(sorted(positions.items())),
            "scouting": scout, "player_rows": len(play), "physical_player_rows": tables["PLAY"].used,
            "deleted_player_rows": len(free_chain(data, tables["PLAY"], "PLAY")),
            "player_capacity": tables["PLAY"].cap,
            "max_pgid": max(by_id, default=0), "flags": flags}, by_id

def delta(before, after):
    common = before.keys() & after.keys()
    def identity(r):
        return r["POID"], r["PFNA"], r["PLNA"]
    return {"new_pgids": len(after.keys() - before.keys()), "missing_pgids": len(before.keys() - after.keys()),
            "new_prospects_using_new_pgids": sum(after[k]["TGID"] == 1015 for k in after.keys() - before.keys()),
            "new_prospects_reusing_existing_pgids": sum(after[k]["TGID"] == 1015
                and identity(before[k]) != identity(after[k]) for k in common)}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("save", type=Path, nargs="+", help="Explicit saves in order; don't pass the entire save folder.")
    p.add_argument("--strict", action="store_true", help="Exit 1 if any captured phase has a failed invariant.")
    a = p.parse_args()
    out, prev = [], None
    try:
        for path in a.save:
            entry, current = checkpoint(stable_read(path.resolve()))
            entry["save"] = path.name
            if prev is not None:
                entry["delta_from_previous_argument"] = delta(prev, current)
            out.append(entry)
            prev = current
    except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
        p.exit(2, f"Unable to audit: {e}\n")
    print(json.dumps(out, indent=2))
    if a.strict and any(x["flags"] for x in out):
        raise SystemExit(1)

if __name__ == "__main__":
    main()
