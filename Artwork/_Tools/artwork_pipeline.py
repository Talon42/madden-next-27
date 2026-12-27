"""Build registered Artwork packs from editable PNGs into verified game archives."""
from collections import defaultdict
from datetime import datetime
from hashlib import sha256
from io import BytesIO
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import subprocess
import sys
import tempfile

from PIL import Image
import committed_art as committed

ART=Path(__file__).resolve().parents[1]
REPO=ART.parent
BUILD_DATA="_BuildData"
INDEX="TextureIndex.json"
WORKSPACES=f"{BUILD_DATA}/Workspaces.json"
PIC_EXT={".png"}
ID=re.compile(r"[a-z0-9]+(?:[.-][a-z0-9]+)*")
ENGINE="d809321038aefa0e0ceba439475820293f5dc17a5096a52d4f0e5dd4f133cfeb"


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def digest(data):
    return sha256(data).hexdigest()


def plain(path):
    info=path.lstat()
    need(not path.is_symlink() and not (getattr(info,"st_file_attributes",0)&stat.FILE_ATTRIBUTE_REPARSE_POINT),
         f"Linked paths are not supported: {path}")


def safe(root,relative):
    parts=PurePosixPath(relative).parts
    need(parts and all(re.fullmatch(r"[A-Za-z0-9_. -]+",p) and p not in {".",".."} for p in parts)
         and relative=="/".join(parts),f"Invalid relative path: {relative}")
    now=root
    for p in parts:
        now=now/p
        if now.exists() or now.is_symlink():
            plain(now)
    return now


def read(path):
    plain(path)
    need(path.is_file(),f"Expected a regular file: {path}")
    return path.read_bytes()


def read_json(path):
    return json.loads(read(path))


def dump(value):
    return (json.dumps(value,indent=2,sort_keys=True,ensure_ascii=True)+"\n").encode("utf-8")


def artwork_index(root):
    data=read_json(safe(root,INDEX))
    need(data.get("schema") in (1,2) and isinstance(data.get("packs"),dict),
         f"Unsupported artwork index: {INDEX}")
    if data["schema"]==2:
        packs={}
        for mid,ref in data["packs"].items():
            need(set(ref)=={"index"},"Invalid artwork index pointer")
            path=safe(root,ref["index"]); props=read_json(path)
            need(path==safe(root,props["folder"]+"/TextureIndex.json"),"Texture index must be co-located with its pack")
            if "subIndexes" in props:
                adapter=props["adapter"]
                if adapter=="terf-indexed-mmap-hd":
                    need(set(props).issubset({"folder","name","adapter","subIndexes","indexMigration"}),"Invalid shared archive pack index")
                    all_rows=[];pins={}
                    for rel in props.pop("subIndexes"):
                        sub_path=safe(root,rel);sub=read_json(sub_path)
                        need(sub.get("schema")==1 and isinstance(sub.get("textures"),list) and isinstance(sub.get("archiveSha256"),dict),"Invalid shared archive sub-index")
                        for archive,pin in sub["archiveSha256"].items():
                            need(archive not in pins or pins[archive]==pin,"Conflicting shared stock archive pin")
                            pins[archive]=pin
                        all_rows+=sub["textures"]
                    props.update(archiveSha256=pins,textures=all_rows)
                elif adapter=="native-appended":
                    for rel in props.pop("subIndexes"):
                        sub_path=safe(root,rel);sub=read_json(sub_path)
                        need(sub.get("schema")==1 and isinstance(sub.get("textures"),list) and
                             sub_path==safe(root,sub["folder"]+"/TextureIndex.json"),"Invalid shared native artwork sub-index")
                        props["textures"]+=sub["textures"]
                else:raise ValueError("Invalid shared archive adapter")
            packs[mid]=props
        return {"schema":1,"packs":packs}
    return data


def registered(root):
    found={}
    folders=set()
    for mid,props in sorted(artwork_index(root)["packs"].items()):
        need(ID.fullmatch(mid),f"Invalid pack ID: {mid}")
        folder=safe(root,props["folder"])
        canonical=props["folder"].casefold()
        need(canonical not in folders,f"Duplicate artwork pack folder: {folder}")
        folders.add(canonical)
        need(props["adapter"] in {"terf-indexed-mmap","terf-indexed-mmap-hd","controller-atlas","native-portrait","native-appended"},f"Unknown adapter: {props['adapter']}")
        found[mid]=(folder,props)
    return found


def atomic_json(path,value):
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix=".index-",delete=False) as f:
        temporary=Path(f.name)
        f.write(dump(value));f.flush();os.fsync(f.fileno())
    try:os.replace(temporary,path)
    finally:temporary.unlink(missing_ok=True)


