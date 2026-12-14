
"""Create a local A/B font archive; stock except verified controller and Play Call members."""
from pathlib import Path
import hashlib, json, struct, sys

stock, approved, out = map(Path, sys.argv[1:])
a, b = stock.read_bytes(), approved.read_bytes()
sha = lambda d: hashlib.sha256(d).hexdigest()
assert sha(a) == "c3bacdb9d26e1686c496c256421f4d7241a7703d2c4aa7338ea3d293b09e03be"
assert sha(b) == "818f95bbf47461d2702caaf6998d7df5eee43219b78c0f4f596d74e9a2d18ec5"
assert a[:4] == b[:4] == b"TERF"
assert a[0x180:0x184] == b[0x180:0x184] == b"DATA"
keep = {11,12}
def members(src):
    assert struct.unpack_from("<H",src,14)[0] == 19
    assert struct.unpack_from("<I",src,0x184)[0] == len(src)-0x180
    result=[]
    ceiling=8
    for i in range(19):
        off,n = struct.unpack_from("<II",src,0xc8+i*8)
        assert off >= ceiling and (off % 64) == 0 and off+n <= len(src)-0x180
        f = src[0x180+off:0x180+off+n]
        assert f[:4] == b"FNTS"
        result.append(f)
        ceiling=off+n
    return result
x,y=members(a),members(b)
first=struct.unpack_from("<I",a,0xc8)[0]
dst=bytearray(a[:0x180+first])
for i in range(19):
    raw=y[i] if i in keep else x[i]
    struct.pack_into("<II",dst,0xc8+i*8,len(dst)-0x180,len(raw))
    dst+=raw
    dst+=bytes((-len(raw))%64)
struct.pack_into("<I",dst,0x184,len(dst)-0x180)
z=members(dst)
assert all(z[i]==(y[i] if i in keep else x[i]) for i in range(19))
out.mkdir()
(out/"UIS_LIB_FONTS.dat").write_bytes(dst)
(out/"receipt.json").write_text(json.dumps({"approved":sha(b),"stock":sha(a),"candidate":sha(dst),"modified atlas indexes":sorted(keep)},indent=2)+"\n",encoding="utf8")
print(sha(dst))
