"""Synthetic controller-art changes; use archive copies, never a game install."""
import contextlib
import io
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
import artwork_pipeline as art
import controller_art as ctrl

REL=Path("Controller/Xbox")

@unittest.skipUnless(art.stock_dir(art.ART,"controller-artwork").exists(),"Approved controller inputs are local")
class ControllerArtTest(unittest.TestCase):
    def test_default_stage_retains_existing_raw_receivers(self):
        with tempfile.TemporaryDirectory(prefix="Madden-Controller-Raw-",dir=art.ART/art.BUILD_DATA) as tmp:
            home=Path(tmp)/"Artwork"
            pack=home/REL
            shutil.copytree(art.ART/REL,pack,ignore=shutil.ignore_patterns("_Research","Glyphs","Xbox-Glyphs-1.0"))
            (home/art.INDEX).write_bytes(art.dump({"schema":1,"packs":{"controller-artwork":art.artwork_index(art.ART)["packs"]["controller-artwork"]}}))
            shutil.copytree(art.stock_dir(art.ART,"controller-artwork"),art.stock_dir(home,"controller-artwork"))
            self.assertEqual(art.assemble(home)["controller-artwork"]["archives"],{})
            from export_originals import export
            export(home,"controller-artwork")
            face=pack/"Replacements/Receiver-A.png"
            with Image.open(pack/"Original/Receiver-A.png") as src:
                im=src.convert("RGBA")
            im.putpixel((1,1),(40,200,255,255));im.save(face)
            original=art.assemble(home)["controller-artwork"]
            raw=original["archives"][ctrl.RECEIVERS]
            self.assertEqual(ctrl.receiver_storage(raw,art)[2],0)
            with contextlib.redirect_stdout(io.StringIO()):
                art.stage(home,True)
                prior=art.catalog_packages(home)
                face.unlink()
                art.stage(home,True)
                self.assertEqual(art.catalog_packages(home),prior)
            self.assertEqual(art.assemble(home)["controller-artwork"]["archives"][ctrl.RECEIVERS],raw)
            (home/ctrl.CODEC5_APPROVAL).write_bytes(art.dump({"schema":1,"status":"trial"}))
            with self.assertRaisesRegex(ValueError,"native acceptance required"):
                art.assemble(home)

    def test_atlas_and_receivers_without_changing_other_art(self):
        with tempfile.TemporaryDirectory(prefix="Madden-Controller-Art-",dir=art.ART/art.BUILD_DATA) as tmp:
            root=Path(tmp)
            home=root/"Artwork"
            pack=home/REL
            shutil.copytree(art.ART/REL,pack,ignore=shutil.ignore_patterns("_Research","Glyphs","Xbox-Glyphs-1.0"))
            (home/art.INDEX).write_bytes(art.dump({"schema":1,"packs":{"controller-artwork":art.artwork_index(art.ART)["packs"]["controller-artwork"]}}))
            shutil.copytree(art.stock_dir(art.ART,"controller-artwork"),art.stock_dir(home,"controller-artwork"))
            self.assertEqual(art.assemble(home)["controller-artwork"]["archives"],{})
            # Only an explicit, isolated simulated native acceptance may migrate.
            (home/ctrl.CODEC5_APPROVAL).write_bytes(art.dump({"schema":1,"status":"approved-native-game-test",
                "stockSha256":ctrl.CATALOG_BASELINE[ctrl.RECEIVERS][1],
                "legacyApprovedSha256":ctrl.CATALOG_BASELINE[ctrl.RECEIVERS][2],
                "candidateSha256":ctrl.CODEC5_CANDIDATE_SHA256,"testEvidence":"isolated unit-test fixture only"}))
            migration=art.assemble(home)["controller-artwork"]
            self.assertEqual(set(migration["archives"]),{ctrl.RECEIVERS})
            packed=migration["archives"][ctrl.RECEIVERS]
            self.assertEqual(art.digest(packed),"ec568e9556edb6291e2d680ce72a6fe74f9ce75b1c45823d473d65231966168e")
            self.assertEqual(ctrl.receiver_storage(packed,art)[2],5)
            self.assertEqual(ctrl.receiver_bank(packed,art)[1],ctrl.receiver_bank(migration["install_stock"][ctrl.RECEIVERS],art)[1])
            atlas=pack/"Replacements/PlayCall-Badges.png"
            face=pack/"Replacements/Receiver-A.png"
            from export_originals import export
            export(home,"controller-artwork")
            for src,target,xy,rgba in ((atlas,atlas,(130,326),(255,35,80,255)),
                                       (pack/"Original/Receiver-A.png",face,(1,1),(40,200,255,255))):
                with Image.open(src) as im:
                    img=im.convert("RGBA")
                img.putpixel(xy,rgba)
                img.save(target)
            result=art.assemble(home)["controller-artwork"]
            self.assertEqual(set(result["archives"]),{ctrl.ATLAS,ctrl.RECEIVERS})
            self.assertEqual(result["archives"][ctrl.ATLAS],atlas.read_bytes())
            original=result["install_stock"][ctrl.RECEIVERS]
            off,bank,slots,palettes=ctrl.receiver_bank(original,art)
            new=result["archives"][ctrl.RECEIVERS]
            at,n,codec,expanded,_=ctrl.receiver_storage(new,art)
            self.assertEqual(codec,5)
            self.assertEqual(ctrl.replace_storage(original,new[at:at+n],codec,expanded,art),new)
            _,decoded,_,_=ctrl.receiver_bank(new,art,pinned=False)
            for palette in palettes:
                self.assertEqual(ctrl.sprite(decoded,slots[0],palette).getpixel((1,1)),(40,200,255,255))
                for i in range(1,len(slots)):
                    self.assertEqual(ctrl.sprite(decoded,slots[i],palette).tobytes(),
                                     ctrl.sprite(bank,slots[i],palette).tobytes())
            with contextlib.redirect_stdout(io.StringIO()):
                art.stage(home,True)
                packages=art.catalog_packages(home)
                pack_art=packages["controller-artwork"]
                self.assertEqual({op["type"] for op in pack_art[1]["operations"]},{"addFile","binaryDelta"})
                compose=runpy.run_path(str(art.REPO/"Installer_Source/Stage-DatabasePayload.py"))["compose_controller_art"]
                cfg=art.read_json(art.REPO/"Controller Config/mod.json")
                original_ops={o["target"]:dict(o) for o in cfg["operations"]}
                mods={"controller-config":("Controller Config",cfg,{})}
                compose(mods,pack_art)
                for op in mods["controller-config"][1]["operations"]:
                    if op["target"] not in ctrl.CATALOG_BASELINE:
                        self.assertEqual(op,original_ops[op["target"]])
                for target in ctrl.CATALOG_BASELINE:
                    [op]=[o for o in mods["controller-config"][1]["operations"] if o["target"]==target]
                    self.assertEqual(op["resultSha256"],art.digest(result["archives"][target]))
                    self.assertEqual(op["expectedSha256"],ctrl.CATALOG_BASELINE[target][1])
                game=root/"ArchiveCopies"
                for target,data in result["install_stock"].items():
                    p=game/target
                    p.parent.mkdir(parents=True,exist_ok=True)
                    p.write_bytes(data)
                with patch.object(art,"closed"),patch.object(art,"game_valid"):
                    art.test_import(home,game,True)
                self.assertEqual((game/ctrl.ATLAS).read_bytes(),atlas.read_bytes())
                self.assertEqual((game/ctrl.RECEIVERS).read_bytes(),new)

                # Clear the previous incoming art: committed atlas/A remain.
                atlas.unlink(); face.unlink()
                prior=art.catalog_packages(home)["controller-artwork"]
                art.stage(home,True)
                self.assertEqual(art.catalog_packages(home)["controller-artwork"],prior)
                with Image.open(pack/"Original/Receiver-B.png") as src:
                    b=src.convert("RGBA")
                b.putpixel((2,2),(255,80,20,255))
                b.save(pack/"Replacements/Receiver-B.png")
                with self.assertRaisesRegex(ValueError,"stale"):
                    art.catalog_packages(home)
                art.stage(home,True)
                second=art.assemble(home)["controller-artwork"]["archives"]
                self.assertEqual(second[ctrl.ATLAS],result["archives"][ctrl.ATLAS])
                _,oldbank,olds,oldpals=ctrl.receiver_bank(new,art,pinned=False)
                _,newbank,news,newpals=ctrl.receiver_bank(second[ctrl.RECEIVERS],art,pinned=False)
                for j in range(len(olds)):
                    if j!=1:
                        for pa,pb in zip(oldpals,newpals):
                            self.assertEqual(ctrl.sprite(oldbank,olds[j],pa).tobytes(),ctrl.sprite(newbank,news[j],pb).tobytes())
                (pack/"Replacements/Receiver-B.png").unlink()
                before=art.catalog_packages(home)["controller-artwork"]
                art.stage(home,True)
                self.assertEqual(art.catalog_packages(home)["controller-artwork"],before)
                art.committed.rollback(home,art)
                self.assertEqual(art.catalog_packages(home)["controller-artwork"],prior)


if __name__=="__main__":
    unittest.main()
