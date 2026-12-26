"""Lossless per-run ZIP archive and on-demand restoration, never operates on game saves."""
from __future__ import annotations
import argparse, contextlib, ctypes, hashlib, io, json, os, pathlib, re, shutil, stat, time, uuid, zipfile
from ctypes import wintypes
from pathlib import Path, PurePosixPath

REPO=Path(__file__).resolve().parents[3]
ROOT=(REPO.parent/"FranchiseSim").resolve()
ARCHIVES=ROOT/"Archives"
JOURNALS=REPO/"Franchise/Simulator/Run Data/Runs"
MANIFEST="__franchise_archive_manifest__.json"
LEGACY={"Run-20261217-223302-30707","Run-20261218-104021-9377"}
NAME=re.compile(r"Run-[A-Za-z0-9_-]+$")
REPARSE=0x400
CHUNK=1024*1024
LEVEL=6
MIN_AGE=120
kernel=ctypes.WinDLL("kernel32",use_last_error=True)
kernel.CreateFileW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE]
kernel.CreateFileW.restype=wintypes.HANDLE
kernel.CloseHandle.argtypes=[wintypes.HANDLE];kernel.CloseHandle.restype=wintypes.BOOL
INVALID=ctypes.c_void_p(-1).value
class ProcessEntry(ctypes.Structure):
    _fields_=[("dwSize",wintypes.DWORD),("cntUsage",wintypes.DWORD),("th32ProcessID",wintypes.DWORD),
              ("th32DefaultHeapID",ctypes.c_size_t),("th32ModuleID",wintypes.DWORD),("cntThreads",wintypes.DWORD),
              ("th32ParentProcessID",wintypes.DWORD),("pcPriClassBase",ctypes.c_long),("dwFlags",wintypes.DWORD),
              ("szExeFile",wintypes.WCHAR*260)]
kernel.CreateToolhelp32Snapshot.argtypes=[wintypes.DWORD,wintypes.DWORD]
kernel.CreateToolhelp32Snapshot.restype=wintypes.HANDLE
kernel.Process32FirstW.argtypes=[wintypes.HANDLE,ctypes.POINTER(ProcessEntry)]
kernel.Process32NextW.argtypes=kernel.Process32FirstW.argtypes
kernel.Process32FirstW.restype=kernel.Process32NextW.restype=wintypes.BOOL

def need(condition,msg):
    if not condition:raise ValueError(msg)

class ActiveProcess(ValueError):
    """Pause the archive batch when Madden or another simulator starts."""


def no_game_process():
    handle=kernel.CreateToolhelp32Snapshot(2,0)
    if handle==INVALID:raise OSError(ctypes.get_last_error(),"Process snapshot failed")
    entries={}
    try:
        entry=ProcessEntry();entry.dwSize=ctypes.sizeof(entry)
        if not kernel.Process32FirstW(handle,ctypes.byref(entry)):raise OSError(ctypes.get_last_error(),"Process enumeration failed")
        while True:
            entries[int(entry.th32ProcessID)]=(str(entry.szExeFile).lower(),int(entry.th32ParentProcessID))
            entry.dwSize=ctypes.sizeof(entry)
            if not kernel.Process32NextW(handle,ctypes.byref(entry)):break
        if ctypes.get_last_error()!=18:raise OSError(ctypes.get_last_error(),"Process enumeration failed")
    finally:kernel.CloseHandle(handle)
    own=set();pid=os.getpid()
    while pid in entries and pid not in own:
        own.add(pid);pid=entries[pid][1]
    busy=[(p,n) for p,(n,_) in entries.items() if p not in own and
          (n in {"mainapp.exe","madden05.exe","maddennext27.exe","play.exe","py.exe","python.exe","pythonw.exe"} or n.startswith("python3"))]
    if busy:raise ActiveProcess(f"Possible active game/simulator process: {busy}")

