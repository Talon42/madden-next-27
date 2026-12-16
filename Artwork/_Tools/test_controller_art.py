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
    def test_atlas_and_receivers_without_changing_other_art(self):
        with tempfile.TemporaryDirectory(prefix="Madden-Controller-Art-") as tmp:
            root=Path(tmp)
            home=root/"Artwork"
            pack=home/REL
            shutil.copytree(art.ART/REL,pack,ignore=shutil.ignore_patterns("_Research","Glyphs","Xbox-Glyphs-1.0"))
            shutil.copy2(art.ART/art.INDEX,home/art.INDEX)
            shutil.copytree(art.stock_dir(art.ART,"controller-artwork"),art.stock_dir(home,"controller-artwork"))
            self.assertEqual(art.assemble(home)["controller-artwork"]["archives"],{})
            atlas=pack/"Replacements/PlayCall-Badges.png"
            face=pack/"Replacements/Receiver-A.png"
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
            self.assertEqual(new[:off],original[:off])
            self.assertEqual(new[off+len(bank):],original[off+len(bank):])
            for palette in palettes:
                self.assertEqual(ctrl.sprite(new[off:off+len(bank)],slots[0],palette).getpixel((1,1)),(40,200,255,255))
                for i in range(1,len(slots)):
                    self.assertEqual(ctrl.sprite(new[off:off+len(bank)],slots[i],palette).tobytes(),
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

if __name__=="__main__":
    unittest.main()
