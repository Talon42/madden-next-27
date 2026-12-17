from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from database_tables import finish_backup, make_backup

class BackupRetentionTests(unittest.TestCase):
    def test_keep_five_and_leave_named_and_pending(self):
        with TemporaryDirectory() as tmp:
            folder=make_backup(Path(tmp))
            parent=folder.parent
            names=[f"2005-08-01_12-00-{n:02d}-000000" for n in range(8)]
            for name in names:
                d=parent/name/"CSV"
                d.mkdir(parents=True)
                (d/"test.csv").write_text("rollback")
            pending=parent/"2005-08-01_12-00-08-000000"
            pending.mkdir()
            (pending/".writing").touch()
            manual=parent/"2005-08-01_12-00-09-000000-hand-labelled"
            manual.mkdir()
            finish_backup(folder)
            self.assertEqual({p.name for p in parent.iterdir()},
                             set(names[-4:])|{folder.name,pending.name,manual.name})
            self.assertFalse((folder/".writing").exists())

    def test_never_follow_symlink(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            outside=root/"outside"
            outside.mkdir()
            f=outside/"keep"
            f.write_text("data")
            folder=make_backup(root)
            parent=folder.parent
            old=parent/"2005-08-01_12-00-00-000000"
            old.mkdir()
            try:
                (old/"link").symlink_to(outside,target_is_directory=True)
            except OSError:
                self.skipTest("Symlinks unavailable")
            for n in range(1,6):
                (parent/f"2005-08-01_12-00-{n:02d}-000000").mkdir()
            finish_backup(folder)
            self.assertTrue((old/"link").is_symlink())
            self.assertEqual(f.read_text(),"data")