def register_export(root,mid,props):
    """Upsert one verified export, retaining all other packs and previously indexed slots."""
    path=safe(root,INDEX)
    data=artwork_index(root) if path.exists() else {"schema":1,"packs":{}}
    previous=data["packs"].get(mid)
    def slot(r):
        return r["archive"].casefold(),r.get("member"),r.get("sprite")
    if previous:
        for key in ("folder","adapter","archiveSha256"):
            need(previous.get(key)==props.get(key),f"Export changed {mid} {key}; review the migration first")
        old={slot(r):r for r in previous["textures"]}
        for r in props["textures"]:
            prior=old.get(slot(r),{})
            for key in ("file","width","height","nativeMemberSha256"):
                need(key not in prior or prior[key]==r.get(key),
                     f"Export changed {mid} {r['file']} {key}; review the migration first")
            old[slot(r)]={**prior,**r}
        props={**previous,**props,"textures":list(old.values())}
    names=[PurePosixPath(r["file"]).name.casefold() for r in props["textures"]]
    need(len(names)==len(set(names)),f"Duplicate export filename for {mid}")
    data["packs"][mid]=props
    before=read_json(path) if path.exists() else None
    if before and before.get("schema")==2:
        idx=safe(root,props["folder"]+"/TextureIndex.json")
        previous_ref=before["packs"].get(mid)
        need(previous_ref is None or previous_ref=={"index":idx.relative_to(root).as_posix()},"Pack index location changed")
        need(previous_ref is not None or not idx.exists(),"Unregistered pack index already exists")
        idx.parent.mkdir(parents=True,exist_ok=True)
        if not idx.exists() or read_json(idx)!=props:
            atomic_json(idx,props)
        if previous_ref is None:
            before["packs"][mid]={"index":idx.relative_to(root).as_posix()}
            atomic_json(path,before)
        return
    if before!=data:
        payload=(json.dumps(data,indent=2,ensure_ascii=False)+chr(10)).encode("utf-8")
        temporary=None
        try:
            with tempfile.NamedTemporaryFile(dir=root,prefix=".index-",delete=False) as f:
                temporary=Path(f.name)
                f.write(payload)
            os.replace(temporary,path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)


def members(data):
    tag,n=struct.unpack_from("<4sI",data,0)
    need(tag==b"TERF" and 16<=n<=len(data)-16,"Not a supported TERF")
    count=struct.unpack_from("<H",data,14)[0]
    tag,span=struct.unpack_from("<4sI",data,n)
    base=n+span
    need(tag==b"DIR1" and 8+8*count<=span and base+8<=len(data),"Unexpected TERF directory")
    tag,span=struct.unpack_from("<4sI",data,base)
    need(tag==b"DATA" and base+span==len(data),"Only raw TERF archives are supported")
    prev=base+8
    entries=[]
    for i in range(count):
        o,nbytes=struct.unpack_from("<II",data,n+8+8*i)
        off=base+o
        need(off>=prev and off+nbytes<=len(data),"Invalid member bounds")
        prev=off+nbytes
        entries.append((off,nbytes))
    return entries


def info(blob):
    need(blob[:4]==b"MMAP" and len(blob)>=64,"Expected indexed MMAP")
    imgs,pals,_=struct.unpack_from("<III",blob,24)
    w,h,k,n,off=struct.unpack_from("<HHIII",blob,imgs)
    pk,depth,pn,po=struct.unpack_from("<HHII",blob,pals)
    need(k==9 and pk==1 and pn==1024 and n==w*h and 0<w<=2048 and 0<h<=2048
         and off+n<=po and po+pn<=len(blob),"Unsupported MMAP layout")
    return w,h,off,n,po


def native_pixels(blob):
    w,h,off,n,po=info(blob)
    im=Image.frombytes("P",(w,h),blob[off:off+n])
    im.putpalette(blob[po:po+1024],"RGBA")
    return im.convert("RGBA")


def pixel_data(im):
    flat=getattr(im,"get_flattened_data",None)
    return flat() if flat is not None else im.getdata()

def canonical(im):
    # Ignore hidden RGB beneath completely transparent pixels.
    return tuple(p if p[3] else (0,0,0,0) for p in pixel_data(im))


def replace(blob,image):
    w,h,off,n,po=info(blob)
    need(image.size==(w,h),"Replacement dimensions do not match the native texture")
    pixels=canonical(image)
    opaque=set(p for p in pixels if p[3])
    reduced=len(opaque)>255
    if reduced:
        quant=tuple(pixel_data(image.quantize(colors=255,method=Image.Quantize.FASTOCTREE,
                                  dither=Image.Dither.NONE).convert("RGBA")))
        pixels=tuple((q if q[3] else (q[0],q[1],q[2],1)) if p[3] else (0,0,0,0)
                     for p,q in zip(pixels,quant,strict=True))
        opaque=set(p for p in pixels if p[3])
    need(len(opaque)<=255,"Could not quantize artwork to the game palette")
    colors=[(0,0,0,0),*sorted(opaque)]
    lut={p:i for i,p in enumerate(colors)}
    out=bytearray(blob)
    out[off:off+n]=bytes(lut[p] for p in pixels)
    out[po:po+1024]=bytes(v for p in colors for v in p).ljust(1024,b"\0")
    need(canonical(native_pixels(out))==pixels,"Rebuilt PNG did not round-trip")
    return bytes(out),reduced


