"""User-facing replacement-only portrait workflow. No ID, DB or runtime edits."""
from __future__ import annotations
import argparse, csv, datetime, hashlib, io, json, os, re, struct, subprocess, tempfile
from pathlib import Path
from PIL import Image
from portrait_archive import Member, assemble, encode, layout, parse, raw_slot, require, sha

ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT/"Rosters/Portraits"
ART=ROOT/"Artwork/Roster/Portraits"
IMAGES=ART/"Replacements"
REFERENCE=WORK/"Build Output/Face Framing Final Candidate/UIS_LIB_PLAYER_PORT.dat"
REFERENCE_SHA="dc3743a18e82333d1bb9a94122f3833f5017889c4827d82f98208811bfa21581"
REGISTRY=WORK/"Complete Portrait Matches Historical Safe.csv"
REGISTRY_SHA="63aad3dba5b463bb40aaefa0970bc27e51a5841346d4ffbb4d45a74d15059ccb"
PLAN_SHA="9eb22145ce1f1e978d7e2804d817fbdfa1ead58e94eee84a6d2e1a17bc73121b"
BACKUPS=WORK/"Build Output/Replacement Backups"
POLICY=WORK/"Replacement Runtime Compatibility.json"
SUCCESSOR_POLICY=ROOT/"Artwork/_BuildData/Portrait Successor Compatibility.json"
DEFAULT=Path(r"F:\Madden 05\MaddenNext27")
ASSET=Path("data0/UIS_LIB_PLAYER_PORT.dat")
DATABASES={"data0/DB_TEMPLATES.dat":"9d0835c2b645f4d206ec7a2867915429e9093f7172b908afd2cc9491f07ba5be",
           "data0/DB_TEAMS.dat":"ce21e6c59bb6d9525e04684f2a179761c9c216da244e27a3e47f063cd3949bed"}
COUNT=2655
MASKED_SHA="e2ba0b41fbfadca465e5001c6399fa7f1757fd5d30407dcbcebcd2f227001753"
ARCHIVE_SIZE=161610876

