"""Compare every logical record in two Patch 6 Franchise saves."""
import argparse
from pathlib import Path
import runpy

reader = runpy.run_path(str(Path(__file__).resolve().parents[3] / "Rosters/db_reader.py"))
keys = {"PLAY": ("PGID",), "TEAM": ("TGID",), "DCHT": ("TGID", "PPOS", "ddep")}


def load(path):
    raw = path.read_bytes()
    database = raw[:reader["u32"](raw, 8)]
    tables = {}
    for name, start, end in reader["directory"](database)[1]:
        table = reader["read_table"](database, start, end)
        rows = [tuple(sorted(row.items())) for row in table.records(database, table.fields)]
        tables[name] = (table.fields, sorted(rows))
    return tables


def keyed(rows, fields):
    index = {}
    for row in rows:
        record = dict(row)
        key = tuple(record[field] for field in fields)
        if key in index:
            raise ValueError(f"Duplicate record key {key}")
        index[key] = record
    return index


def compare(before, after):
    for name in sorted(before.keys() | after.keys()):
        if name not in before or name not in after:
            yield f"{name} table added or removed"
            continue
        left_schema, left_rows = before[name]
        right_schema, right_rows = after[name]
        if left_schema != right_schema:
            yield f"{name} schema changed"
        if left_rows == right_rows:
            continue
        if name not in keys or left_schema != right_schema:
            yield f"{name} records changed ({len(left_rows)} -> {len(right_rows)})"
            continue
        left, right = (keyed(rows, keys[name]) for rows in (left_rows, right_rows))
        for key in sorted(left.keys() | right.keys()):
            if key not in left or key not in right:
                yield f"{name} {key} record added or removed"
                continue
            for field, value in left[key].items():
                new = right[key][field]
                if value != new:
                    yield f"{name} {key} {field} {value} -> {new}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    changes = list(compare(load(args.before), load(args.after)))
    print("\n".join(changes) if changes else "All logical records match")
    raise SystemExit(bool(changes))