def stock_dir(root,mid):
    return safe(root,f"{BUILD_DATA}/Stock/{mid}")


def workspace_paths(root):
    path=safe(root,WORKSPACES)
    if not path.exists():
        return []
    data=read_json(path)
    need(data.get("schema")==1 and isinstance(data.get("folders"),list),"Invalid local artwork workspace list")
    paths=[Path(p) for p in data["folders"]]
    need(all(p.is_absolute() and p.parent!=p and not p.is_relative_to(root) and not root.is_relative_to(p)
             for p in paths),"External artwork workspace must be a separate absolute folder")
    return paths


def register_workspace(root,folder):
    folder=folder.absolute()
    if folder.is_relative_to(root):
        return
    need(folder.parent!=folder and not root.is_relative_to(folder),
         "Pick a dedicated artwork folder outside the repository")
    for part in (folder,*folder.parents):
        plain(part)
    paths=workspace_paths(root)
    if folder not in paths:
        path=safe(root,WORKSPACES)
        path.parent.mkdir(parents=True,exist_ok=True)
        tmp=None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent,prefix=".workspaces-",delete=False) as f:
                tmp=Path(f.name)
                f.write(dump({"schema":1,"folders":[str(p) for p in (*paths,folder)]}))
            os.replace(tmp,path)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
    print(f"Builds will scan {folder / 'Replacements'}.")


def input_label(root,path):
    return path.relative_to(root).as_posix() if path.is_relative_to(root) else path.as_posix()


def excluded(name):
    lower=name.casefold()
    return lower.startswith(".") or lower in {"_research","_tools","_source","local","build output",BUILD_DATA.casefold(),"original","exportoriginals"} or bool(
        re.fullmatch(r"original \\(\\d+\\)",lower))


def replacement_inputs(root, found, available):
    names=defaultdict(set)
    owners={value[0]:mid for mid,value in found.items()}
    routed=defaultdict(dict)
    scanned=set()
    for mid,(_,lookup) in available.items():
        for filename in lookup:
            names[filename].add(mid)

    def scan(directory,nearest=None):
        if directory in scanned:
            return
        scanned.add(directory)
        plain(directory)
        for sub,folders,files in os.walk(directory,followlinks=False):
            sub=Path(sub)
            folders[:]=[f for f in folders if not excluded(f)]
            for child in folders:
                plain(sub/child)
            for filename in sorted(files):
                src=sub/filename
                if src.suffix.lower() not in PIC_EXT:
                    continue
                plain(src)
                key=filename.casefold()
                matches=names.get(key,())
                label=input_label(root,src)
                need(matches,f"No registered stock texture matches {label}")
                need(nearest in matches or len(matches)==1,
                     f"Ambiguous replacement {label}: {', '.join(sorted(matches))}. Put it in a Replacements folder inside its pack.")
                mid=nearest if nearest in matches else next(iter(matches))
                need(key not in routed[mid],f"Duplicate replacement for {mid}: {routed[mid].get(key)} and {src}")
                routed[mid][key]=src

    for parent,children,_ in os.walk(root,followlinks=False):
        parent=Path(parent)
        children[:]=[name for name in children if not excluded(name)]
        for name in tuple(children):
            directory=parent/name
            plain(directory)
            if name.casefold()=="replacements":
                children.remove(name)
                scan(directory,next((owners[p] for p in directory.parents if p in owners),None))
    for workspace in workspace_paths(root):
        if not workspace.exists():
            continue
        for part in (workspace,*workspace.parents):
            plain(part)
        directory=safe(workspace,"Replacements")
        if directory.exists():
            need(directory.is_dir(),f"Expected an artwork folder: {directory}")
            scan(directory)
    return routed


