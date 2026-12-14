from pathlib import Path
import struct, hashlib
root = Path(__file__).resolve().parent
source = root.parents[2] / "Madden NFL 2005/Saves/Saved/TestGame.exh"
data = bytearray(source.read_bytes())
if hashlib.sha256(data).hexdigest() != "7956e77e36e0cb73778ffb80ba7ab0442b7917cd598cb06e0e34e579911b6ee6":
    raise ValueError("Only the inspected TestGame.exh is supported")

def crc(block):
    v = 0xffffffff
    for byte in block:
        v ^= byte << 24
        for _ in range(8):
            v = ((v << 1) ^ (0x04c11db7 if v >> 31 else 0)) & 0xffffffff
    return v

def verify(b):
    starts = [316 + struct.unpack_from("<I", b, 28+i*8)[0] for i in range(36)]
    def check(a, end):
        if crc(b[a:end]) != struct.unpack_from("<I", b, end)[0]:
            raise ValueError(f"CRC mismatch at {end}")
    check(0,20)
    check(24,312)
    for a,end in zip(starts,starts[1:]+[len(b)]):
        check(a,a+32)
        check(a+36,end-4)

verify(data)

def layout(b):
    tables = {name:316+offset for name,offset in struct.iter_unpack("<4sI",b[24:312])}
    header=tables[b"GINF"]
    start=header+36
    row=start+16*b[header+24]
    end=tables[b"IGAM"]-4
    fields={name:(offset,width) for _,offset,name,width in struct.iter_unpack("<II4sI",b[start:row])}
    if end-row!=40 or fields[b"GTIM"]!=(64,32) or fields[b"GQTR"]!=(300,4):
        raise ValueError("Unexpected layout")
    return start,row,end,fields

start,row,end,fields=layout(data)
record=int.from_bytes(data[row:end],"little")
for key,old,new in [(b"GTIM",300,5),(b"GQTR",1,4)]:
    shift,width=fields[key]
    mask=(1<<width)-1
    if (record>>shift)&mask !=old:
        raise ValueError(key)
    record ^= (old^new)<<shift
data[row:end]=record.to_bytes(end-row,"little")
struct.pack_into("<I",data,end,crc(data[start:end]))

def check(b):
    verify(b)
    original=source.read_bytes()
    if layout(b)!=layout(original) or [i for i,(x,y) in enumerate(zip(original,b)) if x!=y and i<end]!=[0x1904,0x1905,0x1921] or original[end+4:]!=b[end+4:]:
        raise ValueError("Unexpected changes")
    if struct.unpack_from("<I",b,0x1904)[0]!=5 or b[0x1921]>>4!=4 or b[0x190e:0x1910]!=bytes(2):
        raise ValueError("Wrong game state")
check(data)
out=root/"Local"/"OTQ4v2.exh"
out.parent.mkdir(exist_ok=True)
if out.exists() and out.read_bytes() == data:
    print('Verified existing OTQ4v2.exh')
    raise SystemExit(0)
with out.open("xb") as f:
    f.write(data)
check(out.read_bytes())
