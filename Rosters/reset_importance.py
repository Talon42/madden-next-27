"""Recalculate only club PIMP in canonical opening roster CSV mirrors."""
import argparse
from collections import Counter
from pathlib import Path
import sys

from derived import POSITIONS
from importance import CLUBS, FREE_AGENT, opening_values
from reset_tendencies import read

DB = Path(__file__).resolve().parents[1] / "Database"


def prepare(root):
    paths = sorted(root.glob("TEAMS.*.PLAY.csv"))
    main = root / "TEMPLATES.PLAY.csv"
    if len(paths) != 33:
        raise ValueError("Expected 32 club and one free-agent opening copy")
    inputs = {p: read(p) for p in [main, *paths]}
    teams, peers = set(), {}
    for path in paths:
        rows = inputs[path][1]
        ids = {int(r["TGID"]) for r in rows}
        if len(ids) != 1 or teams & ids or not ids <= CLUBS | {FREE_AGENT}:
            raise ValueError(f"Inconsistent affiliations in {path}")
        teams.update(ids)
        for row in rows:
            pid = row["PGID"]
            if pid in peers:
                raise ValueError(f"Duplicate opening player {pid}")
            peers[pid] = row
    roster, seen = [], set()
    for row in inputs[main][1]:
        if int(row["TGID"]) not in teams:
            continue
        pid = row["PGID"]
        if (pid in seen or pid not in peers or
            any(row[k] != peers[pid][k] for k in ("TGID", "POID", "PPOS", "POVR", "PIMP"))):
            raise ValueError(f"Unmatched template player {pid}")
        roster.append(row)
        seen.add(pid)
    if seen != peers.keys():
        raise ValueError("Opening roster missing mirror identities")

    counts = Counter()
    values = opening_values((int(r["TGID"]), int(r["PPOS"]), int(r["POVR"]),
                             int(r["PIMP"]), False) for r in roster)
    for row, value in zip(roster, values, strict=True):
        new = str(value)
        if row["PIMP"] != new:
            at = int(row["PPOS"])
            counts[POSITIONS[at], int(row["PIMP"]), value] += 1
            row["PIMP"] = peers[row["PGID"]]["PIMP"] = new
    updates = {}
    for path, (before, _, encode) in inputs.items():
        after = encode()
        if after != before:
            updates[path] = before, after
    return updates, counts, len(roster), sum(int(r["TGID"]) == FREE_AGENT for r in roster)


def run(apply=False):
    updates, counts, total, free = prepare(DB)
    changed = sum(counts.values())
    print(f"{total - free} club players; {changed} updates; {free} free agents preserved; "
          f"{len(updates)} mirrored CSV tables changed.")
    for pos in POSITIONS:
        count = sum(n for (p, old, new), n in counts.items() if p == pos)
        if count:
            print(f"{pos}: {count}")
    if not apply or not updates:
        return
    sys.path.insert(0, str(DB / "Tools"))
    from database_tables import make_backup, finish_backup
    if any(path.read_bytes() != before for path, (before, _) in updates.items()):
        raise ValueError("CSV changed concurrently; retry from new inputs")
    backup = make_backup(DB)
    for path, (before, _) in updates.items():
        (backup / path.name).write_bytes(before)
    written = []
    try:
        for path, (before, after) in updates.items():
            if path.read_bytes() != before:
                raise ValueError(f"Concurrent edit: {path}")
            written.append(path)
            path.write_bytes(after)
            if path.read_bytes() != after:
                raise ValueError(f"Readback failed: {path}")
        if prepare(DB)[0]:
            raise ValueError("PIMP write not idempotent; reverting")
    except Exception:
        for path in written:
            path.write_bytes(updates[path][0])
        raise
    finish_backup(backup)
    print(f"CSV rollback: {backup}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--apply", action="store_true")
    run(cli.parse_args().apply)