def assemble(root,reset=None,committed_only=False,include_portraits=True):
    root=root.absolute()
    packs={}
    owners={}
    found=registered(root)
    prior_folder,prior_receipt=committed.locate(root,sys.modules[__name__])
    need(reset is None or reset in found,f'Unknown artwork pack: {reset}')
    need(set(prior_receipt.get('packs',{})).issubset(found),'Committed artwork pack disappeared from TextureIndex')
    available={}
    for mid,(folder,index) in found.items():
        lookup={}
        for row in index["textures"]:
            name=PurePosixPath(row["file"]).name.casefold()
            need(name.endswith(".png") and name not in lookup,f"Ambiguous stock texture filename: {name}")
            lookup[name]=row
        need(lookup,f"{mid}: empty texture index")
        available[mid]=(index,lookup)
    all_inputs=defaultdict(dict) if committed_only else replacement_inputs(root,found,available)
    def report(pack,mid,lookup,observed):
        old=pack.get("old") or {}
        prior=old.get("textures")
        if prior is None:
            prior={Path(name).name.casefold():{"sha256":h} for name,h in old.get("inputs",{}).items() if name!=INDEX}
        pack["report"]={"registered":len(lookup),"incoming":set(observed),
                        "prior":set(prior),"reset":reset==mid,
                        "folder":found[mid][0]/"Replacements",
                        "sources":{next((p for p in path.parents if p.name.casefold()=="replacements"),path.parent)
                                   for path in observed.values()}}
        return pack
    for mid,(folder,props) in found.items():
        fingerprint={INDEX:digest(dump(props))}
        index,lookup=available[mid]
        observed=all_inputs[mid]
        if props["adapter"]=="terf-indexed-mmap-hd":
            import hd_mmap_art
            pack=hd_mmap_art.prepare(root,mid,props,fingerprint,lookup,observed,prior_folder,prior_receipt,reset==mid)
            if pack is not None:
                for a in pack["archives"]:
                    key=a.casefold()
                    need(key not in owners,f"Archive conflict: {mid} and {owners.get(key)} write {a}")
                    owners[key]=mid
                packs[mid]=report(pack,mid,lookup,observed)
            continue
        if props["adapter"]=="native-appended":
            if not include_portraits:continue
            import native_appended_art
            pack=native_appended_art.prepare(mid,props,fingerprint,lookup,observed,prior_folder,prior_receipt,reset==mid)
            if pack is not None:
                for a in pack["archives"]:
                    key=a.casefold()
                    need(key not in owners,f"Archive conflict: {mid} and {owners.get(key)} write {a}")
                    owners[key]=mid
                packs[mid]=report(pack,mid,lookup,observed)
            continue
        if props["adapter"]=="native-portrait":
            if not include_portraits:continue
            import portrait_stage
            pack=portrait_stage.prepare_standard(mid,props,fingerprint,lookup,observed,prior_folder,prior_receipt,reset==mid)
            if pack is not None:
                for a in pack["archives"]:
                    key=a.casefold()
                    need(key not in owners,f"Archive conflict: {mid} and {owners.get(key)} write {a}")
                    owners[key]=mid
                packs[mid]=report(pack,mid,lookup,observed)
            continue
        if props["adapter"]=="controller-atlas":
            import controller_art
            pack=controller_art.prepare(folder,props,fingerprint,lookup,observed,root,sys.modules[__name__],prior_folder,prior_receipt,reset==mid)
            if pack is not None:
                for a in pack["archives"]:
                    key=a.casefold()
                    need(key not in owners,f"Archive conflict: {mid} and {owners.get(key)} write {a}")
                    owners[key]=mid
                packs[mid]=report(pack,mid,lookup,observed)
            continue
        targets={"data0/"+name:pin for name,pin in index["archiveSha256"].items()}
        stock_path=stock_dir(root,mid)
        if not observed and not stock_path.exists() and mid not in prior_receipt.get('packs',{}):
            continue  # source-only checkout without any active artwork
        need(stock_path.is_dir(),f"{mid}: missing verified stock archives in {stock_path}")
        hashes=fingerprint
        stock={}
        directory={}
        staged={}
        for game_path,pin in targets.items():
            need(game_path.startswith("data0/") and game_path.count("/")==1,"Unexpected game archive path")
            baseline=safe(stock_path,PurePosixPath(game_path).name)
            data=read(baseline)
            need(digest(data)==pin,f"Stock archive changed: {game_path}")
            stock[game_path]=data
            directory[game_path]=members(data)
        before,ledger,old=committed.previous_pack(mid,stock,index,lookup,prior_folder,prior_receipt,sys.modules[__name__])
        detected=observed
        if reset==mid:before,ledger,observed={},{},{}
        staged={a:bytearray(data) for a,data in before.items()}
        for a,data in staged.items():need(members(data)==directory[a],'Committed archive directory changed')
        locations=set()
        notes=[]
        for name,src in sorted(observed.items()):
            row=lookup[name]
            relative=input_label(root,src)
            game_path,i=row["archive"],row["member"]
            need(game_path in stock and type(i)==int and 0<=i<len(directory[game_path]),"Unknown texture slot")
            key=game_path.casefold(),i
            need(key not in locations,f"Duplicate texture slot {key}")
            locations.add(key)
            off,n=directory[game_path][i]
            original=stock[game_path][off:off+n]
            need(digest(original)==row["nativeMemberSha256"],f"Wrong native texture slot: {relative}")
            png=read(src)
            source_hash=digest(png)
            if ledger.get(name,{}).get('sha256')==source_hash:continue
            ledger[name]={'sha256':source_hash,'source':relative}
            current=bytes(staged[game_path][off:off+n]) if game_path in staged else original
            with Image.open(BytesIO(png)) as im:
                expected=(row["width"],row["height"])
                need(im.format=="PNG" and im.size==expected and not getattr(im,"is_animated",False),
                     f"{mid}/{relative} must be a still PNG at {expected[0]}x{expected[1]}")
                im=im.convert("RGBA")
            if canonical(im)==canonical(native_pixels(current)):
                continue
            edited,quantized=replace(current,im)
            if edited==current:
                continue
            dest=staged.setdefault(game_path,bytearray(stock[game_path]))
            dest[off:off+n]=edited
            notes.append((game_path,i,relative,quantized))
        staged={a:data for a,data in staged.items() if bytes(data)!=stock[a]}
        for game_path,data in staged.items():
            key=game_path.casefold()
            need(key not in owners,f"Archive conflict: {mid} and {owners.get(key)} write {game_path}")
            owners[key]=mid
            allowed={i for a,i,_,_ in notes if a==game_path}
            need(members(data)==directory[game_path],"Texture archive directory changed")
            for i,(off,n) in enumerate(directory[game_path]):
                if i not in allowed:
                    need(data[off:off+n]==before.get(game_path,stock[game_path])[off:off+n],f"Unrelated member changed: {game_path}/{i}")
        packs[mid]=report({"name":props["name"],"inputs":hashes,"stock":stock,
                    "archives":{a:bytes(v) for a,v in staged.items()},"notes":notes,
                    "textures":ledger,"old":old,"prior_folder":prior_folder},mid,lookup,detected)
    return packs


