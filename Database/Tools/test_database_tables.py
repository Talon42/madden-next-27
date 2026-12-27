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


class NamedPlaybookGuardTest(unittest.TestCase):
    @unittest.skipUnless((ROOT/"Build Data/Seed").exists(),"Checked archive seeds not available")
    def test_mirrors_controller_and_immutable_assignment(self):
        import io
        import runpy
        import hashlib
        import sys
        from table_codec import export_csv, import_csv
        from table_sync import locate_groups, classify
        repo=ROOT.parent
        sys.path.insert(0,str(repo/"Rosters"))
        mod=runpy.run_path(str(repo/"Installer_Source/Stage-DatabasePayload.py"))
        labels=mod["load"](repo/"Controller Config/Tools/Make-PlayCallLabels.py","teacher_labels")
        stock=(repo/"Borderless Window/Game/data0/DB_TEMPLATES.dat").read_bytes()
        controller=labels.build(stock,physical_xidi=True)
        self.assertEqual(hashlib.sha256(controller).hexdigest(),mod["CTRL"])
        # Name changes are presentation only, and the identical edit on both
        # physical mirrors composes with the entire stock controller member.
        seed=(ROOT/"Build Data/Seed/data0/DB_TEMPLATES.dat").read_bytes()
        def modify(blob,member,table,field,value,row):
            records=list(csv.DictReader(io.StringIO(export_csv(blob,member,table))))
            records[row][field]=value
            out=io.StringIO()
            w=csv.DictWriter(out,fieldnames=records[0].keys())
            w.writeheader();w.writerows(records)
            return import_csv(blob,member,table,out.getvalue())
        changed,diff=modify(seed,4,"PLAB","BNAM","CIN - Z.Taylor",1)
        with self.assertRaisesRegex(ValueError,"banks disagree"):
            mod["validate_controller_member"](controller,changed)
        combined,_=modify(changed,9,"PLAB","BNAM","CIN - Z.Taylor",1)
        mod["validate_controller_member"](controller,combined)
        names={f"TEMPLATES.PLAB.{i}.csv":("data0/DB_TEMPLATES.dat",i,"PLAB") for i in (4,9)}
        issues=list(locate_groups(names,{"data0/DB_TEMPLATES.dat":seed},
                                 {"data0/DB_TEMPLATES.dat":changed},{"TEMPLATES.PLAB.4.csv":diff}))
        self.assertEqual(len(issues),1)
        self.assertEqual(classify(*issues[0][:3],{},issues[0][3]).winner,"CIN - Z.Taylor")
        with self.assertRaisesRegex(ValueError,"identity"):
            modify(seed,4,"PLAB","BORD","7",1)
        bad,_=modify(combined,4,"PLAB","BNAM","Bad generic",0)
        bad,_=modify(bad,9,"PLAB","BNAM","Bad generic",0)
        with self.assertRaisesRegex(ValueError,"Invalid team playbook"):
            mod["validate_controller_member"](controller,bad)
        bad,_=modify(combined,4,"TTXT","MTXT","Unrelated edit",0)
        with self.assertRaisesRegex(ValueError,"Controller Config"):
            mod["validate_controller_member"](controller,bad)

if __name__=="__main__":
    unittest.main()
