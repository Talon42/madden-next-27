"""Verified local indexed portrait archive editor. No game/installer writes."""
from __future__ import annotations
import argparse
import hashlib
import json
import struct
from pathlib import Path
import runpy
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
STOCK_SHA = "ae77063616a92c9020e8314e86a1d98f388197609fe26cee12a0a218e2e7bd41"
ORIGINAL_COUNT = 1916 # physical raw slots 0..1915
FIRST_APPENDED_LOGICAL = 1916
FIRST_APPENDED_RAW = FIRST_APPENDED_LOGICAL + 1
LOGICAL_MAX = 8191

def raw_slot(logical):
    require(0 <= logical <= LOGICAL_MAX,"Logical PSXP outside 13-bit range")
    return logical + 1
ART = REPO / "Artwork" / "Roster" / "Portraits"
WORK = REPO / "Rosters" / "Portraits"
UNPACK = runpy.run_path(str(REPO/"Franchise/Edit Player/Tools/verify-menu-routes.py"))["UNPACK"]

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def sha(data):
    return hashlib.sha256(data).hexdigest()

@dataclass(frozen=True)
class Member:
    payload: bytes
    codec: int
    decoded_size: int
    pad: bytes
    def decoded(self):
        data = self.payload if self.codec == 0 else UNPACK(self.payload, self.decoded_size)
        require(len(data) == self.decoded_size, "Decoded size mismatch")
        return data

def parse(data):
    require(len(data) >= 40 and len(data) < 2**32, "Archive length")
    magic, hlen = struct.unpack_from("<4sI", data)
    require(magic == b"TERF" and hlen == 16, "Unsupported TERF header")
    count = struct.unpack_from("<H", data, 14)[0]
    require(1 <= count <= LOGICAL_MAX+2, "Portrait ID count out of range")
    dirlen = 8 + 8 * count
    diroff = hlen
    compoff = diroff + dirlen
    dataoff = compoff + dirlen
    require(struct.unpack_from("<4sI", data, diroff) == (b"DIR1", dirlen), "Bad DIR1")
    require(struct.unpack_from("<4sI", data, compoff) == (b"COMP", dirlen), "Bad COMP")
    require(struct.unpack_from("<4sI", data, dataoff) == (b"DATA", len(data)-dataoff), "Bad DATA")
    directory = [struct.unpack_from("<II",data,diroff+8+8*i) for i in range(count)]
    require(directory[0][0] == 8, "Unsupported leading padding")
    members = []
    for i,(off,size) in enumerate(directory):
        codec, decoded_size = struct.unpack_from("<II",data,compoff+8+8*i)
        end = directory[i+1][0] if i+1<count else len(data)-dataoff
        require(off >= 8 and off % 4 == 0 and off+size <= end and end <= len(data)-dataoff,
                f"Invalid member {i}")
        require(codec in (0,5) and 0 < decoded_size <= 2**24 and (codec!=0 or size==decoded_size),
                f"Unsupported compression {i}")
        members.append(Member(data[dataoff+off:dataoff+off+size], codec, decoded_size,
                              data[dataoff+off+size:dataoff+end]))
    return data[:16], members

def assemble(header, members):
    require(len(members) <= LOGICAL_MAX+2 and len(header)==16, "Portrait ID capacity exceeded")
    out_header = bytearray(header)
    struct.pack_into("<H",out_header,14,len(members))
    dirs, comps, data = bytearray(),bytearray(),bytearray()
    for m in members:
        off=8+len(data)
        require(off % 4 == 0 and off<2**32,"Member alignment")
        dirs.extend(struct.pack("<II",off,len(m.payload)))
        comps.extend(struct.pack("<II",m.codec,m.decoded_size))
        data.extend(m.payload);data.extend(m.pad)
    chunk=lambda tag,payload: struct.pack("<4sI",tag,8+len(payload))+payload
    result=bytes(out_header)+chunk(b"DIR1",dirs)+chunk(b"COMP",comps)+chunk(b"DATA",data)
    require(len(result)<2**32,"Archive exceeds native size field")
    return result

def layout(blob):
    require(blob[:4]==b"MMAP" and len(blob)>=64,"Invalid MMAP")
    size, ih, ph, fh = struct.unpack_from("<IIII",blob,20)
    w,h,kind,n,off=struct.unpack_from("<HHIII",blob,ih)
    pk,depth,pn,po=struct.unpack_from("<HHII",blob,ph)
    require(ih==40 and off==64 and kind==9 and pk==1 and depth in (33,34)
            and 0<w<=256 and 0<h<=256 and n==w*h and ph==off+n and pn==1024
            and po==ph+32 and fh==po+pn and size==fh+16 and len(blob)==size+12,
            "Unexpected portrait MMAP layout")
    return w,h,off,n,ph,po,fh