def summary(packs,root=None):
    print("\nArtwork plan (no game or installer files changed)")
    count=0
    if root is not None:
        for mid,(_,props) in registered(root).items():
            if mid not in packs:
                print(f"  {props['name']} | Artwork/{props['folder']}/Replacements: {len(props['textures']):,} registered; 0 incoming; not staged.")
    for mid,pack in packs.items():
        report=pack["report"];incoming=report["incoming"];prior=report["prior"]
        changed={Path(n).name.casefold() for _,_,n,_ in pack["notes"]}
        replaced=changed&prior;new=changed-prior
        retained=(prior-incoming)&set(pack["textures"]) if not report["reset"] else set()
        unchanged=incoming-changed
        initial=len(pack["textures"]) if "requirements" in pack and not pack.get("old") else 0
        count+=len(changed)
        print(f"  {pack['name']}:")
        print(f"    Folder: {report['folder']}")
        for folder in sorted(report["sources"]-{report["folder"]}):
            print(f"    Additional source: {folder}")
        print(f"    Registered: {report['registered']:,} | Incoming PNGs: {len(incoming):,} | Unchanged pixels: {len(unchanged):,}")
        print(f"    Added edits: {len(new):,} | Overwritten edits: {len(replaced):,} | Retained prior omitted: {len(retained):,}")
        if report["reset"]:
            print("    Explicit reset requested; incoming PNGs ignored.")
        if initial:
            print(f"    Initial verified archive: {initial:,} assigned textures included (baseline plus any incoming edits).")
        old_archives=(pack.get("old") or {}).get("archives",{})
        for target,data in sorted(pack["archives"].items()):
            previous=old_archives.get(target)
            status="NEW PAYLOAD" if previous is None else ("RETAINED" if previous["resultSha256"]==digest(data) else "UPDATED")
            kind="file replacement" if pack["stock"][target] is None else "binary delta"
            print(f"    {status}: {target} ({kind})")
        for target in sorted(set(old_archives)-set(pack["archives"])):
            print(f"    REMOVED STAGED OVERRIDE: {target} (approved baseline restored)")
        if not pack["archives"] and not old_archives:
            print("    No additional payload; existing installer baseline unchanged.")
    print(f"Total changed native texture(s): {count:,}.")
    if any("requirements" in p for p in packs.values()):
        print("Native dependent artwork included. Installer build requires verified compatibility and exact final database/runtime dependencies.")


def stage(root,yes=False,reset=None):
    with committed.transaction(root,sys.modules[__name__]):
        return _stage(root,yes,reset)


