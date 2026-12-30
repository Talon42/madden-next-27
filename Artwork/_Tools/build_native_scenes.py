"""Reproduce the reviewed nine native scene alternatives from the pinned H parent.

Offline only. No live game or runtime load, no stage, and no installed writes.
The caller supplies the exact reviewed checksum-corrected H archive and the
compiled author_native_scenes.cpp (with the normal generated ReadOnlyNames.inc).
The output must be in Artwork/_BuildData. The two append passes and padding
preserve the tested archive byte-for-byte, including opaque pre-existing gaps.
"""
from pathlib import Path
import argparse
import hashlib
import struct
import subprocess
from tempfile import TemporaryDirectory

from native_codec5 import decode, encode, full_codebook, MAX_BLOCK_TOKENS

ROOT = Path(__file__).resolve().parents[2]
BUILD_ROOT = ROOT / "Artwork/_BuildData"
PARENT_PIN = "b386c0f06ba481257e034e1eb07d44734b876b7c1433a05b5f75675908f07438"
FINAL_PIN = "5a0b013e29110748becdd2e7ebaddac7f9a3c68a44545149db48c68cfe94d4c2"
SOURCE_PIN = "8f3c9e864c518d37060a197a058c02ae5bc0770ef1cd288845297bf42b78ad45"
# Mode, original route(s), exact stock decoded identity, authored identity.
STATIC = (
    ("breakdown", ((3,18),(4,10),(7,4)), "fd5a6a92156f0d39a8a9df5bb2b99a35a48dd52abaa9c38448abfaec18cbd282", "576ae3446e579f2200a0fd299c7dd00fa3536df4cc414aabc76aeb3dcb26396f"),
    ("coach-management", ((16,21),(15,25)), "babda10e30ce7689fc49ae3cffd125f40876f28192208a8f89bc7bf7e0fbfa02", "8946c1540ea3d85bb6eed5f50c687b36c5e2d43cc18bcc7c29dedb22b085bdfe"),
    ("fantasy", ((3,30),), "1a0f67b1a9a03ea2ee741b7e2adfcbd1d51397ee111d41df6b05d20c58a7c88a", "b92b2c1276d56b9a2606c86307eea88c26250240fe9b0a3d65fb36b496e3ce84"),
)
DYNAMIC = (
    ("skip", ((16,8),), "56e507e2d3905ee7951b2de7bef31436e730f7b8ef42cd892825577b1e330ad6", "ac9fb2d2f641f6dba370e168078cf271b6b659f7a2e6c9da72fce3a6f64a68ec"),
    ("sign", ((16,14),), "239aab9b8d57226002782af695ec935a0c327d321e0da59cf1b65a84ea3f2283", "bd62075a32418777845d86602d0228d43c45912a48e220fa98ef9a5e93413f77"),
    ("franchise-info", ((7,11),), "69661a0c64c6f520782a5c1a1a1fb55b16fd2b537e656931f3c14afe6f15c840", "f6eedf501cc4f76e38ec2ff88eaf83d129043ce44e773628d5dff9dd26138361"),
)


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def chunks(raw):
    tags, pos = {}, 0
    while pos + 8 <= len(raw):
        tag, size = struct.unpack_from("<4sI", raw, pos)
        require(tag not in tags and 8 <= size <= len(raw) - pos, "Invalid TERF chunk")
        tags[tag] = pos
        pos += size
    require(pos == len(raw) and b"DATA" in tags, "Invalid TERF scope")
    return tags


def count(raw):
    return struct.unpack_from("<H", raw, 14)[0]


def info(raw, i):
    c = chunks(raw)
    require(0 <= i < count(raw), "Member range")
    offset, size = struct.unpack_from("<II", raw, c[b"DIR1"]+8+8*i)
    p = c[b"DATA"]
    codec, decoded = struct.unpack_from("<II",raw,c[b"COMP"]+8+8*i) if b"COMP" in c else (0,size)
    require(offset >= 8 and p + offset + size <= len(raw), "Member extent")
    return p+offset, size, codec, decoded, raw[p+offset:p+offset+size]


def member(raw, i):
    _, size, codec, decoded, blob = info(raw, i)
    require(codec in (0,5), "Unknown storage codec")
    if codec == 0:
        require(decoded == size, "Raw decoded length")
        return blob
    return decode(blob, decoded).data


def splice_top(raw, replacements):
    """Keep physical order, every existing gap, and each offset modulo 2048."""
    c = chunks(raw)
    p = c[b"DATA"]
    require(b"COMP" not in c, "Expected raw outer group archive")
    out, cursor = bytearray(raw[:p+8]), p+8
    active = sorted((info(raw,i)[0],i) for i in range(count(raw)))
    for pos,i in active:
        start,size,codec,decoded,blob = info(raw,i)
        require(pos == start and pos >= cursor, "Overlapping group")
        out.extend(raw[cursor:pos])
        require((len(out)-pos)%2048 == 0, "Outer offset residue")
        selected = replacements.get(i,blob)
        struct.pack_into("<II",out,c[b"DIR1"]+8+8*i,len(out)-p,len(selected))
        out.extend(selected)
        out.extend(bytes((size-len(selected))%2048))
        cursor = pos+size
    out.extend(raw[cursor:])
    struct.pack_into("<I",out,p+4,len(out)-p)
    result = bytes(out)
    for i in range(count(raw)):
        before, after = info(raw,i), info(result,i)
        require((after[0]-before[0])%2048 == 0, "Moved offset residue")
        require(after[4] == replacements.get(i,before[4]), "Group parity")
    return result