def pixels(blob):
    w,h,off,n,ph,po,fh=layout(blob)
    im=Image.frombytes("P",(w,h),blob[off:off+n])
    im.putpalette(blob[po:po+1024],"RGBA")
    return im.convert("RGBA")

def indexed(im):
    """Quantize RGB/alpha jointly, reserving no-alpha and full-alpha exactly."""
    im=im.convert("RGBA")
    vals=list(im.getdata())
    opaque=[i for i,p in enumerate(vals) if p[3]==255]
    partial=[i for i,p in enumerate(vals) if 0<p[3]<255]
    require(opaque or partial,"A completely transparent replacement is forbidden")
    color_sets=[set(vals[i] for i in group) for group in (opaque,partial)]
    budgets=[255,0] if not partial else ([0,255] if not opaque else [191,64])
    if opaque and partial:
        if len(color_sets[0])<budgets[0]:
            budgets[1]+=budgets[0]-len(color_sets[0]);budgets[0]=len(color_sets[0])
        if len(color_sets[1])<budgets[1]:
            budgets[0]+=budgets[1]-len(color_sets[1]);budgets[1]=len(color_sets[1])
    reduced=[(0,0,0,0)]*len(vals)
    for group,colors,budget in zip((opaque,partial),color_sets,budgets):
        if not group:continue
        if len(colors)<=budget:
            for i in group:reduced[i]=vals[i]
        else:
            sample=Image.new("RGBA",(len(group),1))
            sample.putdata([vals[i] for i in group])
            q=sample.quantize(colors=budget,method=Image.Quantize.FASTOCTREE,
                              dither=Image.Dither.NONE).convert("RGBA")
            for i,c in zip(group,q.getdata()):
                a=255 if vals[i][3]==255 else max(1,min(254,c[3]))
                reduced[i]=c[:3]+(a,)
    colors=[(0,0,0,0),*sorted({p for p in reduced if p[3]})]
    require(len(colors)<=256,"Palette capacity exceeded")
    lut={p:i for i,p in enumerate(colors)}
    palette=bytes(c for p in colors for c in p).ljust(1024,b"\0")
    return bytes(lut[p] for p in reduced),palette,reduced

def encode(template, image):
    old_w,old_h,off,n,ph,po,fh=layout(template)
    require(image.size in ((192,192),(256,256)),"Use exact 192x192 or 256x256 RGBA")
    w,h=image.size
    idx,pal,expected=indexed(image)
    new_ph=off+w*h;new_po=new_ph+32;new_fh=new_po+1024
    head=bytearray(template[:64])
    struct.pack_into("<IIII",head,20,new_fh+16,40,new_ph,new_fh)
    struct.pack_into("<HHIII",head,40,w,h,9,w*h,64)
    palette_descriptor=bytearray(template[ph:po])
    struct.pack_into("<I",palette_descriptor,8,new_po)
    blob=bytes(head)+idx+bytes(palette_descriptor)+pal+template[fh:]
    out=list(pixels(blob).getdata())
    require(out==expected,"Palette pixel roundtrip mismatch")
    orig=list(image.convert("RGBA").getdata())
    require(all((a[3]==0)==(b[3]==0) and (a[3]==255)==(b[3]==255) for a,b in zip(orig,out)),
            "Transparency class changed")
    return blob

def _worker_low_priority():
    if os.name=="nt":
        import ctypes
        k=ctypes.windll.kernel32
        k.SetPriorityClass(k.GetCurrentProcess(),0x00004000) # below-normal priority

def _encode_job(item):
    i,source,im=item
    if isinstance(im,Path):
        with Image.open(im) as srcimg:blob=encode(source,srcimg.convert("RGBA"))
    else:
        blob=encode(source,im)
    return i,blob

