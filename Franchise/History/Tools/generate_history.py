"""Validate and compile the editable baseline; no game files are read or written."""
import csv
from pathlib import Path
import sys


def generate(source: Path, output: Path) -> None:
    with source.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 32:
        raise ValueError("Exactly 32 clubs required")
    out = ["// Generated from baseline-2025.csv; do not edit.", "constexpr Baseline history[]={"]
    seen = set()
    for toid, row in enumerate(rows, 1):
        if int(row["toid"]) != toid:
            raise ValueError("TOID must be in order from 1 through 32")
        team = row["team"]
        if not team.isascii() or not team.isalpha() or not team.isupper() or team in seen:
            raise ValueError("Invalid or duplicate club code")
        seen.add(team)
        values = [int(row[k]) for k in ("wins", "losses", "ties", "winning_seasons")]
        if not all(0 <= v <= 2000 for v in values) or not 0 < values[-1] <= min(106, values[0]):
            raise ValueError(f"Invalid baseline for {team}")
        out.append("    {" + ",".join(map(str, values)) + "}, // " + team)
    out.append("};")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(out) + "\n", encoding="ascii")


if __name__ == "__main__":
    generate(Path(__file__).resolve().parents[1] / "Assets/baseline-2025.csv", Path(sys.argv[1]))
