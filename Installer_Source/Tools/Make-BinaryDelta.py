#!/usr/bin/env python3
"""Encode a Madden manifest binaryDelta from exact original and modified files."""
import argparse
import mmap
import os
from pathlib import Path
import struct
import tempfile

MAGIC = b"M05DLTA1"
BLOCK = 64
MAX_OUTPUT = 8 * 1024**3
MAX_RUNS = 1_000_000


def mapping(stream):
    return mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) if os.fstat(stream.fileno()).st_size else b""


def common(a, b, x, y):
    """Return the common forward length; compare big unchanged spans cheaply."""
    end = min(len(a)-x, len(b)-y)
    lo = 0
    while lo < end:
        size = min(1024*1024, end-lo)
        if a[x+lo:x+lo+size] == b[y+lo:y+lo+size]:
            lo += size
            continue
        hi = lo + size
        while hi-lo > 1:
            m = (hi+lo)//2
            if a[x+lo:x+m] == b[y+lo:y+m]:
                lo = m
            else:
                hi = m
        break
    return lo


def encode(a, b, out):
    if len(b) > MAX_OUTPUT:
        raise ValueError("Modified file exceeds the 8 GiB output bound")
    # Bound the anchor table even for especially large files. Identical
    # offsets are tried separately; relocation used by archive rebuilds is
    # found by scanning the output for any occurrence of an original anchor.
    stride = max(BLOCK, (len(a)+524287)//524288)
    index = {}
    for i in range(0, len(a)-BLOCK+1, stride):
        key = a[i:i+BLOCK]
        hits = index.setdefault(key, [])
        if len(hits) < 8:
            hits.append(i)

    out.write(struct.pack("<8sQI", MAGIC, len(b), 0))
    runs = 0

    def literal(start, end):
        nonlocal runs
        if end <= start:
            return
        out.write(struct.pack("<BQ", 1, end-start))
        while start < end:
            stop = min(start+1024*1024, end)
            out.write(b[start:stop])
            start = stop
        runs += 1

    p = pending = 0
    hint = 0
    while p < len(b):
        best = (0, 0)
        key = b[p:p+BLOCK] if p+BLOCK <= len(b) else b""
        candidates = list(index.get(key, ()))
        for x in (p, p+hint):
            if (x >= 0 and x+len(key) <= len(a) and x not in candidates
                    and (key and a[x:x+len(key)] == key)):
                candidates.insert(0, x)
        for x in candidates:
            n = common(a, b, x, p)
            if n > best[0]:
                best = n, x
            if n == len(b)-p:
                break
        n, x = best
        if n >= BLOCK:
            literal(pending, p)
            out.write(struct.pack("<BQQ", 0, n, x))
            runs += 1
            hint = x-p
            p += n
            pending = p
        else:
            p += 1
        if runs > MAX_RUNS:
            raise ValueError("Too many delta runs")
    literal(pending, p)
    if runs > MAX_RUNS:
        raise ValueError("Too many delta runs")
    out.seek(16)
    out.write(struct.pack("<I", runs))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("original", "modified", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.output.exists() or args.output.resolve() in (args.original.resolve(), args.modified.resolve()):
        parser.error("Output must be a new file")
    with args.original.open("rb") as before, args.modified.open("rb") as after:
        a, b = mapping(before), mapping(after)
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(dir=args.output.parent, delete=False) as out:
                tmp = Path(out.name)
                encode(a, b, out)
            if args.output.exists():
                raise FileExistsError(args.output)
            os.rename(tmp, args.output)
            tmp = None
        finally:
            if tmp is not None:
                tmp.unlink()
            if isinstance(a, mmap.mmap):
                a.close()
            if isinstance(b, mmap.mmap):
                b.close()


if __name__ == "__main__":
    main()
