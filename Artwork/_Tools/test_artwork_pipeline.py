"""Exercise stock and edited artwork using archive copies, not a game installation."""
import contextlib
import io
import os
import subprocess
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image

import artwork_pipeline as art
from export_originals import export

ROOT=art.ART
REL=Path("Franchise/Newspaper")
TARGET="data0/UIS_LIB_NEWSPAPERIMAGES.dat"


@unittest.skipUnless(art.stock_dir(ROOT,"franchise-newspaper-art").exists(),"Stock art inputs are local")
class NewspaperWorkflow(unittest.TestCase):
    def test_preview_stage_stale_apply_and_revert(self):
        with tempfile.TemporaryDirectory(prefix="Madden-Art-fixture-",dir=ROOT/art.BUILD_DATA) as temp:
            work=Path(temp)
            art_root=work/"Artwork"
            pack=art_root/REL
            shutil.copytree(ROOT/REL,pack,ignore=shutil.ignore_patterns("_Research"))
            (art_root/art.INDEX).write_bytes(art.dump({"schema":1,"packs":{"franchise-newspaper-art":art.artwork_index(ROOT)["packs"]["franchise-newspaper-art"]}}))
            shutil.copytree(art.stock_dir(ROOT,"franchise-newspaper-art"),art.stock_dir(art_root,"franchise-newspaper-art"))
            game=work/"ArchiveCopies"
            (game/"data0").mkdir(parents=True)
            original=(art.stock_dir(art_root,"franchise-newspaper-art")/"UIS_LIB_NEWSPAPERIMAGES.dat").read_bytes()
            target=game/TARGET
            target.write_bytes(original)
            original_png=pack/"Original/Mastheads/032-Chicago.png"
            saved=original_png.read_bytes()
            original_png.write_bytes(b"Original folder never contributes to the build")
            self.assertFalse(art.assemble(art_root)["franchise-newspaper-art"]["archives"])
            self.assertEqual(export(art_root,"franchise-newspaper-art","032-Chicago.png"),0)
            self.assertNotEqual(original_png.read_bytes(),saved)
            original_png.unlink()
            self.assertEqual(export(art_root,"franchise-newspaper-art","032-Chicago.png"),1)
            with Image.open(original_png) as restored:
                self.assertEqual(restored.size,(512,64))
            path=art_root/"My Website Redesign/Mockups/Replacements/Local Sports/Chicago/032-Chicago.PNG"
            path.parent.mkdir(parents=True)
            with Image.open(original_png) as source:
                image=source.convert("RGBA")
            image.putpixel((3,3),(255,0,0,255))  # synthetic test pixel, not authored art
            image.save(path)
            loose=pack/"Alternate folder/Replacements/032-Chicago.png"
            loose.parent.mkdir(parents=True)
            shutil.copy2(path,loose)
            with self.assertRaisesRegex(ValueError,"Duplicate replacement"):
                art.assemble(art_root)
            path.unlink()
            self.assertTrue(art.assemble(art_root)["franchise-newspaper-art"]["archives"])
            loose.rename(path)
            unmatched=loose.with_name("Unknown.png")
            shutil.copy2(path,unmatched)
            with self.assertRaisesRegex(ValueError,"No registered stock texture matches"):
                art.assemble(art_root)
            unmatched.unlink()
            made=art.assemble(art_root)["franchise-newspaper-art"]["archives"]
            self.assertEqual(set(made),{TARGET})
            entries=art.members(original)
            self.assertEqual([i for i,(o,n) in enumerate(entries)
                              if original[o:o+n]!=made[TARGET][o:o+n]],[32])
            off,n=entries[32]
            self.assertEqual(art.native_pixels(made[TARGET][off:off+n]).getpixel((3,3)),(255,0,0,255))
            with self.assertRaisesRegex(ValueError,"not staged"):
                art.catalog_packages(art_root)
            with contextlib.redirect_stdout(io.StringIO()):
                art.stage(art_root,True)
                state_folder,state_receipt=art.committed.locate(art_root,art)
                delta=state_folder/state_receipt["packs"]["franchise-newspaper-art"]["archives"][TARGET]["asset"]
                good=delta.read_bytes()
                delta.write_bytes(good[:-1]+bytes([good[-1]^1]))
                with self.assertRaisesRegex(ValueError,"payload changed"):
                    art.catalog_packages(art_root)
                delta.write_bytes(good)
                marker=art_root/art.BUILD_DATA/art.committed.MARKER
                pin=marker.read_bytes();marker.unlink()
                with self.assertRaisesRegex(ValueError,"marker missing"):
                    art.stage(art_root,True)
                marker.write_bytes(pin)
                lock=marker.parent/"Commit In Progress.lock";lock.write_text("foreign test lock")
                with self.assertRaisesRegex(ValueError,"already active"):
                    art.stage(art_root,True)
                with self.assertRaisesRegex(ValueError,"already active"):
                    art.committed.rollback(art_root,art)
                self.assertEqual(marker.read_bytes(),pin);self.assertEqual(delta.read_bytes(),good)
                self.assertEqual(lock.read_text(),"foreign test lock");lock.unlink()
                manifest=art.catalog_packages(art_root)["franchise-newspaper-art"][1]
                self.assertEqual([(o["type"],o["target"]) for o in manifest["operations"]],[("binaryDelta",TARGET)])
                with patch.object(art,"closed"),patch.object(art,"game_valid"):
                    art.test_import(art_root,game,True)
                    self.assertEqual(target.read_bytes(),made[TARGET])
                    [backup]=list((art_root/art.BUILD_DATA/"Backup").glob("*/"+TARGET))
                    self.assertEqual(backup.read_bytes(),original)
                    broken=b"unrecognized archive drift"
                    target.write_bytes(broken)
                    with self.assertRaisesRegex(ValueError,"Unrecognized game archive"):
                        art.test_import(art_root,game,True)
                    self.assertEqual(target.read_bytes(),broken)
                    target.write_bytes(made[TARGET])
                    path.unlink()
                    self.assertEqual(art.catalog_packages(art_root)["franchise-newspaper-art"][1],manifest)
                    recovered=art.export_committed(art_root,"franchise-newspaper-art","032-Chicago.png",work/"Recovered")
                    self.assertEqual(Image.open(recovered).convert("RGBA").getpixel((3,3)),(255,0,0,255))
                    saved_recovery=recovered.read_bytes()
                    with self.assertRaisesRegex(ValueError,"new export folder"):
                        art.export_committed(art_root,"franchise-newspaper-art","032-Chicago.png",work/"Recovered")
                    self.assertEqual(recovered.read_bytes(),saved_recovery)
                    art.stage(art_root,True)  # omission is not deletion
                    art.test_import(art_root,game,True)
                    self.assertEqual(target.read_bytes(),made[TARGET])
                    art.stage(art_root,True,reset="franchise-newspaper-art")
                    self.assertNotIn("franchise-newspaper-art",art.catalog_packages(art_root))
                    art.test_import(art_root,game,True)
                    self.assertEqual(target.read_bytes(),original)
            image.resize((1,1)).save(path)
            with self.assertRaisesRegex(ValueError,"must be a still PNG"):
                art.assemble(art_root)


