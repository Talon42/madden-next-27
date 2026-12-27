"""Offline coach portrait pack and CSXP-only database candidate.

No game writes, runtime changes, canonical CSV edits, or installer staging.
"""
from pathlib import Path
from io import StringIO, BytesIO
from collections import Counter
import argparse,csv,hashlib,json,struct,sys
from PIL import Image
import portrait_archive as native

REPO=native.REPO
WORK=REPO/"Rosters/Portraits"
ART=REPO/"Artwork/Franchise/Coach Portraits"
DATABASE=REPO/"Database"
STAGE=DATABASE/"Build Data/Staged"
SOURCE=WORK/"Research Inputs/Coach Portrait Source"
STOCK=WORK/"Build Output/Coach Portrait Stock/UIS_LIB_COACH_PORT.dat"
STOCK_SHA="4b64e9b3d3a0af140f62f9a2309a5fba918433f7d6bd8c0ccd8e3df2c721ada8"
STOCK_COUNT=177
FIRST_LOGICAL=176
ROLE={"0":"HC","1":"OC","2":"DC","3":"ST"}
TARGET="data1/UIS_LIB_COACH_PORT.dat"
sys.path.insert(0,str(DATABASE/"Tools"))
import table_codec as codec
from db_reader import archive_layout,directory

def require(ok,message):native.require(ok,message)
def sha(blob):return native.sha(blob)
def load_csv(path):
    with path.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def pinned_file(path,h):
    require(path.is_file() and not path.is_symlink() and sha(path.read_bytes())==h,f"Input pin mismatch: {path}")
    return path.read_bytes()