def append_scenes(raw, entries):
    """Extend native DIR1/COMP without changing any original member payload."""
    c, n = chunks(raw), count(raw)
    require(list(c) == [b"TERF",b"DIR1",b"COMP",b"DATA"] and c[b"TERF"] == 0 and c[b"DIR1"] == 16
            and c[b"COMP"] == 24+8*n and c[b"DATA"] == 32+16*n, "Unexpected group directory")
    head = bytearray(raw[:16])
    struct.pack_into("<H", head, 14, n+len(entries))
    dr = bytearray(raw[c[b"DIR1"]+8:c[b"COMP"]])
    cp = bytearray(raw[c[b"COMP"]+8:c[b"DATA"]])
    payload = bytearray(raw[c[b"DATA"]:])
    for blob, decoded in entries:
        payload.extend(bytes((-len(payload))%4))
        dr.extend(struct.pack("<II",len(payload),len(blob)))
        cp.extend(struct.pack("<II",5,decoded))
        payload.extend(blob)
    payload.extend(bytes((-len(payload))%4))
    struct.pack_into("<I",payload,4,len(payload))
    def chunk(tag,data):
        return struct.pack("<4sI",tag,8+len(data))+data
    result = bytes(head)+chunk(b"DIR1",dr)+chunk(b"COMP",cp)+bytes(payload)
    require(count(result) == n+len(entries), "New group count")
    require(all(info(raw,i)[1:] == info(result,i)[1:] for i in range(n)), "Original scene parity")
    return result


def build_pass(base, specs, book, author, temp):
    groups, mappings = {}, []
    for mode,routes,stock_pin,authored_pin in specs:
        g,s = routes[0]
        stock = member(member(base,g),s)
        require(sha(stock) == stock_pin, f"{mode} stock identity")
        src, dst = temp/(mode+".stock"), temp/(mode+".authored")
        src.write_bytes(stock)
        subprocess.run([str(author),mode,str(src),str(dst)],check=True)
        raw = dst.read_bytes()
        require(sha(raw) == authored_pin, f"{mode} authoring identity")
        blob = encode(raw,book)
        for g,s in routes:
            group = member(base,g)
            require(sha(member(group,s)) == stock_pin, f"{mode} duplicate stock")
            slot = count(group)+len(groups.setdefault(g,[]))
            groups[g].append((blob,len(raw)))
            mappings.append((g,slot,authored_pin))
    out = splice_top(base,{g:append_scenes(member(base,g),entries) for g,entries in groups.items()})
    return out, mappings


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--author",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a = p.parse_args()
    base,author,out = a.base.resolve(),a.author.resolve(),a.output.resolve()
    require(all(x.is_relative_to(ROOT.parent) for x in (base,author,out)), "Keep work under Madden root")
    require(out.is_relative_to(BUILD_ROOT.resolve()) and out.parent.is_dir() and not out.exists(), "Fresh ignored output path required")
    parent = base.read_bytes()
    require(sha(parent) == PARENT_PIN, "Exact reviewed H parent required")
    require(sha((ROOT/"Franchise/Edit Player/Build Output/ReadOnlyNames.inc").read_bytes()) == SOURCE_PIN, "Generated name-layout pin mismatch")
    require(splice_top(parent,{}) == parent, "No-op top archive changed")
    book = full_codebook(info(member(parent,16),25)[4])
    with TemporaryDirectory(prefix="native-scene-",dir=out.parent) as work:
        intermediate, first = build_pass(parent,STATIC,book,author,Path(work))
        candidate, second = build_pass(intermediate,DYNAMIC,book,author,Path(work))
    for g,s,pin in first+second:
        row = info(member(candidate,g),s)
        require(row[2] == 5 and sha(decode(row[4],row[3],block_limit=MAX_BLOCK_TOKENS).data) == pin, "Strict alternate readback")
    for g in range(count(parent)):
        old,new = member(parent,g),member(candidate,g)
        require(all(info(old,i)[1:] == info(new,i)[1:] for i in range(count(old))), "Original scene changed")
    require(sha(candidate) == FINAL_PIN, "Reviewed final archive identity mismatch")
    with out.open("xb") as f:
        f.write(candidate)
    print(f"Reproduced {len(candidate)} bytes; SHA256 {sha(candidate)}; all nine alternatives and originals verified")


if __name__ == "__main__":
    main()