def _stage(root,yes=False,reset=None):
    packs=assemble(root,reset)
    summary(packs,root)
    folder,existing=committed.locate(root,sys.modules[__name__])
    if folder and existing.get("schema")==2 and set(existing["packs"])==set(packs) and all(
        existing["packs"][mid]["textures"]==pack["textures"] and
        existing["packs"][mid].get("requirements")==pack.get("requirements") and
        {a:r["resultSha256"] for a,r in existing["packs"][mid]["archives"].items()}=={a:digest(b) for a,b in pack["archives"].items()}
        for mid,pack in packs.items()):
        print("Committed artwork unchanged; no new generation.")
        return
    if not packs and folder is None:
        print("No artwork to commit.")
        return
    if folder and existing.get("schema")==1:
        print("The existing legacy stage will migrate to the committed generation format.")
    if not yes:
        prompt=f"Reset the entire committed {reset} pack to its approved baseline? Type YES: " if reset else "Commit this staging plan (not game or installer)? Type YES: "
        need(input(prompt).strip()=="YES","Cancelled; nothing staged")
    local=safe(root,BUILD_DATA)
    local.mkdir(parents=True,exist_ok=True)
    receipt={"schema":2,"packs":{}}
    with tempfile.TemporaryDirectory(prefix="ArtCommit-",dir=local) as tmp:
        output=Path(tmp)/"new";output.mkdir()
        for mid,pack in packs.items():
            state={"inputs":pack["inputs"],"textures":pack["textures"],"archives":{}}
            if "requirements" in pack:state["requirements"]=pack["requirements"]
            targets={a:digest(b) for a,b in pack["archives"].items()}
            before=pack["old"] or {}
            last=before.get("revision",0)
            state["revision"]=last+int(targets!={a:r["resultSha256"] for a,r in before.get("archives",{}).items()})
            for i,(a,data) in enumerate(sorted(pack["archives"].items())):
                original=pack["stock"][a]
                expected="absent" if original is None else digest(original)
                asset=f"{mid}-{i}.png" if original is None else f"{mid}-{i}.bdelta"
                payload=output/asset
                previous=before.get("archives",{}).get(a)
                if previous and previous["resultSha256"]==targets[a] and previous["expectedSha256"]==expected:
                    payload.write_bytes(read(safe(pack["prior_folder"],previous["asset"])))
                elif original is None:
                    payload.write_bytes(data)
                elif "requirements" in pack and pack["requirements"].get("kind")!="native-appended":
                    import portrait_stage
                    portrait_stage.make_delta(original,data,payload)
                else:
                    oldfile=Path(tmp)/"before.bin";oldfile.write_bytes(original)
                    newfile=Path(tmp)/"after.bin";newfile.write_bytes(data)
                    args=[sys.executable,"-B",str(REPO/"Installer_Source/Tools/Make-BinaryDelta.py"),
                          str(oldfile),str(newfile),str(payload)]
                    subprocess.run(args,check=True)
                raw=read(payload)
                need((raw if original is None else committed.decode(original,raw,sys.modules[__name__]))==data,
                     f"Generated artwork payload failed readback: {a}")
                state["archives"][a]={"asset":asset,"assetSha256":digest(raw),
                                      "expectedSha256":expected,"resultSha256":targets[a]}
            receipt["packs"][mid]=state
        dest=committed.publish(root,output,receipt,sys.modules[__name__])
    print(f"Artwork committed at {dest}. No installer was built.")


def catalog_packages(root,dependencies=None):
    """Return packages only from verified committed content, not omitted loose files."""
    packs=assemble(root)
    if not packs:return {}
    folder,receipt=committed.locate(root,sys.modules[__name__])
    expected_changes=any(p["archives"] for p in packs.values())
    if folder is None:
        need(not expected_changes,"Artwork changes are not staged. Run Artwork/Stage Installer.cmd.")
        return {}
    need(set(receipt["packs"])==set(packs),"Artwork pack list changed. Run Artwork/Stage Installer.cmd.")
    out={}
    for mid,pack in packs.items():
        r=receipt["packs"][mid]
        # Input omission is no-op; newly changed/incoming content must be committed.
        old_ledger=(pack["old"] or {}).get("textures")
        if receipt["schema"]==1:
            old_ledger={Path(p).name.casefold():{"sha256":h,"source":p} for p,h in r["inputs"].items() if p!=INDEX}
        need(old_ledger==pack["textures"] and set(r["archives"])==set(pack["archives"]),
             "Artwork stage is stale. Run Artwork/Stage Installer.cmd.")
        if not r["archives"]:continue
        if "requirements" in pack:
            import portrait_stage
            if pack["requirements"].get("kind")=="native-appended":
                import native_appended_art
                native_appended_art.require_release(root,mid,pack,dependencies)
            else:
                portrait_stage.require_release(pack["requirements"],dependencies,root)
        assets=[];ops=[];payloads={}
        for i,(a,data) in enumerate(sorted(pack["archives"].items())):
            rec=r["archives"][a];original=pack["stock"][a]
            expected="absent" if original is None else digest(original)
            need(rec["expectedSha256"]==expected and rec["resultSha256"]==digest(data),
                 f"Artwork stage archives changed: {a}; commit incoming edits first")
            payload=read(safe(folder,rec["asset"]))
            need(digest(payload)==rec["assetSha256"],f"Artwork payload failed its hash: {a}")
            need((payload if original is None else committed.decode(original,payload,sys.modules[__name__]))==data,
                 "Staged texture differs from source")
            asset=f"art-{i}";ext="png" if original is None else "bdelta"
            name=f"Local/Assets/{asset}.{ext}"
            assets.append(dict(id=asset,path=name,sha256=rec["assetSha256"]))
            payloads[name]=payload
            ops.append(dict(type="addFile" if original is None else "binaryDelta",target=a,asset=asset,
                            expectedSha256=expected,resultSha256=rec["resultSha256"]))
        release_deps=portrait_stage.catalog_dependencies(dependencies) if "requirements" in pack else []
        if registered(root)[mid][1]["adapter"]=="terf-indexed-mmap-hd":
            import hd_mmap_art
            release_deps=hd_mmap_art.release_dependencies(root,pack,dependencies)
        manifest=dict(schemaVersion=1,id=mid,name=pack["name"],category="Standard",
                      version=f"1.0.{r['revision']}",assets=assets,operations=ops,dependencies=release_deps,conflicts=[])
        out[mid]=("Artwork-"+mid,manifest,payloads)
    return out


