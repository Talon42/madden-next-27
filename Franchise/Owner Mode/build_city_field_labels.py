"""Stage only the Owner Mode field labels in the verified Patch 6 scene archive."""
import argparse, hashlib, runpy, struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
load = runpy.run_path(str(HERE.parent / "Edit Player" / "Implementation" / "verify-menu-routes.py"))
member = load["member"]
SCENES = {19:(45,46),21:(35,36),22:(53,54),28:(67,68)}

def chunks(data):
    out = {}
    pos = 0
    while pos + 8 <= len(data):
        tag, size = struct.unpack_from("<4sI", data, pos)
        if tag in out or not 8 <= size <= len(data)-pos:
            raise ValueError("Unexpected TERF layout")
        out[tag] = pos
        pos += size
    if pos != len(data) or b"DATA" not in out:
        raise ValueError("Incomplete TERF")
    return out

def replace_members(data, replacements, align):
    loc = chunks(data)
    start = loc[b"DATA"]
    if start + struct.unpack_from("<I",data,start+4)[0] != len(data):
        raise ValueError("DATA must be the final chunk")
    out = bytearray(data)
    for index, raw in replacements.items():
        out.extend(bytes((-len(out)) % align))
        struct.pack_into("<II",out,loc[b"DIR1"]+8+index*8,len(out)-start,len(raw))
        if b"COMP" in loc:
            struct.pack_into("<II",out,loc[b"COMP"]+8+index*8,0,len(raw))
        out.extend(raw)
    out.extend(bytes((-len(out)) % align))
    struct.pack_into("<I",out,start+4,len(out)-start)
    count = struct.unpack_from("<H",data,14)[0]
    for idx, raw in replacements.items():
        if member(out,idx) != raw:
            raise ValueError("Archive read-back failed")
    for idx in set(range(count)) - replacements.keys():
        directory = loc[b"DIR1"] + 8 + 8*idx
        off,n = struct.unpack_from("<II",data,directory)
        if data[directory:directory+8] != out[directory:directory+8] or data[start+off:start+off+n] != out[start+off:start+off+n]:
            raise ValueError("Unrelated member changed")
    return out

def scene(data, indexes, city_info=False):
    table = struct.unpack_from("<I",data,12)[0]
    out = bytearray(data)
    labels = list(zip(indexes, (b"Growth %:", b"Population:"), (b"Free Agent Interest:", b"Metro Size:"), strict=True))
    if city_info:
        labels.append((48,b"City:",b"Metro Area:"))
    for idx, old, new in labels:
        item = table + 12*idx
        typ,n,at = struct.unpack_from("<III",data,item)
        if typ != 1 or data[at:at+n] != old or data[at+n] != 0:
            raise ValueError("Unexpected label record")
        out.extend(bytes((-len(out)) % 4))
        struct.pack_into("<III",out,item,typ,len(new),len(out))
        out.extend(new + b"\0")
        if load["get_label"](out,idx) != new.decode():
            raise ValueError("Label read-back failed")
    return out

def build(data):
    if hashlib.sha256(data).hexdigest() != load["ARCHIVE"]:
        raise ValueError("Unsupported UI archive; no files changed")
    group = member(data,22)
    changed = replace_members(group,{i:scene(member(group,i),ind,city_info=i==19) for i,ind in SCENES.items()},4)
    return replace_members(data,{22:changed},2048)

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("original",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    candidate=build(args.original.read_bytes())
    with args.output.open("xb") as f:
        f.write(candidate)
    print(f"Verified four Owner Mode scenes: {hashlib.sha256(candidate).hexdigest()}")
