"""Read-only report of verified editor staging offsets."""
import argparse
import re
from pathlib import Path

# The control runs both set these when Done is pressed.
DONE_BOOKKEEPING = {0x0CC, 0x1FC}
VERIFIED_FIELDS = {0x098: "Speed", 0x0AC: "Visor"}


def runs(log):
    changes = {}
    for line in log.splitlines():
        match = re.search(r"Stage audit: offset=([\dA-F]+) before=([\dA-F]+) done=([\dA-F]+)", line)
        if match:
            offset, old, new = (int(value, 16) for value in match.groups())
            if offset in changes:
                raise ValueError(f"Duplicate staging offset {offset:03X}")
            changes[offset] = (old, new)
        match = re.search(r"Stage audit: Done observed, player=(\d+) changed bytes=(\d+)", line)
        if match:
            player, count = map(int, match.groups())
            if len(changes) != count:
                raise ValueError("Incomplete staging trace")
            yield player, changes
            changes = {}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    for player, changes in runs(args.log.read_text(encoding="utf-8-sig")):
        print(f"Player {player}")
        for offset, (old, new) in sorted(changes.items()):
            if offset not in DONE_BOOKKEEPING:
                print(f"  {VERIFIED_FIELDS.get(offset, 'Unmapped')} {offset:03X} {old} -> {new}")
        if not changes.keys() - DONE_BOOKKEEPING:
            print("  No player-field delta")