def export_committed(root,mid,filename,destination):
    """Recover native pixels from the durable committed archive (not original source PNG bytes)."""
    need(mid and filename and destination is not None,"Supply --export-pack, --texture and --export-folder")
    destination=destination.absolute()
    need(destination.resolve().is_relative_to(REPO.parent.resolve()) and not destination.exists(),
         "Choose a new export folder under Madden 05")
    folder,receipt=committed.locate(root,sys.modules[__name__])
    need(folder is not None and receipt.get("schema")==2,"No committed artwork generation")
    packs=assemble(root,committed_only=True)
    props=registered(root)[mid][1];pack=packs[mid]
    matches=[r for r in props["textures"] if PurePosixPath(r["file"]).name.casefold()==filename.casefold()]
    need(len(matches)==1,"Unknown or ambiguous texture filename")
    row=matches[0];target=row["archive"]
    data=pack["archives"].get(target,pack.get("install_stock",pack["stock"])[target])
    if props["adapter"]=="controller-atlas":
        import controller_art as ctrl
        if target==ctrl.ATLAS:image=Image.open(BytesIO(data)).convert("RGBA")
        else:
            _,bank,slots,palettes=ctrl.receiver_bank(data,sys.modules[__name__],pinned=False)
            image=ctrl.sprite(bank,slots[row["sprite"]],palettes[0])
    elif props["adapter"]=="native-appended":
        import native_appended_art
        _,blob=native_appended_art.member(data,row)
        image=native_pixels(blob)
    elif props["adapter"]=="native-portrait":
        import portrait_stage
        from portrait_archive import pixels
        _,native=portrait_stage.rp.parse(data)
        image=pixels(native[row["member"]].decoded())
    else:
        off,n=members(data)[row["member"]];image=native_pixels(data[off:off+n])
    destination.mkdir(parents=True)
    out=destination/PurePosixPath(row["file"]).name
    with out.open("xb") as stream:image.save(stream,format="PNG")
    return out


def closed():
    if os.name=="nt":
        args=["powershell.exe","-NoProfile","-NonInteractive","-Command",
              "if(Get-Process -Name mainapp,MaddenNext27 -ErrorAction SilentlyContinue){exit 3}else{exit 0}"]
        need(subprocess.run(args,check=False).returncode==0,"Close Madden before importing artwork")


def game_valid(game,root):
    plain(game)
    need(game.is_dir() and not game.is_relative_to(root.parent),"Choose a test installation outside the repository")
    need(digest(read(safe(game,"mainapp.exe")))==ENGINE,"Unsupported game executable")


