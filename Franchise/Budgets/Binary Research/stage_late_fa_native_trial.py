"""Prepare an empty-offer late-money fixture to test native submission."""
import argparse
import json
from pathlib import Path
from struct import pack_into

from stage_late_fa_trial import CAP, SPEC, mask, sha, widen_db
from build_roster import member, records, unpack
from db_reader import crc, need

FIXTURE = "1d55b154e77add6f717792434e60f0e6866ebd2ce412beb2fab2fa0242623fd7"
TRIAL = "0102d3492d7a1fd1c344d14d8cad7985893dd698953c21a23e6238fd1b0b59c5"
CEILING = 760_000_000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for n in ("template", "source", "out"):
        parser.add_argument(n, type=Path)
    a = parser.parse_args()
    archive, before = a.template.read_bytes(), a.source.read_bytes()
    need((sha(archive), sha(before)) == (TRIAL, FIXTURE), "Unverified trial inputs")
    wide = widen_db(before, seed=False)
    template, tables = unpack(member(archive, 3)), unpack(wide)
    for k in SPEC:
        need((tables[k].size, tables[k].fields) == (template[k].size, template[k].fields),
             "Mismatched schema: " + k)
    need(all(tables[k].used == 0 for k in ("FAPL", "PSTA", "SIOF")), "Not an empty-offer checkpoint")
    player, = [x for x in records(wide, "PLAY") if x["PGID"] == 1774]
    need(player["TGID"] == 1009 and player["PTSA"] == 0, "Jones is not an unsigned free agent")
    t = tables["SLRI"]
    row = t.start + 40 + 16*len(t.fields)
    need(t.used == t.cap == 1 and t.end == row + t.size, "Unexpected league rules extent")
    raw = int.from_bytes(wide[row:t.end], "little")
    changes = {"SCAD": CAP, "SMAD": CEILING}
    for key, value in changes.items():
        kind, bit, width = t.fields[key]
        need((kind, width) == (3, 32), "Unexpected cap or offer field")
        raw = (raw & ~mask(bit, width)) | (value << bit)
    out = bytearray(wide)
    out[row:t.end] = raw.to_bytes(t.size, "little")
    pack_into("<I", out, t.end, crc(out[t.start+40:t.end]))
    need(records(out, "SLRI") == [records(before, "SLRI")[0] | changes], "Unexpected rules change")
    need(out[:row] == wide[:row] and out[t.end+4:] == wide[t.end+4:], "Unexpected table change")
    a.out.mkdir(parents=True, exist_ok=False)
    dest = a.out / "LateFANative.fra"
    dest.write_bytes(out)
    need(dest.read_bytes() == out, "Disk readback mismatch")
    receipt = {"matching_archive":TRIAL,"source":FIXTURE,dest.name:sha(out),**changes}
    (a.out/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(receipt,indent=2))


if __name__ == "__main__":
    main()