@unittest.skipUnless(os.name=="nt" and art.stock_dir(ROOT,"franchise-newspaper-art").exists(),
                     "Requires Windows export launcher and local references")
class PortableExport(unittest.TestCase):
    def test_copied_launcher_and_outside_replacements(self):
        with tempfile.TemporaryDirectory(prefix="Madden Portable Art ",dir=ROOT/art.BUILD_DATA) as tmp:
            home=Path(tmp)
            root=home/"Repo Copy"/"Artwork"
            root.mkdir(parents=True)
            shutil.copy2(ROOT/art.INDEX,root/art.INDEX)
            for ref in art.read_json(ROOT/art.INDEX)["packs"].values():
                index=root/ref["index"];index.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(ROOT/ref["index"],index)
            shutil.copytree(ROOT/"_Tools",root/"_Tools")
            (root/art.INDEX).write_bytes(art.dump({"schema":2,"packs":{"franchise-newspaper-art":{"index":"Franchise/Newspaper/TextureIndex.json"}}}))
            shutil.copytree(art.stock_dir(ROOT,"franchise-newspaper-art"),
                            art.stock_dir(root,"franchise-newspaper-art"))
            command_name="Export Originals.cmd"
            shutil.copy2(ROOT/command_name,root/command_name)
            for choice in ("032-Chicago.png","franchise-newspaper-art"):
                result=subprocess.run(["cmd.exe","/d","/c","call",str(root/command_name),choice],
                                      cwd=home,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=20)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            exported=root/"ExportOriginals"
            self.assertEqual(len(list(exported.glob("*.png"))),1)
            self.assertTrue((exported/"032-Chicago.png").exists())
            self.assertEqual(len(list((exported/"franchise-newspaper-art").rglob("*.png"))),len(art.registered(root)["franchise-newspaper-art"][1]["textures"]))
            self.assertFalse((root/REL/"Original").exists())
            (exported/"Replacements").mkdir()
            (exported/"Replacements/Ignore.png").write_bytes(b"not a PNG")
            outside=home/"My redesign"
            outside.mkdir()
            launcher=outside/"_Export Newspaper Originals.cmd"
            shutil.copy2(ROOT/REL/launcher.name,launcher)
            first=outside/"Original"
            first.mkdir()
            (first/"keep.txt").write_text("keep")
            command=["cmd.exe","/d","/c","call",str(launcher),"032-Chicago.png"]
            env=dict(os.environ,MADDEN_ARTWORK_ROOT=str(root))
            for run in (2,3):
                result=subprocess.run(command,cwd=home,env=env,stdin=subprocess.DEVNULL,
                                      capture_output=True,text=True,timeout=20)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertTrue((outside/f"Original ({run})/Mastheads/032-Chicago.png").exists())
            self.assertEqual((first/"keep.txt").read_text(),"keep")
            self.assertEqual(art.workspace_paths(root),[outside])
            decoy=outside/"Original (2)"/"Replacements"
            decoy.mkdir()
            (decoy/"Ignore.png").write_bytes(b"not a PNG")
            self.assertEqual(art.assemble(root)["franchise-newspaper-art"]["archives"],{})
            real=outside/"Replacements"/"Subfolder"
            real.mkdir(parents=True)
            with Image.open(outside/"Original (3)/Mastheads/032-Chicago.png") as source:
                image=source.convert("RGBA")
            image.putpixel((3,3),(255,0,0,255))
            image.save(real/"032-Chicago.png")
            with contextlib.redirect_stdout(io.StringIO()):
                art.stage(root,True)
            self.assertEqual(set(art.catalog_packages(root)),{"franchise-newspaper-art"})

    def test_local_shortcuts_and_interactive_root_menu(self):
        with tempfile.TemporaryDirectory(prefix="Madden Export Shortcuts ",dir=ROOT/art.BUILD_DATA) as tmp:
            home=Path(tmp)
            root=home/"Repo With Spaces"/"Artwork";root.mkdir(parents=True)
            shutil.copytree(ROOT/"_Tools",root/"_Tools")
            data=art.read_json(ROOT/art.INDEX)
            mids=["controller-artwork","franchise-newspaper-art"]
            data["packs"]={mid:data["packs"][mid] for mid in mids}
            (root/art.INDEX).write_bytes(art.dump(data))
            for mid in mids:
                index=root/data["packs"][mid]["index"]
                index.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(ROOT/data["packs"][mid]["index"],index)
                shutil.copytree(art.stock_dir(ROOT,mid),art.stock_dir(root,mid))
            shutil.copy2(ROOT/"Export Originals.cmd",root/"Export Originals.cmd")
            env={k:v for k,v in os.environ.items() if k.upper()!="MADDEN_ARTWORK_ROOT"}
            def run(path,*args,stdin=""):
                result=subprocess.run(["cmd.exe","/d","/c","call",str(path),*args],cwd=home,env=env,
                                      input=stdin,capture_output=True,text=True,timeout=30)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                return result.stdout
            xbox=root/"Controller/Xbox/_Export Xbox Originals.cmd"
            newspaper=root/"Franchise/Newspaper/_Export Newspaper Originals.cmd"
            for path in (xbox,newspaper):
                shutil.copy2(ROOT/path.relative_to(root),path)
            before={mid:(root/data["packs"][mid]["index"]).read_bytes() for mid in mids}
            run(xbox,"Receiver-A.png")
            self.assertTrue((xbox.parent/"Original/Receiver-A.png").is_file())
            run(xbox,stdin='\n')
            self.assertEqual(len(list((xbox.parent/"Original (2)").rglob("*.png"))),
                             len(art.artwork_index(root)["packs"][mids[0]]["textures"]))
            run(newspaper,"032-Chicago.png")
            self.assertTrue((newspaper.parent/"Original/Mastheads/032-Chicago.png").is_file())
            out=run(root/"Export Originals.cmd",stdin='1\nReceiver-B.png\n')
            self.assertIn("Xbox Controller Artwork",out)
            self.assertTrue((root/"ExportOriginals/Receiver-B.png").is_file())
            run(root/"Export Originals.cmd","franchise-newspaper-art")
            self.assertEqual(len(list((root/"ExportOriginals/franchise-newspaper-art").rglob("*.png"))),
                             len(art.artwork_index(root)["packs"]["franchise-newspaper-art"]["textures"]))
            outside=home/"External Workspace";outside.mkdir()
            env["MADDEN_ARTWORK_ROOT"]=str(root)
            for path,filename in ((xbox,"Receiver-A.png"),(newspaper,"032-Chicago.png")):
                copy=outside/path.name;shutil.copy2(path,copy)
                run(copy,filename)
            self.assertTrue((outside/"Original/Receiver-A.png").exists())
            self.assertTrue((outside/"Original (2)/Mastheads/032-Chicago.png").exists())
            self.assertEqual({mid:(root/data["packs"][mid]["index"]).read_bytes() for mid in mids},before)
            print("Root interactive and arguments; local/copy Xbox and newspaper shortcuts passed with spaces and stable indexes.")


