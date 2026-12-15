"""Disposable Patch 6 StreamedData fixture for the shifted Super Bowl week."""
from hashlib import sha256
from pathlib import Path
from struct import pack_into

from native_probe import crc, directory, need, read_table
from schedule_canary import adjust

SOURCE = "d6eecc2db3f63626d51679e0e91d4df9c9bccbb159932262e9a964222b3f02ae"


def extended_week_curve(db):
    need(sha256(db).hexdigest() == SOURCE, "Unrecognized StreamedData.db")
    dend, old = directory(db)
    start, end = next((s, e) for n, s, e in old if n == "OWFW")
    table = read_table(db, start, end)
    rows_start = start + 40 + 16*len(table.fields)
    need((table.cap, table.used, table.size) == (21, 21, 12)
         and end == rows_start+21*table.size, "Unexpected weekly tuning layout")
    rows = list(table.records(db, table.fields))
    need([r["SEWN"] for r in rows] == list(range(21)), "Unexpected week keys")
    # Reuse stock Super Bowl tuning for the shifted Super Bowl only.
    # Keep historical weeks intact; do not extrapolate or disable the refresh.
    record = adjust(db[end-table.size:end], table, {"SEWN": 21})
    d = len(record)
    out = bytearray(db[:end] + record + db[end:])
    pack_into("<HH", out, start+20, 22, 22)
    pack_into("<I", out, start+36, crc(out[start+4:start+36]))
    pack_into("<I", out, end+d, crc(out[start+40:end+d]))
    for idx, (_, pos, _) in enumerate(old):
        if pos >= end:
            pack_into("<I", out, 28+idx*8, pos+d-dend)
    pack_into("<I", out, dend, crc(out[24:dend]))
    pack_into("<I", out, 8, len(out))
    pack_into("<I", out, 20, crc(out[:20]))
    for (n,s,e),(n2,s2,e2) in zip(old,directory(out)[1],strict=True):
        need(n==n2,"Table order changed")
        result = read_table(out,s2,e2)
        if n=="OWFW":
            need((result.cap,result.used)==(22,22), "Invalid output count")
            need(list(result.records(out,result.fields))==rows+[dict(rows[-1],SEWN=21)],
                 "Wrong weekly tuning rows")
        else:
            skip=4 if s in (dend,end) else 0
            need(db[s+skip:e]==out[s2+skip:e2], f"Unrelated table changed: {n}")
    return bytes(out)


if __name__ == "__main__":
    path=Path(r"F:\Madden 05\_FranchiseScheduleScratch\data0\StreamedData.db")
    output=Path(__file__).with_name("Local")/"StreamedData-week21-canary.db"
    value=extended_week_curve(path.read_bytes())
    with output.open("xb") as file:
        file.write(value)
    print(sha256(value).hexdigest())
