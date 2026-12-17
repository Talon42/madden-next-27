"""Create the Owner Mode NEXT bundle and a hash-pinned candidate installer catalog."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
from shutil import copytree
from struct import pack, unpack_from
from zlib import crc32

OWNER_ID = "owner-mode-city-ui"
LEGACY_TARGETS = {"OwnerCityFields.poc","OwnerMetroArea.poc","OwnerStadiumTrace.poc","OwnerStateLogos.poc"}
LOGOS_HASH = "a195f9552dd49ecb9440d1a631fab0175d7c1d26b3518f485d43c52e14f394b6"
DISPLAY_HASH = "1d2408a358d4c747511d75c04f1538880e719086e6cef101e82ee21104561bb0"
MAX_BYTES = 4 * 1024 * 1024


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def encode(sections):
    need(0 < len(sections) <= 64, "Invalid section count")
    for k, v in sections.items():
        need(len(k) == 4 and all(48 <= c <= 57 or 65 <= c <= 90 for c in k) and v,
             "Invalid section")
    payload = b"".join(k + pack("<I", len(v)) + v for k, v in sorted(sections.items()))
    need(16+len(payload) <= MAX_BYTES, "Bundle exceeds runtime limit")
    return pack("<4sIII", b"MNXT", 1, len(sections), crc32(payload)) + payload


def decode(blob):
    need(16 <= len(blob) <= MAX_BYTES, "Invalid bundle extent")
    magic, version, count, crc = unpack_from("<4sIII", blob)
    need(magic == b"MNXT" and version == 1 and 0 < count <= 64 and crc32(blob[16:]) == crc,
         "Invalid bundle header")
    at, prior, sections = 16, b"", {}
    for i in range(count):
        need(len(blob)-at >= 8, "Truncated section header")
        key, size = unpack_from("<4sI", blob, at)
        at += 8
        need(prior < key and all(48 <= c <= 57 or 65 <= c <= 90 for c in key)
             and 0 < size <= len(blob)-at, "Duplicate, invalid, or truncated section")
        sections[key] = blob[at:at+size]
        at += size
        prior = key
    need(at == len(blob), "Trailing bundle data")
    return sections


def owner_bundle(logos):
    need(len(logos) >= 8 and logos[:4] == b"OSL2", "Wrong owner logo format")
    count, = unpack_from("<I", logos, 4)
    need(0 < count <= 32 and len(logos) == 8 + 16404*count, "Invalid team strip count")
    for i in range(count):
        at=8+i*16404
        amount, = unpack_from("<I", logos, at+16)
        need(logos[at] and b"\0" in logos[at:at+16] and 1 <= amount <= 4, "Bad logo row")
    out=encode({b"OUIM":logos})
    need(decode(out)=={b"OUIM":logos}, "Bundle readback failed")
    return out


def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def save(p, obj):
    p.write_text(json.dumps(obj,indent=2)+"\n",encoding="utf-8")


def make_catalog(catalog, dll, destination):
    need(not destination.exists(), "Candidate path already exists")
    owner = catalog/"Owner Mode"
    borderless = catalog/"Borderless Window"
    prev = load(owner/"mod.json")
    display = load(borderless/"mod.json")
    need(prev["id"] == OWNER_ID and prev["version"] == "1.0.0", "Unexpected Owner Mode baseline")
    need(display["id"] == "borderless-window" and display["version"] == "1.3.0", "Unexpected display baseline")
    ops = [op for op in prev["operations"] if op["target"] in LEGACY_TARGETS]
    need(len(ops) == len(LEGACY_TARGETS), "Missing or duplicate legacy operations")
    assets = {a["id"]:a for a in prev["assets"]}
    for op in ops:
        a=assets[op["asset"]]
        need(op["type"]=="addFile" and op["expectedSha256"]=="absent" and
             op["resultSha256"]==a["sha256"]==digest((owner/a["path"]).read_bytes()), "Legacy asset pin failed")
    logos = (owner/assets["state-team-logos"]["path"]).read_bytes()
    need(digest(logos)==LOGOS_HASH, "Logo strip drift")
    display_asset, = [a for a in display["assets"] if a["id"] == "display-dll"]
    display_op, = [o for o in display["operations"] if o["target"] == "d3d9.dll"]
    need(display_asset["sha256"]==display_op["resultSha256"]==DISPLAY_HASH==
         digest((borderless/display_asset["path"]).read_bytes()), "Display baseline pin failed")
    payload = owner_bundle(logos)
    native = dll.read_bytes()
    need(native[:2]==b"MZ" and digest(native)!=DISPLAY_HASH, "Expected rebuilt display DLL")
    copytree(catalog,destination)
    owner = destination/"Owner Mode"
    borderless = destination/"Borderless Window"
    to_remove={o["asset"] for o in ops}
    prev["operations"]=[o for o in prev["operations"] if o["asset"] not in to_remove]
    prev["assets"]=[a for a in prev["assets"] if a["id"] not in to_remove]
    for aid in to_remove:
        (owner/assets[aid]["path"]).unlink()
    path="Local/Assets/MaddenMods.NEXT"
    (owner/path).write_bytes(payload)
    prev["assets"].append(dict(id="next-bundle",path=path,sha256=digest(payload)))
    prev["operations"].append(dict(type="addFile",target="MaddenMods.NEXT",asset="next-bundle",
                                   expectedSha256="absent",resultSha256=digest(payload)))
    prev["version"]="1.1.0"
    prev["dependencies"]=[dict(id="borderless-window",version=">=1.4.0 <2.0.0")]
    save(owner/"mod.json",prev)
    display["version"]="1.4.0"
    display_asset["sha256"]=display_op["resultSha256"]=digest(native)
    (borderless/display_asset["path"]).write_bytes(native)
    save(borderless/"mod.json",display)
    for folder in destination.iterdir():
        if not (folder/"mod.json").is_file():
            continue
        md=load(folder/"mod.json")
        for a in md["assets"]:
            need(digest((folder/a["path"]).read_bytes())==a["sha256"],"Catalog asset drift")
        need(not any(op.get("target","").lower().endswith((".installed",".poc")) for op in md["operations"]),
             "Unexpected installed marker still staged")
    print(f"Owner Mode bundle: {len(payload)} bytes, {digest(payload)}")
    print("Display reader: "+digest(native))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("catalog","dll","output"):
        p.add_argument(k,type=Path)
    a=p.parse_args()
    make_catalog(a.catalog,a.dll,a.output)
