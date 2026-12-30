"""Controller art adapter, over the pinned approved Controller Config payloads."""
from io import BytesIO
import struct
from pathlib import Path

from PIL import Image

import native_codec5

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


RECEIVER_MEMBER=153
CODEBOOK_ARCHIVE="Borderless Window/Game/data0/UIS_GRP_POPUPS.dat"
CODEBOOK_ARCHIVE_SHA256="6871485e5800dabbf68070a5b813d95deccbcab4615830cb14f0bdc3a3067db9"
CODEBOOK_SHA256="606703602e7cf5efd0530952c1eaa412c3bb5e5cd11b9e12ce52812fc5d91a67"
CODEC5_APPROVAL="_BuildData/Controller PASSICON Codec5 Compatibility.json"
CODEC5_CANDIDATE_SHA256="ec568e9556edb6291e2d680ce72a6fe74f9ce75b1c45823d473d65231966168e"


def codec5_approved(root,api):
    """An explicit native acceptance receipt is required before normal staging."""
    path=api.safe(root,CODEC5_APPROVAL)
    if not path.exists():
        return False
    approval=api.read_json(path)
    api.need(isinstance(approval,dict) and approval.get("schema")==1 and
             approval.get("status")=="approved-native-game-test" and
             approval.get("stockSha256")==CATALOG_BASELINE[RECEIVERS][1] and
             approval.get("legacyApprovedSha256")==CATALOG_BASELINE[RECEIVERS][2] and
             approval.get("candidateSha256")==CODEC5_CANDIDATE_SHA256 and
             isinstance(approval.get("testEvidence"),str) and bool(approval["testEvidence"].strip()),
             "Controller codec-5 approval missing or invalid: native acceptance required")
    return True


