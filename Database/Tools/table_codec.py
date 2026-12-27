"""Lossless edits of occupied rows in raw DB v8 and uncompressed TERF members."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from hashlib import sha256
from io import StringIO
from pathlib import Path
import re
import sys
from struct import pack_into

# Accept the legacy reader during workspace reorganization; prefer the
# adjacent canonical copy once it is moved into Database/Tools.
if not Path(__file__).with_name("db_reader.py").exists():
    sys.path.append(str(Path(__file__).resolve().parents[2] / "Rosters"))
from db_reader import archive_layout, crc, directory, read_table, free_chain


Native = str | int
_META = ("_row", "_identity")
_NUMBER = re.compile(r"(?:0|[1-9][0-9]*)\Z")
# IDs naming the row, not references that are legitimately editable.
_ID_FIELDS = {
    "PLAY": {"PGID"}, "TEAM": {"TGID"}, "STAD": {"SGID"},
    "CITY": {"CYID"}, "COCH": {"CCID"}, "DCHT": {"TGID", "ddep", "PPOS"},
    "DRPL": {"PGID"}, "DRPK": {"DPRN", "DPPN"},
    "SMRC": {"MRID"},
    # PLAB exposes presentation names only; never change assignments or ordering.
    "PLAB": {"BGID", "BOFF", "BORD", "PI34"},
    **{table: {"PGID"} for table in ("PCDE","PCKI","PCKP","PCNG","PCOF","PCOL")},
    **{table: {"PGID","SEYR"} for table in ("PSDE","PSKI","PSKP","PSOF","PSOL")},
    "PSNG": {"PGID","SEYR","sgYY"},
}


@dataclass(frozen=True)
class TableData:
    columns: tuple[str, ...]
    rows: tuple[dict[str, Native], ...]


@dataclass(frozen=True)
class CellChange:
    row: int
    column: str
    before: Native
    after: Native


def _open(source: bytes, member: int | None, table: str):
    if not isinstance(table, str) or len(table) != 4 or not table.isascii():
        raise ValueError("Expected an exact four-character native table name")
    if member is None:
        start, length = 0, len(source)
    else:
        if type(member) is not int or member < 0:
            raise ValueError("Expected a nonnegative TERF member number")
        if len(source) < 16:
            raise ValueError("Invalid TERF header")
        _, entries = archive_layout(source)
        if member >= len(entries):
            raise ValueError("TERF member out of range")
        _, start, length = entries[member]
    db = source[start:start + length]
    _, locations = directory(db)
    for name, first, end in locations:
        if name == table:
            schema = read_table(db, first, end)
            if schema.size <= 0:
                raise ValueError("Invalid DB row size")
            if any(not width or (kind == 0 and (width % 8 or bit % 8))
                   for kind, bit, width in schema.fields.values()):
                raise ValueError("Invalid native field layout")
            return db, start, schema
    raise ValueError(f"No native table {table!r} at selected coordinate")


def read(source: bytes, member: int | None, table: str) -> TableData:
    db, _, schema = _open(source, member, table)
    columns = tuple(schema.fields)
    return TableData(columns, tuple(schema.records(db, columns)))


def _tokens(db, schema, member, table):
    first = schema.start + 40 + 16 * len(schema.fields)
    # Descriptor bytes lock the native field layout. Each row has a separate
    # token so editing other tables/archive members does not stale this CSV.
    salt = (f"{member!r}:{table}:".encode("ascii")
            + db[schema.start + 40:first])
    for i in range(schema.used):
        at = first + i * schema.size
        yield at, sha256(salt + i.to_bytes(4, "little") +
                         db[at:at + schema.size]).hexdigest()


def export_csv(source: bytes, member: int | None, table: str) -> str:
    db, _, schema = _open(source, member, table)
    columns = tuple(schema.fields)
    out = StringIO(newline="")
    writer = csv.writer(out, lineterminator="\r\n")
    writer.writerow((*_META, *columns))
    for i, ((_, token), row) in enumerate(zip(_tokens(db, schema, member, table),
                                            schema.records(db, columns))):
        writer.writerow((i, token, *(row[c] for c in columns)))
    return out.getvalue()


def _payload(text, kind, width, old_bits):
    if kind == 0:
        if "\0" in text:
            raise ValueError("Embedded NUL in text field")
        data = text.encode("latin1")
        n = width // 8
        if len(data) > n:
            raise ValueError("Text exceeds native field width")
        # Preserve opaque padding after the new terminator. Full-width
        # native text is legal and has no terminator.
        prev = old_bits.to_bytes(n, "little")
        data += b"\0" if len(data) < n else b""
        return int.from_bytes(data + prev[len(data):], "little"), text
    if kind not in (2, 3):
        raise ValueError(f"Unsupported editable field kind {kind}")
    # DB v8 numeric values are edited as native unsigned bit patterns.
    if not _NUMBER.fullmatch(text):
        raise ValueError("Expected unsigned base-10 native value")
    value = int(text)
    if value >= 1 << width:
        raise ValueError("Numeric value exceeds native field width")
    return value, value


def import_csv(source: bytes, member: int | None, table: str,
               csv_text: str) -> tuple[bytes, tuple[CellChange, ...]]:
    db, offset, schema = _open(source, member, table)
    columns = tuple(schema.fields)
    chain = free_chain(db, schema, table)
    deleted = frozenset(chain)
    reader = csv.reader(StringIO(csv_text, newline=""), strict=True)
    try:
        if tuple(next(reader, ())) != (*_META, *columns):
            raise ValueError("CSV header does not match the native table")
        out = bytearray(source)
        expected = []
        changes = []
        for i, ((at, token), values) in enumerate(zip(_tokens(db, schema, member, table),
                                                    schema.records(db, columns))):
            incoming = next(reader, None)
            if incoming is None or len(incoming) != 2 + len(columns):
                raise ValueError(f"Missing or malformed CSV row {i}")
            if incoming[:2] != [str(i), token]:
                raise ValueError(f"Invalid native row identity at row {i}")
            original = raw = int.from_bytes(db[at:at + schema.size], "little")
            touched = 0
            for col, new in zip(columns, incoming[2:]):
                old = values[col]
                if new == str(old):
                    continue
                if i in deleted:
                    raise ValueError(f"Deleted native row is read-only: {table}[{i}]")
                if col in _ID_FIELDS.get(table, ()):
                    raise ValueError(f"Native identity column cannot change: {table}.{col}")
                kind, bit, width = schema.fields[col]
                field_mask = (1 << width) - 1
                try:
                    payload, logical = _payload(new, kind, width, original >> bit & field_mask)
                except ValueError as exc:
                    raise ValueError(f"Row {i} {col}: {exc}") from exc
                mask = field_mask << bit
                if touched & mask:
                    raise ValueError(f"Row {i}: overlapping edited native fields")
                touched |= mask
                raw = (raw & ~mask) | (payload << bit)
                values[col] = logical
                changes.append(CellChange(i, col, old, logical))
            if raw != original:
                out[offset + at:offset + at + schema.size] = raw.to_bytes(schema.size, "little")
            expected.append(values)
        if next(reader, None) is not None:
            raise ValueError("CSV attempts to add native rows")
    except csv.Error as exc:
        raise ValueError(f"Malformed CSV: {exc}") from exc
    if not changes:
        return source, ()
    pack_into("<I", out, offset + schema.end,
              crc(out[offset + schema.start + 40:offset + schema.end]))
    result = bytes(out)
    final_db, _, final_schema = _open(result, member, table)
    if free_chain(final_db, final_schema, table) != chain:
        raise ValueError("Native free-list changed during CSV import")
    if read(result, member, table).rows != tuple(expected):
        raise ValueError("Readback mismatch: edit may overlap an unedited field")
    return result, tuple(changes)
