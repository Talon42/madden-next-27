"""Controller art adapter, over the pinned approved Controller Config payloads."""
from io import BytesIO
import struct
from pathlib import Path

from PIL import Image

ATLAS="ControllerArtwork/PlayCall-Badges.png"
RECEIVERS="data1/STADATA.dat"
SLOT_NAMES=("A","B","X","Y","LB","RB","View","Menu")
SHEET_CELLS=((32,81),(44,81),(56,81),(68,81),(80,82),(92,83),(104,83),(116,83),(32,93),(44,93))
CATALOG_BASELINE={
    ATLAS:("addFile","absent","890c8a418b694473dabdb81a1b2c58879bbbc001ab4dc2ec65833de510ed7aed"),
    RECEIVERS:("binaryDelta","7ca1962d5561f1fd3d98b367da8c633b3e6ca615a6d5ee07828d5e417a073fcb",
               "60ffb3e8b75baa4b28223dee4d077d7b3bc18d717153f43969a015a90adac0c0"),
}
BANK="939da473cd4d8b6646a8f81cf1c3a057ac90106e0a4d44c2f8ceebb94fb7ce80"


def receiver_bank(data,api,pinned=True):
    chunks={};p=0
    while p+8<=len(data):
        tag,n=struct.unpack_from("<4sI",data,p)
        api.need(8<=n<=len(data)-p and tag not in chunks,"Invalid controller TERF")
        chunks[tag]=p;p+=n
    api.need(p==len(data) and set(chunks)=={b"TERF",b"DIR1",b"COMP",b"DATA"},"Unexpected controller archive format")
    i=153
    off,n=struct.unpack_from("<II",data,chunks[b"DIR1"]+8+i*8)
    codec,expanded=struct.unpack_from("<II",data,chunks[b"COMP"]+8+i*8)
    at=chunks[b"DATA"]+off
    api.need(codec==0 and n==expanded==57004 and at+n<=len(data),"Unapproved receiver bank")
    raw=data[at:at+n]
    api.need(not pinned or api.digest(raw)==BANK,"Unexpected approved PASSICON bank")
    pages,pals,labels=struct.unpack_from("<III",raw,24)
    pixels=[]
    for j in range(13):
        w,h,kind,n,off=struct.unpack_from("<HHIII",raw,pages+16*j)
        label=raw[labels+16*j:labels+16*j+16].split(b"\0",1)[0]
        api.need((w,h,kind,n,label)==(64,64,9,4096,f"PASSICON{j}".encode()),"Unknown receiver slot")
        pixels.append(off)
    palettes=[]
    for j in range(3):
        kind,depth,n,off=struct.unpack_from("<HHII",raw,pals+12*j)
        api.need((kind,depth,n)==(1,32,1024),"Unknown receiver palette")
        palettes.append(off)
    return at,raw,pixels,palettes


def sprite(raw,slot,palette):
    img=Image.frombytes("P",(64,64),raw[slot:slot+4096])
    img.putpalette(raw[palette:palette+1024],"RGBA")
    return img.convert("RGBA")


def rebuild_receivers(approved,edits,api,pinned=True):
    at,raw,slots,palettes=receiver_bank(approved,api,pinned)
    used={0}
    for i,off in enumerate(slots):
        if i not in edits:
            used.update(raw[off:off+4096])
    free=[i for i in range(1,256) if i not in used]
    api.need(free,"No palette space left by protected receiver sprites")
    montage=Image.new("RGBA",(64,64*len(edits)))
    for j,i in enumerate(edits):
        montage.paste(edits[i],(0,j*64))
    pixels=api.canonical(montage)
    colors={p for p in pixels if p[3]}
    reduced=len(colors)>len(free)
    if reduced:
        q=api.pixel_data(montage.quantize(colors=len(free),method=Image.Quantize.FASTOCTREE).convert("RGBA"))
        pixels=tuple((v if v[3] else (v[0],v[1],v[2],1)) if src[3] else (0,0,0,0)
                     for src,v in zip(pixels,q,strict=True))
        colors={p for p in pixels if p[3]}
    api.need(len(colors)<=len(free),"Receiver art exceeds the available shared palette")
    lut=dict(zip(sorted(colors),free))
    new=bytearray(raw)
    for j,i in enumerate(edits):
        off=slots[i]
        new[off:off+4096]=bytes(lut[p] if p[3] else 0 for p in pixels[j*4096:(j+1)*4096])
    for offset in palettes:
        for rgba,index in lut.items():
            new[offset+4*index:offset+4*index+4]=bytes(rgba)
    result=bytes(new)
    changed_spans=[(slots[i],slots[i]+4096) for i in edits]
    changed_spans.extend((offset+4*j,offset+4*j+4) for offset in palettes for j in lut.values())
    api.need(all(a==b or any(lo<=i<hi for lo,hi in changed_spans)
                 for i,(a,b) in enumerate(zip(raw,result,strict=True))),"Unrelated controller bytes changed")
    for palette in palettes:
        for i in range(len(slots)):
            if i in edits:
                j=list(edits).index(i)
                api.need(api.canonical(sprite(result,slots[i],palette))==pixels[j*4096:(j+1)*4096],
                         "Receiver failed decoded readback")
            else:
                api.need(sprite(result,slots[i],palette).tobytes()==sprite(raw,slots[i],palette).tobytes(),
                         "Unselected PASSICON sprite changed")
    return approved[:at]+result+approved[at+len(raw):],reduced


