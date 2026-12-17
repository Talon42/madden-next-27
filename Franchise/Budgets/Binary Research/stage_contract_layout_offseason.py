"""Stage an offseason layout test with the ordinary monetary field widths."""
import argparse
import json
from pathlib import Path
from struct import pack_into

from stage_contract_layout_trial import change_stride, sha
from stage_wide_bonus import modify
from build_roster import member, records, unpack
from db_reader import crc, need

BASE = "6d9fa7920489e9a62aac1f6a389be71e59f4656bda777e1f0056af4ab96cf04d"
TEMPLATE = "3a9ee1ca7fe989f7e453b92de59f8578d1b0d0476c61ca039d51e7c9efdaf5cb"
RESTORE = {
    "FAPL": {"PSBO", "PDRP"},
    "RFPL": {"PSBO", "PDRP"},
    "SIOF": {"PSBO", "SIOR"},
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("archive", "checkpoint", "out"):
        p.add_argument(n, type=Path)
    a = p.parse_args()
    source, archive = a.checkpoint.read_bytes(), a.archive.read_bytes()
    need(sha(source) == BASE and sha(archive) == TEMPLATE, "Unexpected source or trial archive")
    target = unpack(member(archive, 3))
    normalized = bytearray(modify(source, False))
    baseline = unpack(normalized)
    for name, expected in RESTORE.items():
        t = baseline[name]
        start = t.start + 40
        need(t.used == 0 and t.end == start + len(t.fields)*16, "Offer table is not empty: "+name)
        stock = target[name]
        need(t.fields.keys() == stock.fields.keys(), "Unexpected offer fields: "+name)
        need({k for k in t.fields if t.fields[k] != stock.fields[k]} == expected, "Unexpected layout changes: "+name)
        for at in range(start, t.end, 16):
            k = bytes(normalized[at+8:at+12]).decode("ascii")
            if k in expected:
                _, bit, width = stock.fields[k]
                pack_into("<I", normalized, at+4, bit)
                pack_into("<I", normalized, at+12, width)
        pack_into("<I", normalized, t.end, crc(normalized[start:t.end]))
    result = change_stride(bytes(normalized), True)
    ts, rs = unpack(source), unpack(result)
    need(ts.keys() == rs.keys(), "Tables changed")
    for name in ts:
        before, after = ts[name], rs[name]
        need((before.used, before.cap) == (after.used, after.cap), "Row counts changed: "+name)
        if name in {"PLAY", "FAPL", "RFPL", "SIOF", "PSTA"}:
            need((after.size, after.fields) == (target[name].size, target[name].fields),
                 "Not using installed layout: "+name)
            need(records(source, name) == records(result, name), "Decoded value changed: "+name)
        else:
            need(source[before.start+4:before.end+4] == result[after.start+4:after.end+4],
                 "Unrelated table changed: "+name)
    a.out.mkdir(parents=True, exist_ok=False)
    path = a.out/"LayoutOffseason.fra"
    path.write_bytes(result)
    need(path.read_bytes() == result, "Disk readback mismatch")
    receipt = {"checkpoint": BASE, "matching_archive": TEMPLATE, path.name: sha(result)}
    (a.out/"offseason-receipt.json").write_text(json.dumps(receipt, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