def file_hash(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

def ids():
    require(file_hash(REGISTRY)==REGISTRY_SHA,"Roster mapping changed; refresh this tool's verified registry first.")
    with REGISTRY.open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    result={int(r["portrait_id"]):r["name"] for r in rows if r["status"]=="matched"}
    require(len(result)==2381 and min(result)>0 and max(result)<COUNT-1 and 1915 not in result,
            "Unexpected roster mapping")
    return result

def approved_runtime(runtime):
    """Old exact native proof plus explicitly approved exact successor, if present."""
    if SUCCESSOR_POLICY.is_file():
        successor=json.loads(SUCCESSOR_POLICY.read_text(encoding="utf-8-sig"))
        if successor.get("schema")==4 and runtime==successor.get("priorRuntimeSha256"):
            row=successor["evidence"]["previous_portrait_policy"]
            archived=ROOT/row["path"]
            require(archived.resolve().is_relative_to(ROOT.resolve()) and archived.is_file()
                    and file_hash(archived)==row["sha256"],"Previous portrait approval changed")
            prior=json.loads(archived.read_text(encoding="utf-8-sig"))
            from portrait_successor import check
            db=prior["database"]
            require(db==successor["priorDatabase"],"Previous portrait DB mismatch")
            return check(prior,runtime,db),db
        if runtime in {successor.get("runtimeSha256"),successor.get("acceptedRuntimeSha256"),successor.get("priorRuntimeSha256")}:
            from portrait_successor import check
            db=successor.get("database")
            require(isinstance(db,dict) and set(db)==set(DATABASES) and all(valid_sha(h) for h in db.values()),
                    "Invalid portrait successor DB pins")
            return check(successor,runtime,db),db
    require(POLICY.is_file(),"This build is not yet approved for custom portrait archives.")
    policy=json.loads(POLICY.read_text(encoding="utf-8-sig"))
    return require_native_policy(policy,runtime),DATABASES


def install_path(path):
    path=Path(path).expanduser().resolve(strict=True)
    require(path.is_dir(),"Not a directory")
    for rel in [Path("MaddenNext27.exe"),Path("mainapp.exe"),Path("MaddenMods.dll"),ASSET]:
        p=path/rel
        require(p.is_file() and p.resolve().is_relative_to(path),f"Missing or redirected file: {rel}")
    _,database=approved_runtime(file_hash(path/"MaddenMods.dll"))
    for rel,h in database.items():
        p=path/rel
        require(p.is_file() and p.resolve().is_relative_to(path) and file_hash(p)==h,
                f"Roster database does not match this portrait list: {rel}")
    return path

def closed():
    require(os.name=="nt","Windows only")
    r=subprocess.run(["tasklist.exe","/FO","CSV","/NH"],capture_output=True,text=True,check=True)
    rows=list(csv.reader(io.StringIO(r.stdout)))
    require(any(len(row)>=5 and row[1].isdigit() for row in rows),"Cannot verify Windows process status")
    names={row[0].lower() for row in rows if len(row)>=5}
    require(not (names & {"mainapp.exe","maddennext27.exe","madden05.exe"}),
            "Close Madden completely before replacing or restoring portraits.")

def valid_sha(v):
    return isinstance(v,str) and re.fullmatch(r"[0-9a-fA-F]{64}",v) is not None


def verify_composed_evidence(path,policy,proof,runtime,receipt_sha):
    """Bind inherited visible identity to identical code and real current native startup."""
    evidence=json.loads(path.read_text(encoding="utf-8-sig"))
    require(evidence.get("schema")==1 and evidence.get("mode")=="composed-native-startup-and-prior-visual-lineage"
            and evidence.get("current_visual_test") is False,"Invalid composed portrait evidence")
    for k in ("runtime_sha256","runtime_receipt_sha256","reference_sha256","custom_edit_archive_sha256",
              "database_sha256","registry_sha256","plan_sha256","masked_sha256","raw_count"):
        require(evidence.get(k)==proof.get(k),f"Composed portrait evidence mismatch: {k}")
    def pinned(entry):
        require(isinstance(entry,dict) and valid_sha(entry.get("sha256")),"Missing evidence pin")
        p=Path(entry.get("path",""))
        p=p if p.is_absolute() else ROOT/p
        require(p.is_file() and p.resolve().is_relative_to(ROOT.parent.resolve()) and
                file_hash(p)==entry["sha256"],f"Portrait evidence pin changed: {p.name}")
        return p
    def doc(entry):
        return json.loads(pinned(entry).read_text(encoding="utf-8-sig"))
    def inputs(pins,run,rec,archive):
        require(all(pins.get(k)==h for k,h in DATABASES.items()) and
                pins.get("MaddenMods.dll")==run and pins.get("madden05-build.json")==rec and
                pins.get(ASSET.as_posix())==archive,"Native receipt component mismatch")
    manifest=evidence["candidate_manifest"];static=evidence["static_verification"]
    require(manifest["sha256"]==policy["candidate_manifest_sha256"] and
            static["sha256"]==policy["static_verification_sha256"],"Candidate/static proof mismatch")
    m=doc(manifest)
    require(m["files"]["MaddenMods.dll"]["sha256"]==runtime and
            m["files"]["madden05-build.json"]["sha256"]==receipt_sha and
            all(m["files"][k]["sha256"]==h for k,h in DATABASES.items()),"Candidate manifest inputs changed")
    object_pin=evidence["mapped_object"];obj=pinned(object_pin)
    def check_object(st):
        matches=[x for group in ("original_objects","candidate_objects") for x in st.get(group,[])
                 if Path(x.get("path","")).name=="MappedEditPreview.obj" and
                 x.get("sha256")==object_pin["sha256"]]
        require(len(matches)==1 and Path(matches[0]["path"]).resolve()==obj.resolve(),
                "Visual native object lineage changed")
    check_object(doc(static))
    ref=evidence["reference_boot"];alt=evidence["alternate_boot"]
    ref_install=doc(ref["install_receipt"]);alt_install=doc(alt["install_receipt"])
    inputs(ref_install["all_24_pins"],runtime,receipt_sha,REFERENCE_SHA)
    inputs(alt_install["target"],runtime,receipt_sha,proof["custom_edit_archive_sha256"])
    require(ref_install.get("manifest")==manifest["sha256"] and
            alt_install.get("candidate")==manifest["sha256"],"Native boot candidate changed")
    guard="compatible masked archive count=2655 native raw max=2654 guarded detour active"
    for boot,install,prior_key in ((ref,ref_install,"prior_pins"),(alt,alt_install,"prior")):
        log=pinned(boot["startup_log"]).read_text(encoding="utf-8-sig",errors="replace")
        require(guard in log and "native 1910 unchanged" not in log,"Native portrait guard not active")
        done=doc(boot["completion_receipt"])
        require(done.get("native_log_sha256")==boot["startup_log"]["sha256"] and
                done.get("restored_all_24_pins")==install[prior_key],"Native boot rollback proof mismatch")
    fixture=doc(evidence["alternate_fixture"])
    require(alt_install.get("fixture_manifest")==evidence["alternate_fixture"]["sha256"] and
            fixture.get("archive_sha256")==proof["custom_edit_archive_sha256"] and
            fixture.get("reference_sha256")==REFERENCE_SHA and fixture.get("masked_sha256")==MASKED_SHA and
            fixture.get("raw_count")==COUNT and fixture.get("registry_sha256")==REGISTRY_SHA and
            fixture.get("plan_sha256")==PLAN_SHA and fixture.get("other_raw_slots_exact")==COUNT-1 and
            len(fixture.get("logical_ids_changed",[]))==1 and
            fixture.get("raw_slots_changed")==[raw_slot(fixture["logical_ids_changed"][0])],
            "Alternate portrait fixture proof mismatch")
    require(file_hash(REFERENCE)==REFERENCE_SHA,"Portrait reference changed")
    _,members=baseline()
    names=ids();visuals=evidence.get("prior_visual_checks",[])
    require(len(visuals)>=2,"Missing prior visual identity checks")
    logical=[]
    from portrait_archive import pixels
    for item in visuals:
        i=item["logical_id"];logical.append(i)
        require(item.get("visual_match") is True and names.get(i)==item["player"] and
                item.get("raw_slot")==raw_slot(i) and item.get("member_sha256")==sha(members[raw_slot(i)].payload) and
                item.get("native_pixels_sha256")==sha(pixels(members[raw_slot(i)].decoded()).tobytes()),
                "Prior native texture identity mismatch")
        pinned(item["screenshot"])
        prior=doc(item["install_receipt"])
        inputs(prior["all_24_pins"],item["prior_runtime_sha256"],item["prior_runtime_receipt_sha256"],REFERENCE_SHA)
        check_object(doc(item["static_verification"]))
    require(len(set(logical))==len(logical) and any(i>=1910 for i in logical) and any(i<1910 for i in logical),
            "Prior visual checks omit ordinary or extended identity")


def require_native_policy(policy,runtime):
    """Only a maintainer-sealed native proof for this exact runtime authorizes custom art."""
    proof=policy.get("native_validation")
    require(policy.get("schema")==1 and policy.get("status")=="verified" and
            policy.get("raw_count")==COUNT and policy.get("masked_sha256")==MASKED_SHA
            and isinstance(proof,dict),"Unrecognized runtime compatibility receipt")
    expected=policy.get("runtime_receipts",{}).get(runtime)
    require(runtime in policy.get("structural_runtime_sha256",[]) and valid_sha(expected) and
            valid_sha(policy.get("candidate_manifest_sha256")) and valid_sha(policy.get("static_verification_sha256")),
            "Runtime has no approved structural portrait policy")
    require(proof.get("status")=="pass" and proof.get("runtime_sha256")==runtime and
            proof.get("runtime_receipt_sha256")==expected and proof.get("database_sha256")==DATABASES and
            proof.get("reference_sha256")==REFERENCE_SHA and proof.get("registry_sha256")==REGISTRY_SHA and proof.get("plan_sha256")==PLAN_SHA and
            proof.get("masked_sha256")==MASKED_SHA and proof.get("raw_count")==COUNT and
            proof.get("guard_active") is True and proof.get("identity_checks_pass") is True and
            proof.get("custom_edit_native_pass") is True and valid_sha(proof.get("custom_edit_archive_sha256")) and
            proof["custom_edit_archive_sha256"]!=REFERENCE_SHA and valid_sha(proof.get("evidence_sha256")),
            "Runtime native proof does not bind this exact portrait family")
    evidence=Path(proof.get("evidence_path",""))
    if not evidence.is_absolute():evidence=ROOT/evidence
    require(evidence.is_file() and evidence.resolve().is_relative_to(ROOT.parent.resolve()) and
            file_hash(evidence)==proof["evidence_sha256"],"Portrait native evidence missing or changed")
    mode=proof.get("mode","direct-native-visual")
    require(mode in {"direct-native-visual","composed-native-startup-and-prior-visual-lineage"},
            "Unsupported portrait native evidence mode")
    if mode=="composed-native-startup-and-prior-visual-lineage":
        require(proof.get("current_visual_test") is False,"Composed evidence must not claim a new visual test")
        verify_composed_evidence(evidence,policy,proof,runtime,expected)
    return expected


def verify_install_record(record,runtime,archive_digest,database=None):
    """Public installer generates this receipt, so verify contents instead of test receipt bytes."""
    require(record.get("schemaVersion")==1 and record.get("recordKind")=="installation" and
            record.get("profile")=="Full" and
            str(record.get("baselinePatchedMainappSha256","")).lower()=="d809321038aefa0e0ceba439475820293f5dc17a5096a52d4f0e5dd4f133cfeb",
            "Unrecognized generated installation receipt")
    files={};mods={}
    require(isinstance(record.get("files"),list) and isinstance(record.get("mods"),list),"Invalid generated receipt records")
    for row in record["files"]:
        require(isinstance(row,dict),"Invalid installed file record")
        key=row.get("path","").replace(chr(92),"/").casefold()
        require(key and key not in files and valid_sha(row.get("sha256")),"Duplicate or invalid installed file record")
        files[key]=row
    for row in record["mods"]:
        require(isinstance(row,dict),"Invalid installed mod record")
        mid=row.get("id")
        require(mid and mid not in mods and valid_sha(row.get("manifestSha256")),"Duplicate or invalid installed mod record")
        mods[mid]=row
    expected={**(DATABASES if database is None else database),"MaddenMods.dll":runtime}
    for rel,h in expected.items():
        r=files.get(rel.casefold(),{})
        require(str(r.get("sha256","")).lower()==h and r.get("owner") in mods,
                f"Generated receipt does not bind approved {rel}")
    # The recorded original full archive can differ after legitimate local art swaps;
    # immutable bytes and edit spans are independently validated on every swap.
    row=files.get(ASSET.as_posix().casefold(),{})
    pack=mods.get("portrait-artwork",{})
    require(row.get("owner")=="portrait-artwork" and valid_sha(row.get("sha256")) and
            re.fullmatch(r"1\.0\.[0-9]+",str(pack.get("version",""))) is not None and
            pack.get("category")=="Standard" and
            isinstance(pack.get("assets"),list) and len(pack["assets"])==1 and isinstance(pack["assets"][0],dict) and
            pack["assets"][0].get("id")=="art-0" and pack["assets"][0].get("path")=="Local/Assets/art-0.bdelta" and
            valid_sha(pack["assets"][0].get("sha256")) and valid_sha(archive_digest),
            "Generated receipt lacks the portrait artwork package and native archive payload")


def compatible_runtime(path,candidate_hash=None):
    # The candidate receipt is exact bytes; public installs use a generated receipt
    # recording exact resolved component hashes plus the portrait package.
    h=file_hash(path/"MaddenMods.dll")
    expected,database=approved_runtime(h)
    receipt=path/"madden05-build.json"
    require(receipt.is_file(),"Installed runtime receipt missing")
    if file_hash(receipt)==expected:
        return
    require(file_hash(path/"mainapp.exe")=="d809321038aefa0e0ceba439475820293f5dc17a5096a52d4f0e5dd4f133cfeb",
            "Unsupported patched game executable")
    for rel,pin in database.items():
        require(file_hash(path/rel)==pin,f"Installed database differs from approved {rel}")
    data=(path/ASSET).read_bytes()
    validate_archive(data,ids())
    verify_install_record(json.loads(receipt.read_text(encoding="utf-8-sig")),h,sha(data),database)


def collect(folder, names):
    byid={}; skipped=[]
    for p in sorted(folder.iterdir()):
        if not p.is_file():continue
        if p.suffix.lower()!=".png":continue
        if not re.fullmatch(r"[0-9]+",p.stem):
            skipped.append((p.name,"filename must be numeric PSXP.png"));continue
        i=int(p.stem)
        byid.setdefault(i,[]).append(p)
    result={}
    for i,paths in sorted(byid.items()):
        if len(paths)>1:
            skipped.extend((p.name,"duplicate logical ID") for p in paths);continue
        p=paths[0]
        if p.stem!=str(i) or i not in names:
            skipped.append((p.name,"not a canonical assigned roster ID"));continue
        try:
            require(p.resolve().parent==folder.resolve(),"redirected file")
            raw=p.read_bytes()
            with Image.open(io.BytesIO(raw)) as im:
                require(im.format=="PNG" and im.mode=="RGBA" and im.size==(256,256)
                        and getattr(im,"n_frames",1)==1,"expected one 256x256 RGBA PNG")
                im.load()
                require(im.getchannel("A").getextrema()[1]>0,"fully transparent")
            result[i]=(p,sha(raw))
        except Exception as exc:skipped.append((p.name,str(exc)))
    return result,skipped

def baseline():
    blob=REFERENCE.read_bytes()
    require(sha(blob)==REFERENCE_SHA,"Verified reference archive changed")
    return parse(blob)

def masked_hash(data, allowed_ids):
    require(len(data)==ARCHIVE_SIZE,"Unexpected portrait archive size")
    # Fixed family layout: data chunk starts after TERF/DIR1/COMP.
    dataoff=16+2*(8+8*COUNT)
    cursor=0;digest=hashlib.sha256()
    zero_index=bytes(65536);zero_palette=bytes(1024)
    for i in sorted(allowed_ids):
        raw=raw_slot(i)
        off,size=struct.unpack_from("<II",data,24+8*raw)
        pos=dataoff+off
        require(size==66684 and cursor<=pos and pos+size<=len(data),"Invalid editable member span")
        digest.update(data[cursor:pos+64]);digest.update(zero_index)
        digest.update(data[pos+65600:pos+65632]);digest.update(zero_palette)
        cursor=pos+66656
    digest.update(data[cursor:])
    return digest.hexdigest()

def validate_archive(data, allowed_ids, ref=None):
    require(masked_hash(data,allowed_ids)==MASKED_SHA,"Protected portrait archive bytes do not match the approved family")
    head,members=parse(data)
    refhead,refmembers=baseline() if ref is None else ref
    require(head==refhead and len(members)==COUNT,"Not the supported 2655-member portrait family")
    require(assemble(head,members)==data,"Archive does not round-trip exactly")
    slots={raw_slot(i) for i in allowed_ids}
    for n,m in enumerate(members):
        if n not in slots:
            require(m==refmembers[n],f"Protected raw slot {n} changed")
        else:
            require(m.codec==0 and len(m.payload)==66684 and m.pad==b"",
                    f"Unexpected raw portrait member {n}")
            w,h,_,_,ph,_,_=layout(m.payload)
            require((w,h)==(256,256) and int.from_bytes(m.payload[ph+2:ph+4],"little")==34,
                    f"Incorrect portrait geometry/palette at {n}")
    return head,members

def rebuild(data, selected, allowed_ids, ref=None):
    head,members=validate_archive(data,allowed_ids,ref)
    old=list(members); changed=[];unchanged=[]
    for i,(p,pin) in sorted(selected.items()):
        require(i in allowed_ids,"Unassigned portrait")
        raw=p.read_bytes()
        require(sha(raw)==pin,f"{p.name} changed during preparation")
        with Image.open(io.BytesIO(raw)) as im: blob=encode(old[raw_slot(i)].decoded(),im)
        m=Member(blob,0,len(blob),b"\0"*((-len(blob))%4))
        if m==old[raw_slot(i)]:unchanged.append(i)
        else:members[raw_slot(i)]=m;changed.append(i)
    result=data if not changed else assemble(head,members)
    h2,check=validate_archive(result,allowed_ids,ref)
    require(h2==head and all(m==old[n] for n,m in enumerate(check) if n not in {raw_slot(i) for i in changed}),
            "Unexpected archive member change")
    return result,changed,unchanged

def backup_dir(path):
    return BACKUPS/sha(str(path).casefold().encode())[:16]

def backups(path):
    root=backup_dir(path)
    if not root.is_dir():return []
    return sorted((p for p in root.iterdir() if p.is_dir() and (p/"receipt.json").is_file()),reverse=True)

def write_replacement(path, old, new, note):
    target=path/ASSET
    if new==old:return None
    compatible_runtime(path,sha(new))
    closed()
    require(file_hash(target)==sha(old),"Installed archive changed during preparation; retry.")
    # Preserve full original outside installed folder, before atomic same-volume swap.
    now=datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    b=backup_dir(path)/now;b.mkdir(parents=True)
    (b/"UIS_LIB_PLAYER_PORT.dat").write_bytes(old)
    receipt={"installation":str(path),"before":sha(old),"after":sha(new),"action":note,"state":"prepared"}
    rp=b/"receipt.json";rp.write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8")
    require(file_hash(b/"UIS_LIB_PLAYER_PORT.dat")==receipt["before"],"Backup verification failed")
    fd,tmp=tempfile.mkstemp(prefix=".portraits-",suffix=".tmp",dir=target.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(new);f.flush();os.fsync(f.fileno())
        require(file_hash(Path(tmp))==receipt["after"],"Prepared file readback failed")
        closed()
        require(file_hash(target)==receipt["before"],"Archive changed before commit")
        compatible_runtime(path,receipt["after"])
        os.replace(tmp,target)
        require(file_hash(target)==receipt["after"],"Installed readback failed; restore backup.")
        receipt["state"]="completed";rp.write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8")
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return b

def preview(selected, skipped, names, all_rows=True):
    print(f"Valid replacements: {len(selected)} | Skipped PNGs: {len(skipped)}")
    if all_rows:
        for i in sorted(selected):print(f"  {i:4}  {names[i]}")
    for name,reason in skipped:print(f"  SKIP {name}: {reason}")

def pick_path(current):
    new=input(f"Game folder [{current}] (paste path, or B to browse): ").strip().strip('"')
    if new.lower()=="b":
        from tkinter import Tk, filedialog
        root=Tk();root.withdraw()
        try:new=filedialog.askdirectory(initialdir=str(current),title="Choose Madden NEXT 27 installation")
        finally:root.destroy()
    return Path(new) if new else current

def menu(initial, folder):
    names=ids();path=initial
    while True:
        print("\nMadden NEXT 27 - Replace Portraits")
        print(f"Game: {path}\nPNG folder: {folder}")
        print("1 Preview/list replacements\n2 Open replacement folder\n3 Replace installed portraits\n4 Restore a backup\n5 Choose game folder\n0 Exit")
        choice=input("> ").strip()
        try:
            if choice=="0":return
            elif choice=="5":path=pick_path(path)
            elif choice=="2":os.startfile(folder)
            elif choice=="1":
                sel,skip=collect(folder,names);preview(sel,skip,names)
            elif choice=="3":
                path=install_path(path);closed()
                sel,skip=collect(folder,names);preview(sel,skip,names,False)
                if not sel:print("No valid replacements.");continue
                # A hash-pinned runtime cannot support changes; fail early.
                compatible_runtime(path)
                old=(path/ASSET).read_bytes()
                print("Preparing and validating portrait archive. Please keep Madden closed.")
                new,changed,unchanged=rebuild(old,sel,names)
                print(f"Changed: {len(changed)} | Identical: {len(unchanged)}")
                if not changed:print("Nothing to write; existing archive unchanged.");continue
                if input("Replace these portraits? [y/N] ").strip().lower()!="y":continue
                b=write_replacement(path,old,new,"replace")
                print(f"Done. Exact previous archive backed up to:\n{b}")
            elif choice=="4":
                path=install_path(path);closed()
                entries=backups(path)
                if not entries:print("No backups for this installation.");continue
                for j,b in enumerate(entries,1):print(j,b.name)
                k=input("Backup number (blank cancels): ").strip()
                if not k:continue
                require(k.isdigit() and 1<=int(k)<=len(entries),"Invalid backup number")
                b=entries[int(k)-1];receipt=json.loads((b/"receipt.json").read_text())
                new=(b/"UIS_LIB_PLAYER_PORT.dat").read_bytes()
                require(receipt["installation"]==str(path) and sha(new)==receipt["before"],"Backup mismatch")
                validate_archive(new,names)
                compatible_runtime(path,sha(new))
                if input("Restore this backup? [y/N] ").strip().lower()!="y":continue
                out=write_replacement(path,(path/ASSET).read_bytes(),new,"restore")
                print(f"Restored. Previous archive backed up: {out}" if out else "Already identical.")
            else: print("Choose 0-5.")
        except (OSError,ValueError,subprocess.SubprocessError) as e:print(f"No further writes: {e}")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--installation",type=Path,default=DEFAULT)
    p.add_argument("--folder",type=Path,default=IMAGES)
    p.add_argument("--preview",action="store_true",help="List/validate PNG files without writing.")
    a=p.parse_args()
    if a.preview:
        n=ids();sel,skip=collect(a.folder,n);preview(sel,skip,n);return
    menu(a.installation,a.folder)
if __name__=="__main__":main()