class CentralIndex(unittest.TestCase):
    def test_export_merges_without_losing_unrelated_entries(self):
        with tempfile.TemporaryDirectory(prefix="Madden-Art-Index-",dir=ROOT/art.BUILD_DATA) as tmp:
            root=Path(tmp)
            shutil.copy2(ROOT/art.INDEX,root/art.INDEX)
            for ref in art.read_json(ROOT/art.INDEX)["packs"].values():
                index=root/ref["index"];index.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(ROOT/ref["index"],index)
                for rel in art.read_json(index).get("subIndexes",[]):
                    sub=root/rel;sub.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/rel,sub)
            data=art.artwork_index(root)
            mid="franchise-newspaper-art"
            pack=data["packs"][mid]
            before=pack["textures"]
            row={**before[0],"file":"Story Images/999-Synthetic.png","member":999,
                 "description":"Synthetic add-only lookup fixture"}
            art.register_export(root,mid,{**pack,"textures":[row]})
            result=art.artwork_index(root)["packs"]
            self.assertEqual(len(result[mid]["textures"]),len(before)+1)
            self.assertEqual(result["controller-artwork"],data["packs"]["controller-artwork"])
            self.assertEqual(result[mid]["textures"][-1],row)
            with self.assertRaisesRegex(ValueError,"review the migration"):
                art.register_export(root,mid,{**pack,"textures":[{**row,"file":"renamed.png"}]})


if __name__=="__main__":
    unittest.main()
