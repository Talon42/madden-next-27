"""Test cross-copy review against pinned seed archives; never write to an install."""
import csv
import io
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import database_tables as db
import table_sync as sync


class SyncDecisionTests(unittest.TestCase):
    def test_only_one_edit_can_propagate(self):
        a = sync.Cell("a",0,"AGE",44,45)
        b = sync.Cell("b",0,"AGE",44,44)
        self.assertEqual(sync.classify("test",(a,b),False,{}).winner,45)
        self.assertFalse(sync.classify("test",(a,sync.Cell("b",0,"AGE",44,46)),False,{}).safe)
        self.assertFalse(sync.classify("test",(a,b),True,{}).safe)
        self.assertFalse(sync.classify("test",(a,sync.Cell("b",0,"AGE",43,43)),False,{}).safe)
        self.assertFalse(sync.classify("test",(a,),False,{},"unmatched key").safe)
        self.assertEqual(sync.classify("test",(a,b),False,{"test":45}).winner,44)


@unittest.skipUnless((db.ROOT/"Build Data/Seed").exists(),"Checked archive seeds not available")
class ArchiveSyncTests(unittest.TestCase):
    def test_review_cancel_no_sync_and_sync_across_real_copies(self):
        with tempfile.TemporaryDirectory(prefix="madden-sync-test-") as temp:
            root=Path(temp)/"Database"
            root.mkdir()
            shutil.copy2(db.ROOT/"_tables.json",root)
            shutil.copytree(db.ROOT/"Build Data/Seed",root/"Build Data/Seed")
            _,names=db.registry(root)
            seeds={p:(root/"Build Data/Seed"/p).read_bytes() for p in db.PATHS.values()}
            for name,(path,offset,table) in names.items():
                with (root/name).open("w",encoding="utf-8-sig",newline="") as f:
                    f.write(db.export_csv(seeds[path],offset,table))

            def change(name,key,value,field,increment):
                p=root/name
                with p.open(encoding="utf-8-sig",newline="") as f:
                    reader=csv.DictReader(f)
                    rows=list(reader)
                    header=reader.fieldnames
                [row]=[r for r in rows if r[key]==str(value)]
                row[field]=str(int(row[field])+increment)
                with p.open("w",encoding="utf-8-sig",newline="") as f:
                    w=csv.DictWriter(f,fieldnames=header)
                    w.writeheader()
                    w.writerows(rows)
                return int(row[field])

            coach="TEAMS.CHI.COCH.csv"
            pp,mm,tt=names[coach]
            coach_row=db.read_table(seeds[pp],mm,tt).rows[0]
            player="TEAMS.CHI.PLAY.csv"
            pp,mm,tt=names[player]
            player_row=db.read_table(seeds[pp],mm,tt).rows[0]
            want_age=change(coach,"CCID",coach_row["CCID"],"CAGE",1)
            delta=1 if player_row["PSPD"]<98 else -1
            want_speed=change(player,"PGID",player_row["PGID"],"PSPD",delta)
            with patch("sys.stdout",new_callable=io.StringIO) as output:
                with patch("builtins.input",side_effect=["2","3"]):
                    with self.assertRaisesRegex(ValueError,"Cancelled"):
                        db.prepare_tables(root,False,None)
                self.assertIn("Proposed shared value", output.getvalue())
                self.assertFalse((root/"Build Data"/sync.JOURNAL).exists())
                candidate=db.prepare_tables(root,True,"no-sync")
                self.assertFalse(candidate[4])
                self.assertNotIn("TEMPLATES.COCH.csv",candidate[3])
                candidate=db.prepare_tables(root,True,"sync")
                _,result,_,_,overlay,journal,hashes=candidate
                self.assertEqual(set(overlay),{"STREAM.COCH.csv","TEMPLATES.COCH.csv","TEMPLATES.PLAY.csv"})

                def lookup(name,key,value,field):
                    path,member,table=names[name]
                    [r]=[r for r in db.read_table(result[path],member,table).rows if r[key]==value]
                    return r[field]

                for name in ("TEMPLATES.COCH.csv","STREAM.COCH.csv",coach):
                    self.assertEqual(lookup(name,"CCID",coach_row["CCID"],"CAGE"),want_age)
                for name in ("TEMPLATES.PLAY.csv",player):
                    self.assertEqual(lookup(name,"PGID",player_row["PGID"],"PSPD"),want_speed)
                original=(root/"STREAM.COCH.csv").read_bytes()
                sync.commit_csvs(root,overlay,journal,hashes)
                [before]=list((root/"Backup").glob("*/CSV/STREAM.COCH.csv"))
                self.assertRegex(before.parents[1].name,r"^\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}-\d{6}$")
                self.assertEqual(before.read_bytes(),original)
                self.assertFalse(db.prepare_tables(root,True,"sync")[4])
                next_age=change("TEMPLATES.COCH.csv","CCID",coach_row["CCID"],"CAGE",1)
                _,result,_,_,overlay,_,_=db.prepare_tables(root,True,"sync")
                self.assertEqual(set(overlay),{"TEAMS.CHI.COCH.csv","STREAM.COCH.csv"})
                self.assertEqual(lookup(coach,"CCID",coach_row["CCID"],"CAGE"),next_age)
                change("STREAM.COCH.csv","CCID",coach_row["CCID"],"CAGE",2)
                with self.assertRaisesRegex(ValueError,"Unresolved sync"):
                    db.prepare_tables(root,True,"sync")