def archive_layout(data,api):
    chunks={};p=0
    while p+8<=len(data):
        tag,n=struct.unpack_from("<4sI",data,p)
        api.need(8<=n<=len(data)-p and tag not in chunks,"Invalid controller TERF")
        chunks[tag]=p;p+=n
    api.need(p==len(data) and list(chunks)==[b"TERF",b"DIR1",b"COMP",b"DATA"],"Unexpected controller archive format")
    align,count=struct.unpack_from("<HH",data,12)
    d,c,a=(chunks[tag] for tag in (b"DIR1",b"COMP",b"DATA"))
    api.need(align in (4,128) and d%align==c%align==a%align==0 and count>0 and
             d+8+8*count<=c and c+8+8*count<=a,"Invalid controller archive directory")
    rows=[]
    for i in range(count):
        off,n=struct.unpack_from("<II",data,d+8+i*8)
        codec,expanded=struct.unpack_from("<II",data,c+8+i*8)
        nextoff=struct.unpack_from("<I",data,d+8+(i+1)*8)[0] if i+1<count else len(data)-a
        api.need(8<=off<=off+n<=nextoff<=len(data)-a and off%align==0 and nextoff%align==0 and
                 nextoff-off in ({0,align} if n==0 else {((n+align-1)//align)*align}) and not any(data[a+off+n:a+nextoff]),
                 "Invalid controller member alignment or padding")
        rows.append((a+off,n,codec,expanded,a+nextoff))
    return chunks,align,rows


def receiver_storage(data,api):
    chunks,align,rows=archive_layout(data,api)
    api.need(align==128 and len(rows)==284,"Unexpected STADATA layout")
    at,n,codec,expanded,end=rows[RECEIVER_MEMBER]
    return at,n,codec,expanded,end


def receiver_payload(data,api):
    at,n,codec,expanded,_=receiver_storage(data,api)
    api.need(codec in (0,5) and expanded==57004 and (codec!=0 or n==expanded),"Unapproved receiver bank")
    stored=data[at:at+n]
    # Legacy approved/committed raw storage remains readable for lossless migration.
    raw=stored if codec==0 else native_codec5.decode(stored,expanded,block_limit=native_codec5.MAX_BLOCK_TOKENS).data
    return at,raw


def codebook(api):
    stock=api.read(api.safe(api.REPO,CODEBOOK_ARCHIVE))
    api.need(api.digest(stock)==CODEBOOK_ARCHIVE_SHA256,"Wrong native controller codec-5 codebook archive")
    _,_,rows=archive_layout(stock,api)
    at,n,codec,expanded,_=rows[30]
    api.need(codec==5,"Missing native controller codec-5 codebook")
    source=stock[at:at+n]
    native_codec5.decode(source,expanded)
    book=native_codec5.full_codebook(source)
    api.need(api.digest(bytes(book))==CODEBOOK_SHA256,"Wrong native controller codec-5 codebook")
    return book


def replace_storage(data,stored,codec,expanded,api):
    chunks,align,rows=archive_layout(data,api)
    api.need(align==128 and len(rows)==284,"Unexpected STADATA layout")
    at,n,k,z,end=rows[RECEIVER_MEMBER]
    api.need(codec in (0,5) and expanded==z==57004 and (codec!=0 or len(stored)==expanded),"Wrong replacement bank storage")
    out=bytearray(data[:at]+stored+bytes((-len(stored))%align)+data[end:])
    shift=len(out)-len(data)
    d,c,a=(chunks[tag] for tag in (b"DIR1",b"COMP",b"DATA"))
    for i,(x,size,_,_,_) in enumerate(rows):
        struct.pack_into("<II",out,d+8+i*8,x-a+(shift if i>RECEIVER_MEMBER else 0),len(stored) if i==RECEIVER_MEMBER else size)
    struct.pack_into("<II",out,c+8+RECEIVER_MEMBER*8,codec,expanded)
    struct.pack_into("<I",out,a+4,len(out)-a)
    result=bytes(out)
    new_chunks,new_align,new_rows=archive_layout(result,api)
    api.need(new_chunks==chunks and new_align==align and len(new_rows)==len(rows),"Controller directory changed unexpectedly")
    for i,(old,new) in enumerate(zip(rows,new_rows,strict=True)):
        if i!=RECEIVER_MEMBER:
            api.need(old[1:4]==new[1:4] and data[old[0]:old[4]]==result[new[0]:new[4]],"Unrelated controller member changed")
    return result


def ensure_codec5(data,api,raw=None):
    at,prior=receiver_payload(data,api)
    desired=prior if raw is None else raw
    if raw is None and receiver_storage(data,api)[2]==5:
        return data
    packed=native_codec5.encode(desired,codebook(api))
    result=replace_storage(data,packed,5,len(desired),api)
    api.need(receiver_payload(result,api)[1]==desired,"Receiver codec-5 decoded parity failed")
    return result


def receiver_bank(data,api,pinned=True):
    at,raw=receiver_payload(data,api)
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


def rebuild_receivers(approved,edits,api,pinned=True,native_storage=False):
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
    if native_storage:
        return ensure_codec5(approved,api,result),reduced
    api.need(receiver_storage(approved,api)[2]==0,"Controller codec-5 requires native acceptance")
    return replace_storage(approved,result,0,len(result),api),reduced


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
    native_storage=codec5_approved(root,api)
    api.need(native_storage or receiver_storage(current[RECEIVERS],api)[2]==0,
             "Committed controller codec-5 requires its native acceptance receipt")
    at0,raw0,slots0,palettes0=receiver_bank(approved[RECEIVERS],api)
    at,bank,slots,palettes=receiver_bank(current[RECEIVERS],api,pinned=False)
    stored_at,stored_n,stored_codec,stored_expanded,_=receiver_storage(current[RECEIVERS],api)
    api.need((at,slots,palettes)==(at0,slots0,palettes0) and
             replace_storage(approved[RECEIVERS],current[RECEIVERS][stored_at:stored_at+stored_n],stored_codec,stored_expanded,api)==current[RECEIVERS],
             'Committed controller archive structure changed')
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
        archives[RECEIVERS],reduced=rebuild_receivers(current[RECEIVERS],edits,api,pinned=False,native_storage=native_storage)
        notes.extend((RECEIVERS,f"153/PASSICON{i}",rel,reduced) for i,rel in labels.items())
    # The offline codec-5 candidate is generation-only until explicitly accepted.
    # With no receipt, use the existing legacy raw stage, even on unrelated edits.
    # Once accepted, preserve prior artwork and native codec without loose PNGs.
    if native_storage:
        baseline=ensure_codec5(approved[RECEIVERS],api)
        api.need(api.digest(baseline)==CODEC5_CANDIDATE_SHA256,"Approved controller codec-5 baseline changed")
        archives[RECEIVERS]=ensure_codec5(archives.get(RECEIVERS,current[RECEIVERS]),api)
    archives={a:data for a,data in archives.items() if data!=approved[a]}
    return {"name":props["name"],"inputs":fingerprints,"stock":stock,"install_stock":approved,
            "archives":archives,"notes":notes,"textures":ledger,"old":old,"prior_folder":prior_folder}