def write_new(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("xb") as f:f.write(data)
def json_bytes(d):return (json.dumps(d,indent=2,sort_keys=True)+chr(10)).encode("utf-8")
def safe_root(path,parent):
    path=Path(path).resolve();require(path.is_relative_to(parent.resolve()),f"Path outside {parent}: {path}")
    return path

def roster():
    source={(r["team_key"],r["role"]):r for r in load_csv(DATABASE/"Research/Coaches/2026-week1-coaches.csv")}
    templates={r["CCID"]:r for r in load_csv(DATABASE/"TEMPLATES.COCH.csv")}
    stream={r["CCID"]:r for r in load_csv(DATABASE/"STREAM.COCH.csv")}
    rows=[]
    for path in sorted(DATABASE.glob("TEAMS.*.COCH.csv")):
        team=path.name.split(".")[1]
        for r in load_csv(path):
            role=ROLE[r["COPS"]];src=source[(team,role)];ccid=r["CCID"]
            keys=("CCID","CSXP","COPS","TGID","CLNA","CWPL")
            require(all(all(q[k]==r[k] for k in keys) for q in (templates[ccid],stream[ccid])),
                    f"Coach mirrored identity differs: {ccid}")
            require(r["CWPL"]=="0","Active coach unexpectedly uses player-portrait group")
            name=src["name"];status="named" if name else "hold_native_unassigned"
            rows.append(dict(ccid=int(ccid),current_csxp=int(r["CSXP"]),tgid=int(r["TGID"]),
                             team=team,role=role,name=name,display_name=r["CLNA"],status=status))
    require(len(rows)==128 and len({r["ccid"] for r in rows})==128,"Expected exact four coaches per team")
    named=sorted((r for r in rows if r["status"]=="named"),key=lambda r:r["ccid"])
    require(len(named)==127 and Counter(r["role"] for r in named)=={"HC":32,"OC":32,"DC":31,"ST":32},
            "Unexpected named modern staff")
    require(all(int(r["CSXP"])<FIRST_LOGICAL for r in (*templates.values(),*stream.values())),"Append namespace already in use")
    for i,r in enumerate(named,FIRST_LOGICAL):r.update(logical_id=i,raw_slot=i+1)
    return named,[r for r in rows if r["status"]!="named"]

def stock_archive():
    raw=pinned_file(STOCK,STOCK_SHA)
    header,members=native.parse(raw)
    require(len(members)==STOCK_COUNT and native.assemble(header,members)==raw,"Stock coach archive layout changed")
    return raw,header,members

def encode_coach(template,image,size):
    require(image.size==(256,256) and image.mode=="RGBA","Use verified 256x256 RGBA source")
    require(image.getchannel("A").getextrema()[0]==0 and image.getchannel("A").getextrema()[1]==255,
            "Coach must contain transparent and opaque pixels")
    if size==256:return native.encode(template,image)
    require(size==96,"Unsupported coach texture size")
    # Old Madden 08 reports coach-specific 96px limit. Keep a fallback candidate
    # only on request; never change the 256px source artwork.
    im=image.resize((96,96),Image.Resampling.LANCZOS)
    _,_,off,n,ph,po,fh=native.layout(template)
    indices,palette,expected=native.indexed(im)
    w=h=96;new_ph=off+w*h;new_po=new_ph+32;new_fh=new_po+1024
    head=bytearray(template[:64]);struct.pack_into("<IIII",head,20,new_fh+16,40,new_ph,new_fh)
    struct.pack_into("<HHIII",head,40,w,h,9,w*h,64)
    descriptor=bytearray(template[ph:po]);struct.pack_into("<I",descriptor,8,new_po)
    blob=bytes(head)+indices+bytes(descriptor)+palette+template[fh:]
    require(list(native.pixels(blob).getdata())==expected,"Coach palette roundtrip mismatch")
    return blob

def pack(rows,images,stock,header,members,size=256):
    require(set(images).issubset({r["ccid"] for r in rows}),"Source includes unknown coach ID")
    require(images,"Empty coach replacement candidate")
    template=members[2].decoded();require(native.layout(template)[:2]==(96,96),"Coach template geometry changed")
    result=list(members);entries=[]
    for row in rows:
        ccid=row["ccid"];require(row["raw_slot"]==len(result),"Noncontiguous reserved coach slots")
        if ccid not in images:
            result.append(members[1]);continue
        src=images[ccid]
        with Image.open(BytesIO(src)) as im:
            require(im.format=="PNG" and getattr(im,"n_frames",1)==1,"Expected one PNG")
            blob=encode_coach(template,im,size)
        member=native.Member(blob,0,len(blob),bytes((-len(blob))%4))
        result.append(member)
        entries.append({**row,"source_png_sha256":sha(src),"member_sha256":sha(blob),
                        "native_pixels_sha256":sha(native.pixels(blob).tobytes()),"width":size,"height":size})
    archive=native.assemble(header,result);h,check=native.parse(archive)
    require(h[:14]==header[:14] and len(check)==STOCK_COUNT+len(rows) and native.assemble(h,check)==archive,
            "Coach archive roundtrip failed")
    require(check[:STOCK_COUNT]==members,"A stock coach member changed")
    assigned={r["raw_slot"]:r for r in entries}
    for i in range(STOCK_COUNT,len(check)):
        if i not in assigned:require(check[i]==members[1],"Missing coach filler not stock generic")
        else:
            r=assigned[i];d=check[i].decoded()
            require(sha(d)==r["member_sha256"] and native.layout(d)[:2]==(size,size) and
                    sha(native.pixels(d).tobytes())==r["native_pixels_sha256"],"Coach member readback mismatch")
    return archive,entries

def patch_table(blob,member,byid):
    text=codec.export_csv(blob,member,"COCH");reader=csv.DictReader(StringIO(text));rows=list(reader);changes=[]
    for r in rows:
        i=int(r["CCID"])
        if i not in byid:continue
        approved=byid[i]
        require((r["CLNA"],int(r["TGID"]),ROLE[r["COPS"]],int(r["CSXP"]),r["CWPL"])==
                (approved["display_name"],approved["tgid"],approved["role"],approved["current_csxp"],"0"),
                f"Coach identity or portrait mapping changed: {i}")
        r["CSXP"]=str(approved["logical_id"]);changes.append(i)
    out=StringIO(newline="");writer=csv.DictWriter(out,fieldnames=reader.fieldnames,lineterminator=chr(13)+chr(10));writer.writeheader();writer.writerows(rows)
    after,diff=codec.import_csv(blob,member,"COCH",out.getvalue())
    require(len(diff)==len(changes) and all(x.column=="CSXP" for x in diff),"Non-CSXP table edit")
    before_rows=codec.read(blob,member,"COCH").rows;after_rows=codec.read(after,member,"COCH").rows
    require(len(before_rows)==len(after_rows),"Coach table count changed")
    for a,b in zip(before_rows,after_rows):
        expect=dict(a);i=int(a["CCID"])
        if i in byid:expect["CSXP"]=byid[i]["logical_id"]
        require(b==expect,f"Unexpected coach field difference: {i}")
    before_db,_,schema=codec._open(blob,member,"COCH")
    after_db,_,after_schema=codec._open(after,member,"COCH")
    require(schema.fields==after_schema.fields,"COCH schema changed")
    _,locations=directory(before_db);_,after_locations=directory(after_db)
    require(locations==after_locations,"Native table directory changed")
    for name,start,end in locations:
        # Each table starts with its preceding table's payload CRC; compare
        # the actual header/body plus its own trailing CRC, not the prior CRC.
        if name!="COCH":require(before_db[start+4:end+4]==after_db[start+4:end+4],f"Unrelated table body changed: {name}")
    return after,set(changes)

def patch_databases(stage,entries,output):
    receipt=json.loads((stage/"receipt.json").read_text(encoding="utf-8-sig"));byid={r["ccid"]:r for r in entries};meta=json.loads((DATABASE/"_tables.json").read_text())
    results={}
    for file,alias in (("DB_TEMPLATES.dat","TEMPLATES"),("DB_TEAMS.dat","TEAMS"),("StreamedData.db","STREAM")):
        target="data0/"+file;pin=receipt["archives"][target]["resultSha256"]
        original=pinned_file(stage/target,pin);data=original;seen=set();members=[]
        for name,coordinate in sorted(meta["tables"].items()):
            if not name.startswith(alias+".") or not name.endswith(".COCH.csv"):continue
            member=None if alias=="STREAM" else int(coordinate.split(".")[-2])
            data,ids=patch_table(data,member,byid)
            require(not seen&ids,"Duplicate coach mirror within archive")
            seen|=ids
            if ids and member is not None:members.append(member)
        require(seen==set(byid),f"Coach assignment population mismatch: {file}")
        if alias!="STREAM":
            _,before_entries=archive_layout(original);_,after_entries=archive_layout(data)
            require(before_entries==after_entries,"Database archive member layout changed")
            for i,(_,off,n) in enumerate(before_entries):
                if i not in members:require(original[off:off+n]==data[off:off+n],f"Unrelated DB member changed: {file}/{i}")
        write_new(output/target,data)
        results[target]={"before_sha256":sha(original),"after_sha256":sha(data),"changed_csxp":len(seen),"members":members}
    return results

def verified_sources(receipt_path,source,rows,subset=False):
    receipt_path=safe_root(receipt_path,SOURCE)
    raw=receipt_path.read_bytes();receipt=json.loads(raw)
    require(receipt.get("schema")==1 and Path(receipt["output_folder"]).resolve()==source.resolve(),
            "Coach source receipt/output mismatch")
    require(sha((SOURCE/"Coach Roster Identity.csv").read_bytes())==receipt["identity_manifest_sha256"],
            "Coach acquisition roster identity pin changed")
    byid={r["ccid"]:r for r in rows};seen=set();images={};source_hashes=set();pixels_hashes=set()
    require(len(receipt["photos"])==len(rows),"Coach QC receipt omits named identity")
    for r in receipt["photos"]:
        i=int(r["ccid"]);require(i in byid and i not in seen,"Duplicate/unknown QC coach ID")
        seen.add(i);expected=byid[i]
        require((r["name"],r["team"],r["role"],int(r["old_csxp"]))==
                (expected["name"],expected["team"],expected["role"],expected["current_csxp"]),
                f"Coach source identity mismatch: {i}")
        if r["status"]!="accepted":
            require(subset,f"Coach not visually approved: {i}")
            continue
        require(r["filename"]==f"{i}.png" and r["dimensions"]==[256,256],"Coach source filename/size changed")
        png=source/r["filename"];data=pinned_file(png,r["png_sha256"])
        require(r["source_sha256"] not in source_hashes and r["url"].startswith("https://"),"Duplicated/unverified source photo")
        source_hashes.add(r["source_sha256"])
        # The acquisition receipt pins the exact downloaded source file.
        cached=SOURCE/"Download Cache"/r["raw"]
        require(cached.parent==SOURCE/"Download Cache","Invalid coach source cache name")
        pinned_file(cached,r["source_sha256"])
        with Image.open(BytesIO(data)) as im:
            require(im.format=="PNG" and im.mode=="RGBA" and im.size==(256,256),"Unexpected normalized PNG")
            ph=sha(im.tobytes());require(ph not in pixels_hashes,"Duplicate normalized coach pixels")
            pixels_hashes.add(ph)
        images[i]=data
    require(set(images)==byid.keys() or subset,"Incomplete approved coach art")
    return images,sha(raw)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--images",type=Path,required=True,help="Verified normalized PNG folder, files named by CCID")
    parser.add_argument("--receipt",type=Path,required=True,help="Final coach visual QC receipt; exact source and PNG hashes")
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--size",type=int,choices=(96,256),default=256)
    parser.add_argument("--subset",action="store_true",help="Explicit isolated smoke subset; never release")
    args=parser.parse_args()
    source=safe_root(args.images,ART);output=safe_root(args.output,WORK/"Build Output")
    require(not output.exists(),"Choose a new isolated candidate folder")
    native._worker_low_priority()
    rows,held=roster()
    images,qc_sha=verified_sources(args.receipt,source,rows,args.subset)
    stock,header,members=stock_archive()
    archive,entries=pack(rows,images,stock,header,members,args.size)
    output.mkdir(parents=True);write_new(output/TARGET,archive)
    db=patch_databases(STAGE,entries,output)
    report={"status":"isolated native-format candidate; runtime visual test pending","size":args.size,
            "qc_receipt_sha256":qc_sha,"stock_sha256":STOCK_SHA,"archive_sha256":sha(archive),"raw_count":STOCK_COUNT+len(rows),
            "stock_members_preserved":STOCK_COUNT,"assigned":entries,"missing_named":[r for r in rows if r["ccid"] not in images],
            "unassigned_stock":held,"paired_db":db,"stage_receipt_sha256":sha((STAGE/"receipt.json").read_bytes())}
    write_new(output/"Coach Portrait Candidate.json",json_bytes(report))
    print(f"Verified {len(entries)} assigned coach portraits; {STOCK_COUNT} untouched raw members; isolated only.")
if __name__=="__main__":main()
