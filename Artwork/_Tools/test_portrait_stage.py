"""Isolated test: 2381 approved portraits, clear import, change 50, no-op, rollback."""
from pathlib import Path
import tempfile
import unittest
import contextlib
import io
import zipfile
import shutil
import subprocess
from unittest.mock import patch
from PIL import Image
import portrait_stage as p
import artwork_pipeline as art
import committed_art as c


class PortraitCommittedTest(unittest.TestCase):
    def test_full_then_empty_then_fifty(self):
        stock,reference,names,initial,requirements=p.prerequisites()
        # Never change user artwork. Isolated test writes only beneath _BuildData.
        base=art.safe(art.ART,art.BUILD_DATA)
        with tempfile.TemporaryDirectory(prefix="PortraitIncrementalTest-",dir=base) as tmp:
            work=Path(tmp);root=work/"CommittedTest";empty=work/"Empty";empty.mkdir()
            incoming=work/"Fifty";incoming.mkdir()
            first,h,changed=p.stage(root,p.rp.IMAGES,True)
            self.assertEqual(h,p.rp.REFERENCE_SHA)
            self.assertEqual(changed,[])
            payload=(first/"portrait-artwork-test.bdelta").read_bytes()
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
                z.writestr("Local/Assets/portrait.bdelta",payload)
            print("Portrait first bdelta embedded ZIP estimate:",len(payload),"->",len(buf.getvalue()),"bytes")
            del payload,buf
            first_marker=art.read(root/art.BUILD_DATA/c.MARKER)
            _,h,changed=p.stage(root,empty,True)
            self.assertEqual(h,p.rp.REFERENCE_SHA);self.assertFalse(changed)
            self.assertEqual(art.read(root/art.BUILD_DATA/c.MARKER),first_marker)
            chosen=sorted(names)[:50]
            for i in chosen:
                with Image.open(p.rp.IMAGES/f"{i}.png") as src:
                    im=src.convert("RGBA")
                # Big visible opaque test swatch survives native quantization.
                im.paste((255,0,255,255),(82,82,122,122))
                im.save(incoming/f"{i}.png")
            second,h,changed=p.stage(root,incoming,True)
            self.assertEqual(set(changed),set(chosen))
            data,ledger,folder,receipt=p.state(root,stock,reference,names,initial,requirements)
            _,before=p.rp.parse(reference);_,after=p.rp.parse(data)
            self.assertEqual({i for i in names if before[p.rp.raw_slot(i)]!=after[p.rp.raw_slot(i)]},set(chosen))
            self.assertTrue(all(before[n]==after[n] for n in range(len(before)) if n not in {p.rp.raw_slot(i) for i in chosen}))
            self.assertEqual(len(ledger),2381)
            self.assertEqual(p.rp.masked_hash(data,names),p.rp.MASKED_SHA)
            marker=art.read(root/art.BUILD_DATA/c.MARKER)
            recovered=p.export_one(root,str(chosen[0]),work/"Recovered")
            from portrait_archive import pixels
            self.assertEqual(Image.open(recovered).convert("RGBA").tobytes(),pixels(after[p.rp.raw_slot(chosen[0])].decoded()).tobytes())
            _,same,changed=p.stage(root,empty,True)
            self.assertEqual(same,h);self.assertFalse(changed)
            self.assertEqual(art.read(root/art.BUILD_DATA/c.MARKER),marker)
            _,manifest,assets=p.catalog_package(root,requirements)
            self.assertEqual(manifest["operations"][0]["resultSha256"],h)
            self.assertEqual(manifest["operations"][0]["target"],p.TARGET)
            with self.assertRaisesRegex(ValueError,"dependency mismatch"):
                p.catalog_package(root,{})
            c.rollback(root,art)
            rolled,*_=p.state(root,stock,reference,names,initial,requirements)
            self.assertEqual(rolled,reference)
            print("Portrait full/empty/50/empty/rollback verified:",
                  len(names)-len(chosen),"unchanged assigned slots; 274 protected physical slots; no official stage")
            # 2381 assigned + 274 protected physical raw slots = 2655.

    def test_standard_entry_full_empty_fifty(self):
        # Exercise the actual user-facing Stage Installer.cmd, not a dedicated alternate entry.
        base=art.ART/art.BUILD_DATA
        with tempfile.TemporaryDirectory(prefix="PortraitStandardTest-",dir=base) as tmp:
            root=Path(tmp)/"Artwork";pack=root/"Roster/Portraits";pack.mkdir(parents=True)
            index=art.read_json(art.ART/art.INDEX)
            (root/art.INDEX).write_bytes(art.dump({"schema":2,"packs":{"portrait-artwork":index["packs"]["portrait-artwork"]}}))
            shutil.copy2(art.ART/"Roster/Portraits/TextureIndex.json",pack/"TextureIndex.json")
            replacements=pack/"Replacements";shutil.copytree(p.rp.IMAGES,replacements)
            command=["cmd.exe","/d","/c","call",str(art.ART/"Stage Installer.cmd"),"--root",str(root)]
            cancelled=subprocess.run(command,input="NO"+chr(10),capture_output=True,text=True,timeout=240)
            self.assertNotEqual(cancelled.returncode,0)
            self.assertIn("Initial portrait archive: 2,381",cancelled.stdout)
            self.assertIn("Incoming PNGs: 2,381",cancelled.stdout)
            self.assertIn("NEW PAYLOAD: data0/UIS_LIB_PLAYER_PORT.dat",cancelled.stdout)
            self.assertFalse((root/art.BUILD_DATA/c.MARKER).exists())
            def stage(input_text,expected):
                result=subprocess.run(command,input=input_text,capture_output=True,text=True,timeout=240)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertIn("Portrait archive included",result.stdout)
                self.assertIn("Installer build requires verified native compatibility",result.stdout)
                for message in expected:self.assertIn(message,result.stdout)
                if not input_text:self.assertNotIn("Type YES",result.stdout)
                return c.locate(root,art)
            first,receipt=stage("YES"+chr(10),["Initial portrait archive: 2,381","Unchanged pixels: 2,381","NEW PAYLOAD"]);state=receipt["packs"]["portrait-artwork"]
            self.assertEqual(state["archives"][p.TARGET]["resultSha256"],p.rp.REFERENCE_SHA)
            self.assertEqual(len(state["textures"]),2381)
            # Only fixture files are removed; source artwork remains untouched.
            shutil.rmtree(replacements);replacements.mkdir()
            same,again=stage("",["Incoming PNGs: 0","Retained prior omitted: 2,381","RETAINED","no new generation"]);self.assertEqual(first,same);self.assertEqual(receipt,again)
            names=p.rp.ids();chosen=sorted(names)[:50]
            for i in chosen:
                with Image.open(p.rp.IMAGES/f"{i}.png") as source:
                    image=source.convert("RGBA")
                image.paste((255,0,255,255),(82,82,122,122));image.save(replacements/f"{i}.png")
            second,changed=stage("YES"+chr(10),["Incoming PNGs: 50","Overwritten edits: 50","Retained prior omitted: 2,331","UPDATED"]);self.assertNotEqual(first,second)
            row=changed["packs"]["portrait-artwork"]["archives"][p.TARGET]
            stock=p.STOCK.read_bytes()
            data=c.decode(stock,(second/row["asset"]).read_bytes(),art)
            _,before=p.rp.parse(p.rp.REFERENCE.read_bytes());_,after=p.rp.parse(data)
            self.assertEqual({n for n in range(len(before)) if before[n]!=after[n]},{p.rp.raw_slot(i) for i in chosen})
            self.assertEqual(p.rp.masked_hash(data,names),p.rp.MASKED_SHA)
            shutil.rmtree(replacements);replacements.mkdir()
            same,again=stage("",["Incoming PNGs: 0","Retained prior omitted: 2,381","RETAINED","no new generation"]);self.assertEqual(second,same);self.assertEqual(changed,again)
            with patch.object(p.rp,"POLICY",Path(tmp)/"Missing Production Policy.json"):
                with self.assertRaisesRegex(ValueError,"native compatibility approval"):
                    art.catalog_packages(root)
            # Synthetic compatibility proof in this disposable fixture ONLY.
            # The public installer receipt is generated after final mod resolution.
            policy_path=Path(tmp)/"Synthetic Policy.json"
            evidence=Path(tmp)/"Synthetic Proof.txt";evidence.write_text("fixture only")
            runtime="a"*64;candidate_receipt="b"*64
            proof={"status":"pass","runtime_sha256":runtime,"runtime_receipt_sha256":candidate_receipt,
                   "database_sha256":p.rp.DATABASES,"reference_sha256":p.rp.REFERENCE_SHA,"registry_sha256":p.rp.REGISTRY_SHA,
                   "plan_sha256":p.rp.PLAN_SHA,"masked_sha256":p.rp.MASKED_SHA,"raw_count":p.rp.COUNT,
                   "guard_active":True,"identity_checks_pass":True,"custom_edit_native_pass":True,
                   "custom_edit_archive_sha256":row["resultSha256"],"evidence_path":str(evidence),
                   "evidence_sha256":p.rp.file_hash(evidence)}
            policy={"schema":1,"status":"verified","raw_count":p.rp.COUNT,"masked_sha256":p.rp.MASKED_SHA,
                    "structural_runtime_sha256":[runtime],"runtime_receipts":{runtime:candidate_receipt},
                    "candidate_manifest_sha256":"c"*64,"static_verification_sha256":"d"*64,"native_validation":proof}
            policy_path.write_bytes(art.dump(policy))
            deps={"database":p.rp.DATABASES,"runtimeSha256":runtime,"owners":{"database-tables":"1.0.1","borderless-window":"1.4.2"}}
            with patch.object(p.rp,"POLICY",policy_path):
                _,manifest,_=art.catalog_packages(root,deps)["portrait-artwork"]
                self.assertEqual({dep["id"]:dep["version"] for dep in manifest["dependencies"]},
                                 {"database-tables":"=1.0.1","borderless-window":"=1.4.2"})
                self.assertEqual(manifest["operations"][0]["resultSha256"],row["resultSha256"])
                with self.assertRaisesRegex(ValueError,"approved DB"):
                    art.catalog_packages(root,{**deps,"database":{}})
                with self.assertRaisesRegex(ValueError,"approved structural"):
                    art.catalog_packages(root,{**deps,"runtimeSha256":"e"*64})
            recovered=art.export_committed(root,"portrait-artwork",f"{chosen[0]}.png",Path(tmp)/"Recovered")
            self.assertTrue(recovered.is_file())
            print("Standard Stage Installer.cmd: 2381 -> empty -> 50 -> empty; 2605 other physical slots exact, pending catalog blocked.")


if __name__=="__main__":unittest.main()