def validate_sheet(im,api):
    api.need(im.size==(512,512),"PlayCall-Badges.png must stay 512x512")
    alpha=im.getchannel("A")
    for y in range(512):
        for x in range(512):
            if alpha.getpixel((x,y)):
                api.need(any(cx*4<=x<(cx+12)*4 and cy*4<=y<(cy+12)*4 for cx,cy in SHEET_CELLS),
                         f"Play Call artwork outside the ten native badge cells: {x},{y}")


def prepare(folder,props,fingerprints,rows,observed,root,api,prior_folder=None,prior_receipt=None,reset=False):
    import committed_art
    storage=api.stock_dir(root,"controller-artwork")
    prior_receipt=prior_receipt or {'schema':2,'packs':{}}
    if not storage.exists() and not observed and 'controller-artwork' not in prior_receipt['packs']:
        return None
    approved={
        ATLAS:api.read(api.safe(storage,"ApprovedPlayCall.png")),
        RECEIVERS:api.read(api.safe(storage,"ApprovedSTADATA.dat")),
    }
    stock={ATLAS:None,RECEIVERS:api.read(api.safe(storage,"StockSTADATA.dat"))}
    for target,(_,before,approved_hash) in CATALOG_BASELINE.items():
        api.need(api.digest(approved[target])==approved_hash,f"Controller baseline changed: {target}")
        api.need(stock[target] is None or api.digest(stock[target])==before,f"Patch 6 baseline changed: {target}")
    before,ledger,old=committed_art.previous_pack('controller-artwork',stock,props,rows,prior_folder,prior_receipt,api)
    if reset:before,ledger,observed={},{},{}
    current={**approved,**before}
    at0,raw0,slots0,palettes0=receiver_bank(approved[RECEIVERS],api)
    at,bank,slots,palettes=receiver_bank(current[RECEIVERS],api,pinned=False)
    api.need((at,slots,palettes)==(at0,slots0,palettes0) and current[RECEIVERS][:at]==approved[RECEIVERS][:at] and current[RECEIVERS][at+len(bank):]==approved[RECEIVERS][at+len(bank):], 'Committed controller archive structure changed')
    archives=dict(before); notes=[]; edits={}; labels={}
    for name,src in sorted(observed.items()):
        row=rows[name]
        target=row["archive"]
        rel=api.input_label(root,src)
        png=api.read(src);h=api.digest(png)
        if ledger.get(name,{}).get('sha256')==h:continue
        ledger[name]={'sha256':h,'source':rel}
        with Image.open(BytesIO(png)) as im:
            api.need(im.format=="PNG" and im.size==(row["width"],row["height"]) and not getattr(im,"is_animated",False),
                     f"Wrong dimensions or format: {rel}")
            im=im.convert("RGBA")
        if target==ATLAS:
            with Image.open(BytesIO(current[target])) as baseline:
                if api.canonical(im)==api.canonical(baseline.convert("RGBA")):
                    continue
            validate_sheet(im,api)
            archives[target]=png
            notes.append((target,"PNG",rel,False))
        else:
            i=row["sprite"]
            api.need(target==RECEIVERS and 0<=i<len(SLOT_NAMES) and name==f"receiver-{SLOT_NAMES[i].lower()}.png",
                     f"Unrecognized controller texture: {name}")
            if api.canonical(im)!=api.canonical(sprite(bank,slots[i],palettes[0])):
                edits[i]=im;labels[i]=rel
    if edits:
        archives[RECEIVERS],reduced=rebuild_receivers(current[RECEIVERS],edits,api,pinned=False)
        notes.extend((RECEIVERS,f"153/PASSICON{i}",rel,reduced) for i,rel in labels.items())
    archives={a:data for a,data in archives.items() if data!=approved[a]}
    return {"name":props["name"],"inputs":fingerprints,"stock":stock,"install_stock":approved,
            "archives":archives,"notes":notes,"textures":ledger,"old":old,"prior_folder":prior_folder}