def edit(stock, replacement, append, workers=1):
    require(1 <= workers <= 4,"Use one to four workers")
    require(sha(stock)==STOCK_SHA,"Unrecognized stock portrait archive")
    head,members=parse(stock)
    require(len(members)==ORIGINAL_COUNT,"Unexpected stock count")
    require(assemble(head,members)==stock,"Stock TERF roundtrip differs")
    require(all(0<i<FIRST_APPENDED_LOGICAL-1 and raw_slot(i)<len(members) for i in replacement),
            "Replacement logical PSXP must map to an existing real raw slot; raw0/1 protected")
    require(sorted(append)==list(range(FIRST_APPENDED_LOGICAL,FIRST_APPENDED_LOGICAL+len(append))),
            "Append logical PSXP IDs must be sequential beginning 1916")
    original=list(members)
    # Native 57038F and record-holder 40DA9B both add one to logical PSXP.
    # Stock raw1 is logical0/no portrait. Preserve raw0 and raw1; raw1916
    # corresponds to unused logical1915, not to the first new logical ID.
    physical_padding=[]
    if append:
        require(len(members)==FIRST_APPENDED_RAW-1,"Unexpected physical append boundary")
        members.append(original[1])
        physical_padding.append(FIRST_APPENDED_RAW-1)
    template=members[raw_slot(1043)].decoded()
    normalized_palette_types=[]
    jobs=[]
    for i,im in sorted({**replacement,**append}.items()):
        slot=raw_slot(i)
        source=original[slot].decoded() if slot<len(original) else template
        # Two stock sentinel-like members use palette type33. For actual new
        # headshots use the overwhelmingly common real-portrait type34 layout.
        ph=struct.unpack_from("<I",source,28)[0]
        if struct.unpack_from("<H",source,ph+2)[0]!=34:
            source=template
            normalized_palette_types.append(i)
        jobs.append((i,source,im))
    def store(results):
        for i,blob in results:
            slot=raw_slot(i)
            new=Member(blob,0,len(blob),b"\0"*((-len(blob))%4))
            if slot<len(original):members[slot]=new
            else:
                require(slot==len(members),f"Unexpected physical append order: {slot}")
                members.append(new)
    if workers==1:
        store(map(_encode_job,jobs))
    else:
        with ProcessPoolExecutor(max_workers=workers,initializer=_worker_low_priority) as pool:
            store(pool.map(_encode_job,jobs,chunksize=4))
    rebuilt=assemble(head,members)
    h2,check=parse(rebuilt)
    require(h2[:14]==head[:14] and len(check)==len(members),"Invalid rebuilt header")
    changed_raw={raw_slot(i) for i in replacement}
    for i,m in enumerate(original):
        if i not in changed_raw:require(check[i]==m,f"Untouched raw slot {i} differs")
    require(check[0]==original[0] and check[1]==original[1],"No-portrait originals changed")
    for slot in physical_padding:require(check[slot]==original[1],"Raw append filler is not exact no-portrait placeholder")
    decision_ids=sorted({**replacement,**append})
    packed_hashes={str(i):sha(check[raw_slot(i)].decoded()) for i in decision_ids}
    require(len(set(packed_hashes.values()))==len(packed_hashes),"Duplicate encoded portraits")
    report={"archive_bytes":len(rebuilt),"packed_member_sha256":packed_hashes,
            "logical_to_raw_offset":1,"logical_to_raw":{str(i):raw_slot(i) for i in decision_ids},
            "id_offset":1,"raw_replacements":sorted(raw_slot(i) for i in replacement),
            "raw_appends":sorted(raw_slot(i) for i in append),"raw_reserved_missing":physical_padding,
            "unreferenced_raw_padding":physical_padding,"original_count":ORIGINAL_COUNT,"output_count":len(check),"parent_sha256":sha(stock),
            "candidate_sha256":sha(rebuilt),"replacements":sorted(replacement),"appends":sorted(append),
            "preserved_members":len(original)-len(replacement),"normalized_palette_types":normalized_palette_types,"new_dimensions":{str(i):list(pixels(check[raw_slot(i)].decoded()).size) for i in sorted({**replacement,**append})}}
    return rebuilt,report

def inside(path, root):
    path=Path(path).resolve()
    require(path.is_relative_to(root.resolve()),f"Path outside allowed directory: {path}")
    return path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stock",required=True,type=Path)
    p.add_argument("--plan",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--report",required=True,type=Path)
    p.add_argument("--workers",type=int,default=1,choices=(1,2,3,4))
    args=p.parse_args()
    plan_file=inside(args.plan,WORK)
    plan_bytes=plan_file.read_bytes()
    plan=json.loads(plan_bytes.decode("utf-8-sig"))
    require(not plan.get("reserved_missing",[]),"Reserved holes require a separate approved placeholder strategy")
    output=inside(args.output,ART);report_path=inside(args.report,WORK)
    require(not output.exists() and not report_path.exists(),"Outputs already exist")
    def images(key):
        rows=plan.get(key,{})
        require(isinstance(rows,dict),"Expected ID:path dictionary")
        result={}
        for k,v in rows.items():
            i=int(k);require(str(i)==k and i not in result,"Invalid ID")
            source=inside(v,ART)
            if "validated" in plan:
                require(k in plan["validated"] and str(source)==str(Path(plan["validated"][k]["png"]).resolve())
                        and sha(source.read_bytes())==plan["validated"][k]["sha256"],
                        f"Validated PNG changed: {k}")
            result[i]=source
        return result
    archive,report=edit(args.stock.read_bytes(),images("replace"),images("append"),workers=args.workers)
    report["plan_sha256"]=sha(plan_bytes)
    report["reserved_missing"]=[]
    output.write_bytes(archive)
    report_path.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(json.dumps(report,indent=2))

if __name__=="__main__":main()
