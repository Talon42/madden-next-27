"""Exercise the full-table workflow using archive copies only, never an install."""
import csv
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import database_tables as db

ROOT=Path(__file__).resolve().parents[1]

class WorkspaceTest(unittest.TestCase):
    @unittest.skipUnless((ROOT/"Build Data"/"Seed").exists(),"Checked archive seeds not available")
    def test_one_coach_age_and_drift(self):
        with tempfile.TemporaryDirectory(prefix="madden-db-table-test-") as d:
            sandbox=Path(d)
            source=sandbox/"Database";source.mkdir()
            destination=sandbox/"ArchiveCopies";destination.mkdir()
            shutil.copy2(ROOT/"_tables.json",source)
            shutil.copytree(ROOT/"Build Data"/"Seed",source/"Build Data"/"Seed")
            meta,names=db.registry(source)
            for name in names:
                path,index,table=names[name]
                payload=db.export_csv((source/"Build Data"/"Seed"/path).read_bytes(),index,table)
                with (source/name).open("x",encoding="utf-8-sig",newline="") as f:f.write(payload)
            originals={}
            for path in db.PATHS.values():
                originals[path]=(source/"Build Data"/"Seed"/path).read_bytes()
                p=destination/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(originals[path])
            p=source/"TEMPLATES.COCH.csv"
            with p.open("r",encoding="utf-8-sig",newline="") as f:
                reader=csv.DictReader(f);rows=list(reader);headers=reader.fieldnames
            rows[0]["CAGE"]=str(int(rows[0]["CAGE"])+1)
            with p.open("w",encoding="utf-8-sig",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=headers);writer.writeheader();writer.writerows(rows)
            # This test directory has only archive data, not an executable.
            with patch.object(db,"game_closed"),patch.object(db,"validate_game"):
                db.test_import(source,destination,True,"no-sync")
                _,built,_,diff=db.compile_tables(source)
                self.assertEqual([(k,[c.column for c in v]) for k,v in diff.items()],
                                 [("TEMPLATES.COCH.csv",["CAGE"])])
                for key,data in built.items():
                    self.assertEqual((destination/key).read_bytes(),data)
                    if key!=db.PATHS["TEMPLATES"]:self.assertEqual(data,originals[key])
                [restore]=list((source/"Backup").glob("*/data0/DB_TEMPLATES.dat"))
                self.assertRegex(restore.parents[1].name,r"^\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}-\d{6}$")
                self.assertEqual(restore.read_bytes(),originals[db.PATHS["TEMPLATES"]])
                db.test_import(source,destination,True,"no-sync")  # idempotent, no second write
                [marker]=list((source/"Build Data"/"Test Imports").glob("*/last.json"))
                self.assertTrue(marker.is_file())
                changed=destination/db.PATHS["STREAM"]
                changed.write_bytes(originals[db.PATHS["STREAM"]]+b"drift")
                with self.assertRaisesRegex(ValueError,"Unexpected changes"):
                    db.test_import(source,destination,True,"no-sync")

if __name__=="__main__":
    unittest.main()
