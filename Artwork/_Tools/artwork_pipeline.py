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
    need(data.get("schema")==1 and isinstance(data.get("packs"),dict),
         f"Unsupported artwork index: {INDEX}")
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
        need(props["adapter"] in {"terf-indexed-mmap","controller-atlas"},f"Unknown adapter: {props['adapter']}")
        found[mid]=(folder,props)
    return found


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
    return lower.startswith(".") or lower in {"_research","_tools","_source","local",BUILD_DATA.casefold(),"original","exportoriginals"} or bool(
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


def assemble(root):
    root=root.absolute()
    packs={}
    owners={}
    found=registered(root)
    available={}
    for mid,(folder,index) in found.items():
        lookup={}
        for row in index["textures"]:
            name=PurePosixPath(row["file"]).name.casefold()
            need(name.endswith(".png") and name not in lookup,f"Ambiguous stock texture filename: {name}")
            lookup[name]=row
        need(lookup,f"{mid}: empty texture index")
        available[mid]=(index,lookup)
    all_inputs=replacement_inputs(root,found,available)
    for mid,(folder,props) in found.items():
        fingerprint={INDEX:digest(dump(props))}
        index,lookup=available[mid]
        observed=all_inputs[mid]
        if props["adapter"]=="controller-atlas":
            import controller_art
            pack=controller_art.prepare(folder,props,fingerprint,lookup,observed,root,sys.modules[__name__])
            if pack is not None:
                for a in pack["archives"]:
                    key=a.casefold()
                    need(key not in owners,f"Archive conflict: {mid} and {owners.get(key)} write {a}")
                    owners[key]=mid
                packs[mid]=pack
            continue
        targets={"data0/"+name:pin for name,pin in index["archiveSha256"].items()}
        stock_path=stock_dir(root,mid)
        if not observed and not stock_path.exists():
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
            hashes[relative]=digest(png)
            with Image.open(BytesIO(png)) as im:
                expected=(row["width"],row["height"])
                need(im.format=="PNG" and im.size==expected and not getattr(im,"is_animated",False),
                     f"{mid}/{relative} must be a still PNG at {expected[0]}x{expected[1]}")
                im=im.convert("RGBA")
            if canonical(im)==canonical(native_pixels(original)):
                continue
            edited,quantized=replace(original,im)
            if edited==original:
                continue
            dest=staged.setdefault(game_path,bytearray(stock[game_path]))
            dest[off:off+n]=edited
            notes.append((game_path,i,relative,quantized))
        for game_path,data in staged.items():
            key=game_path.casefold()
            need(key not in owners,f"Archive conflict: {mid} and {owners.get(key)} write {game_path}")
            owners[key]=mid
            allowed={i for a,i,_,_ in notes if a==game_path}
            need(members(data)==directory[game_path],"Texture archive directory changed")
            for i,(off,n) in enumerate(directory[game_path]):
                if i not in allowed:
                    need(data[off:off+n]==stock[game_path][off:off+n],f"Unrelated member changed: {game_path}/{i}")
        packs[mid]={"name":props["name"],"inputs":hashes,"stock":stock,
                    "archives":{a:bytes(v) for a,v in staged.items()},"notes":notes}
    return packs


def summary(packs):
    count=0
    for mid,pack in packs.items():
        for game_path,i,name,quantized in pack["notes"]:
            print(f"{mid}: {name} -> {game_path}, member {i}"+(" (indexed palette reduced)" if quantized else ""))
            count+=1
    print(f"{count} changed artwork texture(s).")


def stage(root,yes=False):
    packs=assemble(root)
    summary(packs)
    if not yes:
        need(input("Stage this artwork for the installer? Type YES: ").strip()=="YES","Cancelled; nothing staged")
    local=safe(root,BUILD_DATA)
    local.mkdir(parents=True,exist_ok=True)
    target=safe(local,"Staged")
    old=read_json(target/"receipt.json").get("packs",{}) if target.exists() else {}
    receipt={"schema":1,"packs":{}}
    with tempfile.TemporaryDirectory(prefix="ArtStage-",dir=local) as tmp:
        output=Path(tmp)/"new";output.mkdir()
        for mid,pack in packs.items():
            state={"inputs":pack["inputs"],"archives":{}}
            targets={a:digest(b) for a,b in pack["archives"].items()}
            before=old.get(mid,{})
            last=before.get("revision",0)
            state["revision"]=last+int(targets!={a:r["resultSha256"] for a,r in before.get("archives",{}).items()})
            for i,(a,data) in enumerate(sorted(pack["archives"].items())):
                original=pack["stock"][a]
                if original is None:
                    asset=f"{mid}-{i}.png"
                    payload=output/asset
                    payload.write_bytes(data)
                    expected="absent"
                else:
                    asset=f"{mid}-{i}.bdelta"
                    payload=output/asset
                    oldfile=Path(tmp)/"before.bin";oldfile.write_bytes(original)
                    newfile=Path(tmp)/"after.bin";newfile.write_bytes(data)
                    args=[sys.executable,"-B",str(REPO/"Installer_Source/Tools/Make-BinaryDelta.py"),
                          str(oldfile),str(newfile),str(payload)]
                    subprocess.run(args,check=True)
                    expected=digest(original)
                state["archives"][a]={"asset":asset,"assetSha256":digest(read(payload)),
                                      "expectedSha256":expected,"resultSha256":targets[a]}
            receipt["packs"][mid]=state
        (output/"receipt.json").write_bytes(dump(receipt))
        prior=Path(tmp)/"prior"
        if target.exists():
            target.rename(prior)
        try:
            output.rename(target)
        except OSError:
            if prior.exists():prior.rename(target)
            raise
    print(f"Artwork staged at {target}. No installer was built.")


def catalog_packages(root):
    """Return resolved v1 package tuples for the installer catalog composer."""
    packs=assemble(root)
    if not packs:
        return {}
    folder=safe(root,BUILD_DATA+"/Staged")
    receipt_path=folder/"receipt.json"
    expected_changes=any(p["archives"] for p in packs.values())
    if not receipt_path.exists():
        need(not expected_changes,"Artwork changes are not staged. Run Artwork/Stage Installer.cmd.")
        return {}
    receipt=read_json(receipt_path)
    need(receipt["schema"]==1,"Unknown artwork stage receipt")
    need(set(receipt["packs"])==set(packs),"Artwork pack list changed. Run Artwork/Stage Installer.cmd.")
    out={}
    for mid,pack in packs.items():
        r=receipt["packs"][mid]
        need(r["inputs"]==pack["inputs"] and set(r["archives"])==set(pack["archives"]),
             "Artwork stage is stale. Run Artwork/Stage Installer.cmd.")
        if not r["archives"]:
            continue
        assets=[];ops=[];payloads={}
        for i,(a,data) in enumerate(sorted(pack["archives"].items())):
            rec=r["archives"][a]
            original=pack["stock"][a]
            expected="absent" if original is None else digest(original)
            need(rec["expectedSha256"]==expected and rec["resultSha256"]==digest(data),
                 f"Artwork stage archives changed: {a}")
            payload=read(safe(folder,rec["asset"]))
            need(digest(payload)==rec["assetSha256"],f"Artwork payload failed its hash: {a}")
            if original is None:
                need(payload==data,"Staged direct texture differs from source")
            asset=f"art-{i}"
            ext="png" if original is None else "bdelta"
            name=f"Local/Assets/{asset}.{ext}"
            assets.append(dict(id=asset,path=name,sha256=rec["assetSha256"]))
            payloads[name]=payload
            ops.append(dict(type="addFile" if original is None else "binaryDelta",target=a,asset=asset,
                            expectedSha256=expected,resultSha256=rec["resultSha256"]))
        manifest=dict(schemaVersion=1,id=mid,name=pack["name"],category="Standard",
                      version=f"1.0.{r['revision']}",assets=assets,operations=ops,dependencies=[],conflicts=[])
        out[mid]=("Artwork-"+mid,manifest,payloads)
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
    packs=assemble(root)
    summary(packs)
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
    cli.add_argument("mode",choices=("check","stage","test-import"))
    cli.add_argument("--game",type=Path)
    cli.add_argument("--yes",action="store_true")
    a=cli.parse_args()
    try:
        if a.mode=="check":summary(assemble(a.root))
        elif a.mode=="stage":stage(a.root,a.yes)
        else:
            need(a.game is not None,"Supply the selected test installation with --game")
            test_import(a.root,a.game,a.yes)
    except (OSError,ValueError,subprocess.SubprocessError,EOFError,struct.error) as e:
        cli.exit(1,f"Artwork stopped: {e}\n")


if __name__=="__main__":
    main()
