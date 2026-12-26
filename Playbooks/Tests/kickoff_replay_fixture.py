"""Build 192 replay cases for the native kickoff policy test, from two saves."""
import argparse
from pathlib import Path
import os
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'Tools'))
cwd = Path.cwd()
from audit_special_teams import load_teams
os.chdir(cwd)
from special_teams import resolve_lineup

FORMATIONS = (
    ((21,1),(21,2),(2,2),(4,3),(2,1),(4,2),(16,3),(13,2),(14,2),(15,2),(18,2)),
    ((21,1),(21,2),(2,2),(4,2),(10,2),(11,2),(5,2),(6,2),(7,2),(8,2),(9,2)),
    ((21,1),(21,2),(2,1),(1,2),(3,2),(4,1),(3,1),(4,2),(3,3),(3,4),(3,5)),
)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.output.open("w", encoding="ascii") as out:
        for year in (2026, 2040):
            for players, depth, _ in load_teams(year).values():
                depth = {k: v for k, v in depth.items() if 0 <= k[0] <= 22 and 0 <= k[1] <= 15}
                for shape in FORMATIONS:
                    expected = resolve_lineup(players, depth, shape, True, True, True)
                    assert expected is not None and len(set(expected)) == 11
                    print(len(players), len(depth), file=out)
                    for p in players:
                        print(p.player_id, p.position, p.kick_return, p.run_block, int(p.available), file=out)
                    for (pos, rank), pid in sorted(depth.items()):
                        print(pos, rank, pid, file=out)
                    print(*(x for pos, rank in shape for x in (pos, rank-1)), file=out)
                    print(*expected, file=out)

if __name__ == "__main__":
    main()

