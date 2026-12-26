"""Prepare the isolated three-TE test archive; never writes the game or stage.

Use the installed Test6 DB_TEMPLATES as the pinned source. The caller must
install the paired test candidate after closing the game, with rollback.
"""
from __future__ import annotations
import argparse
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "Database/Tools"), str(ROOT / "Rosters")]
from db_reader import archive_layout, directory
from table_codec import export_csv, import_csv, read

SOURCE_SHA = "512df5159f745fc73dcca27afe593cfbd21f3e5ddc15b75c16f8c7c2eae51120"
MEMBER = 9
TE = 4

def build(source: bytes) -> bytes:
    if sha256(source).hexdigest() != SOURCE_SHA:
        raise ValueError("Test6 source hash mismatch; do not overwrite a different build.")
    result = source
    for tag, count in (("PLPS", 21), ("DRPS", 17)):
        original = read(result, MEMBER, tag)
        reader = csv.DictReader(StringIO(export_csv(result, MEMBER, tag)))
        rows = list(reader)
        assert len(rows) == count and reader.fieldnames
        matches = [r for r in rows if int(r["PPOS"]) == TE and int(r["PDRP"]) == TE]
        assert len(matches) == 1
        row = matches[0]
        assert (row["PPIR"], row["PPIA"]) == ("2", "1")
        assert sum(int(r["PPIR"]) for r in rows) == 44
        fb = [r for r in rows if int(r["PPOS"]) == int(r["PDRP"]) == 2]
        assert len(fb) == 1 and (fb[0]["PPIR"], fb[0]["PPIA"]) == ("0", "0")
        row["PPIR"] = "3"
        output = StringIO(newline="")
        writer = csv.DictWriter(output, reader.fieldnames, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(rows)
        result, changes = import_csv(result, MEMBER, tag, output.getvalue())
        assert len(changes) == 1
        change = changes[0]
        assert (change.column, change.before, change.after) == ("PPIR", 2, 3)
        want = [dict(r) for r in original.rows]
        want[change.row]["PPIR"] = 3
        assert tuple(want) == read(result, MEMBER, tag).rows
        assert sum(r["PPIR"] for r in want) == 45
        print(f"{tag} row {change.row}: TE PPIR 2 -> 3; available PPIA stays 1; total 44 -> 45")
    # Check exact TERF layout and independently ensure every changed archive
    # byte is within only the two intended tables (including private CRCs).
    old_layout = archive_layout(source)
    assert old_layout == archive_layout(result)
    _, entries = old_layout
    _, start, length = entries[MEMBER]
    _, locations = directory(source[start:start + length])
    assert directory(result[start:start + length])[1] == locations
    ranges = [(start + s, start + e + 4) for tag, s, e in locations if tag in ("PLPS", "DRPS")]
    changed = [i for i, (a, b) in enumerate(zip(source, result)) if a != b]
    assert len(source) == len(result) and changed
    assert all(any(s <= i < e for s, e in ranges) for i in changed)
    print(f"Archive change: {len(changed)} bytes across two validated tables only.")
    return result

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    allowed = (ROOT / "Franchise/Depth Chart/Build Output").resolve()
    if not output.is_relative_to(allowed) or output.exists() or output == source:
        raise ValueError("Use a new output file under Depth Chart/Build Output only.")
    original = source.read_bytes()
    candidate = build(original)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as stream:
        stream.write(candidate)
    assert output.read_bytes() == candidate
    assert source.read_bytes() == original
    print("SHA256", sha256(candidate).hexdigest())
    players = read(candidate, 5, "PLAY").rows
    counts = Counter(p["TGID"] for p in players if p["PPOS"] == TE)
    print("Opening clubs natural TE", sum(counts[i] for i in range(1, 33)),
          "under floor", [(i, counts[i]) for i in range(1, 33) if counts[i] < 3],
          "FA", counts[1009])

if __name__ == "__main__":
    main()