@contextlib.contextmanager
def controller_lock():
    import msvcrt
    p=JOURNALS/"controller.lock"
    need(p.is_file() and not reparse(p),"Existing simulator controller lock unavailable")
    with p.open("r+b") as f:
        f.seek(0)
        try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError as exc:raise ValueError("Simulator lock busy") from exc
        try:
            no_game_process();yield
        finally:
            f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)

def reparse(p):
    s=p.lstat()
    return p.is_symlink() or bool(getattr(s,"st_file_attributes",0)&REPARSE)

def run_path(name):
    need(NAME.fullmatch(name),f"Invalid run name {name}")
    p=ROOT/name
    need(p.parent.resolve()==ROOT and (not p.exists() or (p.resolve()==p and not reparse(p))),"Run path redirected")
    return p

def archive_path(name):
    run_path(name)
    need(not ARCHIVES.exists() or (ARCHIVES.is_dir() and ARCHIVES.resolve()==ARCHIVES and not reparse(ARCHIVES)),"Archives path redirected")
    return ARCHIVES/(name+".zip")

def relative(name):
    need(name and "\\" not in name and ":" not in name and "\x00" not in name,"Invalid archive path")
    p=PurePosixPath(name)
    need(not p.is_absolute() and all(x not in (".","..","") for x in p.parts)
         and p.as_posix()==name,"Unsafe archive path")
    reserved={"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))}
    need(all(not x.endswith((" ",".")) and x.split(".")[0].upper() not in reserved and not any(c in x for c in '<>"/|?*') and not any(ord(c)<32 for c in x) for x in p.parts),"Unsafe Windows filename")
    return p

@contextlib.contextmanager
def exclusive_read(p):
    import msvcrt
    h=kernel.CreateFileW(str(p),0x80000000,0,None,3,0x08000000,None)
    if h==INVALID:raise OSError(ctypes.get_last_error(),f"Exclusive read failed: {p}")
    try:fd=msvcrt.open_osfhandle(h,os.O_RDONLY|os.O_BINARY)
    except BaseException:kernel.CloseHandle(h);raise
    with os.fdopen(fd,"rb") as f:yield f

def digest_stream(f,writer=None):
    h=hashlib.sha256();n=0
    while True:
        data=f.read(CHUNK)
        if not data:break
        h.update(data);n+=len(data)
        if writer is not None:writer.write(data)
    return h.hexdigest(),n

def stat_info(p):
    s=p.lstat()
    need(not reparse(p),f"Reparse point: {p}")
    return {"bytes":s.st_size,"mtime_ns":s.st_mtime_ns}

def inventory(p, *, quiet=False, hashes=False):
    need(p.is_dir() and p.resolve()==p and not reparse(p),"Invalid run directory")
    result=[]
    def visit(d):
        for x in sorted(d.iterdir(),key=lambda y:y.name):
            rel=x.relative_to(p).as_posix()
            relative(rel)
            need(rel.casefold()!=MANIFEST.casefold(),"Reserved archive name in source")
            s=stat_info(x)
            if quiet:need(time.time_ns()-s["mtime_ns"]>=MIN_AGE*10**9,f"Recent modification: {x}")
            if x.is_dir():
                result.append({"path":rel,"kind":"directory","mtime_ns":s["mtime_ns"]})
                visit(x)
            elif x.is_file():
                row={"path":rel,"kind":"file",**s}
                if hashes:
                    with exclusive_read(x) as f:row["sha256"],n=digest_stream(f)
                    need(n==s["bytes"] and stat_info(x)==s,f"File changed: {x}")
                result.append(row)
            else:raise ValueError(f"Unsupported filesystem entry: {x}")
    visit(p)
    result.sort(key=lambda x:x["path"])
    need(len({r["path"].casefold() for r in result})==len(result),"Case collision")
    return result

def eligibility(p, rows=None):
    state=JOURNALS/p.name/"state.json"
    if p.name in LEGACY:
        need(all((p/f"{phase}{year}.fra").is_file() for phase in ("Reg","Post") for year in range(2026,2056)),
             "Legacy 30-year coverage incomplete")
        return "explicit historical 30-season coverage"
    need(state.is_file(),f"No completion journal: {p.name}")
    value=json.loads(state.read_text(encoding="utf-8-sig"))
    need(value.get("step")=="complete",f"Unfinished journal: {p.name}")
    hashes=value.get("checkpoint_hashes") or {}
    if rows is not None:
        files={r["path"]:r for r in rows if r["kind"]=="file"}
        for name,h in hashes.items():
            rel=name+".fra"
            need(rel in files and files[rel].get("sha256")==h,f"Completion checkpoint mismatch: {p.name}/{rel}")
        need(any(r["path"].endswith(".fra") for r in rows),"No saved franchises")
    return "journal complete"

def zipinfo(row):
    name=row["path"]+("/" if row["kind"]=="directory" else "")
    info=zipfile.ZipInfo(name)
    ts=time.localtime(row["mtime_ns"]/1e9);info.date_time=max((1980,1,1,0,0,0),tuple(ts[:6]))
    info.compress_type=zipfile.ZIP_DEFLATED if row["kind"]=="file" else zipfile.ZIP_STORED
    info._compresslevel=LEVEL
    if row["kind"]=="directory":info.external_attr=0x10
    return info

def verify_zip(path, expected_name=None):
    with zipfile.ZipFile(path,"r") as z:
        names=z.namelist()
        need(len({n.casefold() for n in names})==len(names) and MANIFEST in names,"Duplicate/missing ZIP members")
        raw=z.read(MANIFEST)
        need(z.comment==hashlib.sha256(raw).hexdigest().encode("ascii"),"Manifest hash mismatch")
        m=json.loads(raw)
        need(m["schema"]==1 and NAME.fullmatch(m["run"]),"Invalid manifest")
        if expected_name:need(m["run"]==expected_name,"Run name mismatch")
        expected=[MANIFEST]
        entries=m["entries"]
        need(len({r["path"].casefold() for r in entries})==len(entries),"Manifest duplicate")
        for r in entries:
            relative(r["path"]);kind=r["kind"];need(kind in ("file","directory"),"Unknown kind")
            name=r["path"]+("/" if kind=="directory" else "")
            expected.append(name)
            info=z.getinfo(name)
            need(info.is_dir()==(kind=="directory"),"Directory mismatch")
            need(not stat.S_ISLNK(info.external_attr>>16) and not (info.external_attr&REPARSE),"Unsupported ZIP link/reparse metadata")
            if kind=="file":
                need(info.file_size==r["bytes"],f"Size mismatch: {name}")
                # Full ZipExtFile read verifies CRC; SHA proves original bytes.
                with z.open(info) as f:h,n=digest_stream(f)
                need(n==r["bytes"] and h==r["sha256"],f"SHA mismatch: {name}")
        need(set(names)==set(expected),"Unexpected ZIP entries")
        need(z.testzip() is None,"CRC check failed")
        return m

def manifest_for(p,entries):
    return {"schema":1,"run":p.name,"original_relative_path":p.name,"compression":"ZIP DEFLATE level 6",
            "root_mtime_ns":p.stat().st_mtime_ns,"entries":entries}

def create(p,dest):
    need(not dest.exists(),f"Archive exists: {dest}")
    metadata=inventory(p,quiet=True)
    root_mtime=p.stat().st_mtime_ns
    need(time.time_ns()-root_mtime>=MIN_AGE*10**9,"Recent run directory")
    required=sum(r["bytes"] for r in metadata if r["kind"]=="file")
    need(shutil.disk_usage(ROOT).free>required+128*1024*1024,"Insufficient disk headroom")
    temp=dest.with_suffix(".zip.partial-"+uuid.uuid4().hex)
    try:
        with zipfile.ZipFile(temp,"x",allowZip64=True) as z:
            for r in metadata:
                info=zipinfo(r)
                if r["kind"]=="directory":z.writestr(info,b"");continue
                src=p/r["path"]
                with exclusive_read(src) as f,z.open(info,"w",force_zip64=True) as out:
                    h,n=digest_stream(f,out)
                need(n==r["bytes"] and stat_info(src)=={k:r[k] for k in ("bytes","mtime_ns")},f"Changed source: {src}")
                r["sha256"]=h
            eligibility(p,metadata)
            manifest=manifest_for(p,metadata)
            need(manifest["root_mtime_ns"]==root_mtime,"Changed run root")
            raw=(json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode()
            z.writestr(MANIFEST,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=LEVEL)
            z.comment=hashlib.sha256(raw).hexdigest().encode("ascii")
        with temp.open("r+b") as f:os.fsync(f.fileno())
        need(verify_zip(temp,p.name)==manifest,"Temporary archive manifest mismatch")
        need(not dest.exists(),"Archive appeared")
        os.rename(temp,dest)  # Windows refuses overwrite.
        need(verify_zip(dest,p.name)==manifest,"Published archive verification failed")
        return manifest
    finally:
        if temp.exists():temp.unlink()

def same_source(p,m):
    need(p.stat().st_mtime_ns==m["root_mtime_ns"],"Run root changed")
    need(inventory(p,quiet=True,hashes=True)==m["entries"],"Source changed since archive")
    eligibility(p,m["entries"])

def extract(path,target,m):
    need(not target.exists(),"Restore target exists")
    target.mkdir()
    with zipfile.ZipFile(path) as z:
        for r in m["entries"]:
            dst=target/r["path"]
            need(dst.resolve().is_relative_to(target.resolve()),"Restore path escape")
            if r["kind"]=="directory":dst.mkdir(parents=True,exist_ok=True)
            else:
                dst.parent.mkdir(parents=True,exist_ok=True)
                with z.open(r["path"]) as f,dst.open("xb") as w:h,n=digest_stream(f,w)
                need(h==r["sha256"] and n==r["bytes"],"Restore SHA mismatch")
                os.utime(dst,ns=(r["mtime_ns"],r["mtime_ns"]))
        for r in reversed(m["entries"]):
            if r["kind"]=="directory":os.utime(target/r["path"],ns=(r["mtime_ns"],r["mtime_ns"]))
    os.utime(target,ns=(m["root_mtime_ns"],m["root_mtime_ns"]))
    need(inventory(target,hashes=True)==m["entries"],"Restored files do not match manifest")

def erase_verified(p,m):
    # Only known manifest entries; no recursive wildcard deletes.
    need(p.resolve().parent==ARCHIVES and p.name.startswith(".archive-verified-"),"Unsafe cleanup path")
    need(inventory(p,hashes=True)==m["entries"],"Cleanup tree mismatch")
    for r in reversed(m["entries"]):
        child=p/r["path"]
        if r["kind"]=="file":child.unlink()
        else:child.rmdir()
    p.rmdir()

def remove_raw(p,m):
    no_game_process()
    same_source(p,m)
    quarantine=ARCHIVES/(".archive-verified-"+p.name+"-"+uuid.uuid4().hex)
    need(not quarantine.exists(),"Cleanup path exists")
    os.rename(p,quarantine)
    try:
        erase_verified(quarantine,m)
    except BaseException:
        # Never expose a partially removed raw tree at the original run path.
        # A verified ZIP survives; leave the quarantine for manual inspection.
        print(f"Cleanup stopped; verified ZIP retained, quarantine: {quarantine}",flush=True)
        raise

def test_restore(path,m):
    temp=ARCHIVES/(".archive-verified-restore-"+m["run"]+"-"+uuid.uuid4().hex)
    extract(path,temp,m)
    erase_verified(temp,m)
    print("Isolated restore exact SHA/mtime verification passed",flush=True)

def complete_names():
    paths=[p for p in sorted(ROOT.glob("Run-*")) if p.is_dir()]
    completed=[]
    for p in paths:
        try:eligibility(p);completed.append(p.name)
        except (ValueError,OSError):pass
    # Latest journal-complete raw retained for existing simulator summary.
    journal_only=[n for n in completed if n not in LEGACY and re.match(r"^Run-[0-9]{8}-[0-9]{6}-",n)]
    keep=max(journal_only) if journal_only else None
    return [n for n in completed if n!=keep],keep

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    sub.add_parser("list")
    a=sub.add_parser("archive");a.add_argument("--name");a.add_argument("--all-complete",action="store_true")
    a.add_argument("--include-legacy",action="store_true");a.add_argument("--remove-raw",action="store_true")
    a.add_argument("--test-restore",action="store_true")
    v=sub.add_parser("verify");v.add_argument("name")
    r=sub.add_parser("restore");r.add_argument("name")
    args=p.parse_args()
    need(ROOT.is_dir() and not reparse(ROOT),"FranchiseSim root unavailable")
    if args.action=="list":
        eligible,keep=complete_names()
        for n in eligible:print("ELIGIBLE",n)
        print("RETAIN LATEST",keep)
        for p in sorted(ARCHIVES.glob("Run-*.zip")):print("ARCHIVED",p.name,p.stat().st_size)
        return
    if args.action=="verify":
        m=verify_zip(archive_path(args.name),args.name);print("Verified",args.name,len(m["entries"]),"entries");return
    with controller_lock():
        if args.action=="restore":
            dest=run_path(args.name);path=archive_path(args.name);m=verify_zip(path,args.name)
            need(not dest.exists(),"Original run directory already exists")
            temp=ARCHIVES/(".restore-"+args.name+"-"+uuid.uuid4().hex)
            extract(path,temp,m);need(not dest.exists(),"Restore target appeared")
            os.rename(temp,dest);print("Restored",dest);return
        need(bool(args.name)!=bool(args.all_complete),"Choose --name or --all-complete")
        names,keep=complete_names()
        if args.name:
            need(args.name in names,f"Not eligible or retained latest: {args.name}")
            names=[args.name]
        if not args.include_legacy:names=[n for n in names if n not in LEGACY]
        ARCHIVES.mkdir(exist_ok=True)
        errors=[];saved=0;files=0;completed=0;pending=[]
        print(f"Archiving {len(names)} runs; retaining latest complete {keep}",flush=True)
        for i,name in enumerate(names,1):
            try:
                src=run_path(name);dest=archive_path(name)
                no_game_process();eligibility(src)
                m=verify_zip(dest,name) if dest.exists() else create(src,dest)
                if args.test_restore:test_restore(dest,m)
                if args.remove_raw:remove_raw(src,m)
                size=sum(r["bytes"] for r in m["entries"] if r["kind"]=="file")
                count=sum(r["kind"]=="file" for r in m["entries"])
                saved+=size-dest.stat().st_size;files+=count;completed+=1
                print(f"[{i}/{len(names)}] {name}: {count} files {size} -> {dest.stat().st_size}; raw_removed={args.remove_raw}; cumulative_savings={saved}",flush=True)
            except ActiveProcess as exc:
                pending=names[i-1:];print(f"PAUSED before raw removal: {exc}",flush=True);break
            except (ValueError,OSError,zipfile.BadZipFile) as exc:
                errors.append(name);print(f"SKIP {name}: {exc}",flush=True)
        print(f"Complete={completed} skipped={len(errors)} pending={len(pending)} files={files} savings={saved}; skipped: {errors}; pending: {pending}",flush=True)
        if errors or pending:raise SystemExit(2)

if __name__=="__main__":main()
