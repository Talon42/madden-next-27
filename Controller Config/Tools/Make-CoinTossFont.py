from pathlib import Path
from struct import unpack_from,pack_into,pack
from hashlib import sha256
import sys
source,output=map(Path,sys.argv[1:])
raw=source.read_bytes()
assert sha256(raw).hexdigest()=="29193dac84af734452777be716565c8cf960863b4fbe4d7088e5b6949472f2b2"
assert raw[:4]==b"TERF" and raw[0x180:0x184]==b"DATA" and unpack_from("<H",raw,14)[0]==19
def get(b):
    return [b[0x180+o:0x180+o+n] for o,n in (unpack_from("<II",b,0xc8+i*8) for i in range(19))]
original=get(raw)
changed=[]
def with_aliases(index,f):
    if index != 15: return f
    assert f[:4]==b"FNTS" and unpack_from("<I",f,20)[0]==32
    nr=unpack_from("<H",f,10)[0]
    k,t=unpack_from("<II",f,24)
    stop=32+nr*12
    assert stop<=t and t%16==0
    old={unpack_from("<H",f,j)[0]:f[j:j+12] for j in range(32,stop,12)}
    assert len(old)==nr and list(old)==sorted(old)
    aliases={0xa1:ord("A")}
    extra={code:pack("<H",code)+old[letter][2:] for code,letter in aliases.items() if code not in old and letter in old}
    if not extra: return f
    new={**old,**extra}
    buf=bytearray(f[:32])
    run=b"".join(new[i] for i in sorted(new))
    pad=f[stop:t]
    body=run+pad+b"\0"*((-len(run+pad))%16)
    move=32+len(body)-t
    assert move>=0 and move%16==0
    pack_into("<I",buf,4,unpack_from("<I",f,4)[0]+move)
    pack_into("<H",buf,10,len(new))
    pack_into("<II",buf,24,k+move if k else 0,t+move)
    out=bytes(buf)+body+f[t:]
    assert out[t+move:]==f[t:]
    assert all(new[x]==old[x] for x in old)
    changed.append(index)
    return out
candidate=[with_aliases(i,f) for i,f in enumerate(original)]
assert candidate[11]==original[11] and candidate[12]==original[12]
first=unpack_from("<I",raw,0xc8)[0]
out=bytearray(raw[:0x180+first])
for i,f in enumerate(candidate):
    pack_into("<II",out,0xc8+8*i,len(out)-0x180,len(f))
    out+=f
    out+=bytes((-len(out))%64)
pack_into("<I",out,0x184,len(out)-0x180)
assert get(out)==candidate
with output.open("xb") as fd:fd.write(out)
print("Coin Toss alias; changed font metadata:",changed,"SHA256:",sha256(out).hexdigest())