def test_import(root,game,yes=False):
    closed()
    game=game.absolute()
    game_valid(game,root)
    packs=assemble(root,include_portraits=False)
    summary(packs)
    if "portrait-artwork" in registered(root):
        print("Portraits are not applied by Test Import. Use the dedicated ReplacePortraits.cmd with a verified compatible game.")
    local=safe(root,BUILD_DATA)
    key=digest(str(game).casefold().encode())[:16]
    receipt=safe(local,f"TestImports/{key}.json")
    prior=read_json(receipt).get("archives",{}) if receipt.exists() else {}
    candidates={}
    active={}
    for pack in packs.values():
        for a,stock in pack.get("install_stock",pack["stock"]).items():
            if a in pack["archives"] or a in prior:
                need(a not in candidates,f"Multiple artwork imports would write {a}")
                new=pack["archives"].get(a,stock)
                candidates[a]=(stock,new)
                if new!=stock:
                    active[a]=digest(new)
    original={}
    updates={}
    for a,(stock,new) in candidates.items():
        before=read(safe(game,a))
        need(digest(before) in {digest(stock),digest(new),prior.get(a)},f"Unrecognized game archive: {a}")
        if before!=new:
            original[a]=before;updates[a]=new
    if not updates:
        print("Artwork already matches; nothing written.")
        return
    print("Game archives to replace:",", ".join(updates))
    if not yes:
        need(input("Back up and replace these files? Type YES: ").strip()=="YES","Cancelled; nothing written")
    closed()
    receipt.parent.mkdir(parents=True,exist_ok=True)
    backup=safe(local,"Backup/"+datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f"))
    backup.mkdir(parents=True)
    ready={};done=[]
    try:
        for a,b in updates.items():
            dest=safe(game,a)
            copy=safe(backup,a);copy.parent.mkdir(parents=True,exist_ok=True)
            copy.write_bytes(original[a])
            with tempfile.NamedTemporaryFile(dir=dest.parent,prefix=".art-",delete=False) as temp:
                ready[a]=Path(temp.name);temp.write(b)
        closed()
        for a,b in original.items():need(read(safe(game,a))==b,f"{a} changed during preview")
        for a,temp in ready.items():
            os.replace(temp,safe(game,a));done.append(a)
            need(read(safe(game,a))==updates[a],f"Readback failed: {a}")
        state=backup/"import-receipt.json"
        contents=dump({"game":str(game),"archives":active,"backup":str(backup)})
        state.write_bytes(contents)
        with tempfile.NamedTemporaryFile(dir=receipt.parent,prefix=".receipt-",delete=False) as temp:
            mark=Path(temp.name);temp.write(contents)
        try:os.replace(mark,receipt)
        finally:mark.unlink(missing_ok=True)
    except Exception:
        for a in reversed(done):
            dest=safe(game,a)
            with tempfile.NamedTemporaryFile(dir=dest.parent,prefix=".restore-art-",delete=False) as temp:
                restore=Path(temp.name);temp.write(original[a])
            os.replace(restore,dest)
        raise
    finally:
        for temp in ready.values():temp.unlink(missing_ok=True)
    print(f"Artwork imported. Original archives: {backup}. Saves were not touched.")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root",type=Path,default=ART)
    cli.add_argument("mode",choices=("check","stage","test-import","rollback","export-committed"))
    cli.add_argument("--game",type=Path)
    cli.add_argument("--yes",action="store_true")
    cli.add_argument("--reset-pack",help="Explicitly reset one entire committed pack to approved baseline")
    cli.add_argument("--portraits-test",action="store_true",help="Use separate test-only committed portrait stage; never official catalog")
    cli.add_argument("--portrait-incoming",type=Path,help="Optional separate incoming logical portrait PNG folder")
    cli.add_argument("--export-pack")
    cli.add_argument("--texture")
    cli.add_argument("--export-folder",type=Path)
    a=cli.parse_args()
    try:
        if a.portraits_test:
            import portrait_stage
            target=safe(a.root,BUILD_DATA+"/Portrait Test Stage")
            need(a.mode in ("stage","rollback","export-committed"),"Unsupported portrait test command")
            need(a.reset_pack in (None,portrait_stage.PACK),"Invalid portrait test reset pack")
            if a.mode=="rollback":
                need(a.yes or input("Restore previous committed portrait test generation? Type YES: ").strip()=="YES","Cancelled")
                print(committed.rollback(target,sys.modules[__name__]))
            elif a.mode=="export-committed":print(portrait_stage.export_one(target,a.texture,a.export_folder))
            else:portrait_stage.stage(target,a.portrait_incoming or portrait_stage.rp.IMAGES,a.yes,bool(a.reset_pack))
            return
        need(a.portrait_incoming is None,"--portrait-incoming requires --portraits-test")
        if a.mode=="check":summary(assemble(a.root),a.root)
        elif a.mode=="stage":stage(a.root,a.yes,a.reset_pack)
        elif a.mode=="export-committed":print(export_committed(a.root,a.export_pack,a.texture,a.export_folder))
        elif a.mode=="rollback":
            need(a.yes or input("Restore previous committed artwork generation? Type YES: ").strip()=="YES","Cancelled")
            print("Restored committed artwork:",committed.rollback(a.root,sys.modules[__name__]))
        else:
            need(a.game is not None,"Supply the selected test installation with --game")
            test_import(a.root,a.game,a.yes)
    except (OSError,ValueError,subprocess.SubprocessError,EOFError,struct.error) as e:
        cli.exit(1,f"Artwork stopped: {e}\n")


if __name__=="__main__":
    main()
