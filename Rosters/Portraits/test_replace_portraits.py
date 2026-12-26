"""Focused regression tests using isolated copies, never installed game files."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
from PIL import Image, ImageDraw
import replace_portraits as r

def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError("Unsafe operation unexpectedly accepted")

def main():
    names=r.ids();old=r.REFERENCE.read_bytes();ref=r.baseline()
    assert r.masked_hash(old,names)==r.MASKED_SHA
    assert len(r.validate_archive(old,names,ref)[1])==2655
    root=r.WORK/"Build Output"
    with TemporaryDirectory(prefix="Replacement Test ",dir=root) as tmp:
        base=Path(tmp);folder=base/"PNGs";folder.mkdir()
        for i in (1,2652):
            (folder/f"{i}.png").write_bytes((r.IMAGES/f"{i}.png").read_bytes())
        selected,skipped=r.collect(folder,names);assert len(selected)==2 and not skipped
        same,changed,unchanged=r.rebuild(old,selected,names,ref)
        assert same is old and changed==[] and unchanged==[1,2652]
        with Image.open(folder/"2652.png") as im:
            im=im.copy();ImageDraw.Draw(im).rectangle((110,110,150,150),fill=(255,0,255,255))
            im.save(folder/"2652.png")
        (folder/"01.png").write_bytes((folder/"1.png").read_bytes())
        (folder/"0.png").write_bytes((folder/"1.png").read_bytes())
        (folder/"historic.png").write_bytes((folder/"1.png").read_bytes())
        Image.new("RGB",(256,256),"white").save(folder/"2.png")
        Image.new("RGBA",(192,192),"white").save(folder/"3.png")
        Image.new("RGBA",(256,256),(0,0,0,0)).save(folder/"4.png")
        selected,skipped=r.collect(folder,names)
        assert set(selected)=={2652} and len(skipped)==7,skipped
        candidate,changed,unchanged=r.rebuild(old,selected,names,ref)
        assert changed==[2652] and not unchanged and candidate!=old
        assert r.masked_hash(candidate,names)==r.MASKED_SHA
        assert len(candidate)==len(old)
        corrupt=bytearray(candidate);corrupt[0]^=1
        reject(lambda:r.validate_archive(bytes(corrupt),names,ref))
        del corrupt
        # Isolated swap/backup/restore test; not an installation.
        target=base/"Dummy";(target/"data0").mkdir(parents=True)
        (target/r.ASSET).write_bytes(old)
        (target/"MaddenMods.dll").write_bytes(b"fixture")
        (target/"madden05-build.json").write_bytes(b"fixture receipt")
        compat=base/"Compatibility.json"
        with patch.object(r,"POLICY",base/"missing.json"):
            reject(lambda:r.compatible_runtime(target,r.sha(candidate)))
        runtime=r.file_hash(target/"MaddenMods.dll");runtime_receipt=r.file_hash(target/"madden05-build.json")
        evidence=base/"Synthetic Native Proof.txt";evidence.write_text("isolated test evidence only")
        proof={"status":"pass","runtime_sha256":runtime,"runtime_receipt_sha256":runtime_receipt,
               "database_sha256":r.DATABASES,"reference_sha256":r.REFERENCE_SHA,"registry_sha256":r.REGISTRY_SHA,
               "plan_sha256":r.PLAN_SHA,"masked_sha256":r.MASKED_SHA,"raw_count":r.COUNT,
               "guard_active":True,"identity_checks_pass":True,"custom_edit_native_pass":True,
               "custom_edit_archive_sha256":r.sha(candidate),"evidence_path":str(evidence),"evidence_sha256":r.file_hash(evidence)}
        policy={"schema":1,"status":"verified","raw_count":r.COUNT,"masked_sha256":r.MASKED_SHA,
                "structural_runtime_sha256":[runtime],"runtime_receipts":{runtime:runtime_receipt},
                "candidate_manifest_sha256":"a"*64,"static_verification_sha256":"b"*64,"native_validation":proof}
        compat.write_text(json.dumps(policy))
        assert r.require_native_policy(policy,runtime)==runtime_receipt
        reject(lambda:r.require_native_policy(policy,"c"*64))
        reject(lambda:r.require_native_policy({**policy,"native_validation":{**proof,"custom_edit_native_pass":False}},runtime))
        reject(lambda:r.require_native_policy({**policy,"native_validation":{**proof,"evidence_sha256":"c"*64}},runtime))
        # Synthetic generated installer receipt, intentionally *not* matching the
        # candidate receipt bytes. Strict file ownership and exact hashes matter.
        def file(rel,h,owner):return {"path":rel,"sha256":h.upper(),"owner":owner}
        def mod(mid,version="1.0.1",assets=None):return {"id":mid,"version":version,"category":"Standard","manifestSha256":"d"*64,"assets":assets or []}
        record={"schemaVersion":1,"recordKind":"installation","profile":"Full",
                "baselinePatchedMainappSha256":"D809321038AEFA0E0CEBA439475820293F5DC17A5096A52D4F0E5DD4F133CFEB",
                "mods":[mod("database-tables"),mod("borderless-window"),mod("portrait-artwork",assets=[{"id":"art-0","path":"Local/Assets/art-0.bdelta","sha256":"e"*64}])],
                "files":[file(k,h,"database-tables") for k,h in r.DATABASES.items()]+
                        [file("MaddenMods.dll",runtime,"borderless-window"),file(r.ASSET.as_posix(),r.REFERENCE_SHA,"portrait-artwork")]}
        r.verify_install_record(record,runtime,r.sha(candidate))
        reject(lambda:r.verify_install_record({**record,"files":record["files"]+[record["files"][0]]},runtime,r.sha(candidate)))
        reject(lambda:r.verify_install_record({**record,"mods":record["mods"][:-1]},runtime,r.sha(candidate)))
        reject(lambda:r.verify_install_record(record,"f"*64,r.sha(candidate)))
        reject(lambda:r.verify_install_record({**record,"profile":"Custom"},runtime,r.sha(candidate)))
        with patch.object(r,"POLICY",compat),patch.object(r,"BACKUPS",base/"Backups"),patch.object(r,"closed"):
            b=r.write_replacement(target,old,candidate,"replace")
            assert (target/r.ASSET).read_bytes()==candidate
            assert (b/"UIS_LIB_PLAYER_PORT.dat").read_bytes()==old
            assert json.loads((b/"receipt.json").read_text())["state"]=="completed"
            restore=r.write_replacement(target,candidate,old,"restore")
            assert (target/r.ASSET).read_bytes()==old
            assert (restore/"UIS_LIB_PLAYER_PORT.dat").read_bytes()==candidate
            assert r.write_replacement(target,old,old,"no-op") is None
            reject(lambda:r.write_replacement(target,candidate,old,"stale"))
            assert len(r.backups(target))==2
    print("PASS: masked family, unchanged originals, changed single ID, protected bytes, seven invalid/duplicate PNGs skipped, compatibility fail-closed, isolated atomic backup and restore, stale guard, no-op.")
if __name__=="__main__":main()
