"""Synthetic rule tests plus optional local archive checks."""
import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import finance as f


class Finance(unittest.TestCase):
    def test_scale(self):
        for old,new in [(0,0),(-20,-34),(-12,-20),(-28,-48),(160,272),(40,68),
                        (300,510),(60,102),(620,1054),(84,143)]:
            self.assertEqual(f.scale(old),new)
        self.assertEqual(f.rules('OSUI',dict(STUC=0,STUM=65516),{}),dict(STUC=0,STUM=-34))

    def test_curve(self):
        t=f.targets()
        for y in range(30):
            self.assertEqual(f.rules('SAYR',dict(SEYR=y),t),dict(SCIP=8,SLIP=8))
        floors=[f.rules('SAYP',dict(PYRP=y),t)['SMID'] for y in range(19)]
        self.assertEqual(floors,[885000,1005000,1075000,1145000]+[1215000]*3+[1300000]*12)

    def test_dirty(self):
        with TemporaryDirectory() as folder, patch.object(f,'BASE',Path(folder)):
            p=Path(folder)/next(iter(f.CFG['catalog']))
            p.parent.mkdir()
            with self.assertRaises(FileNotFoundError):
                f.catalog()
            p.write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError,'Unknown manifest'):
                f.catalog()

    @unittest.skipUnless(f.BASE.exists(),'Requires local Schedule candidate')
    def test_repeat(self):
        files,log=f.catalog()
        self.assertEqual((files,log),f.catalog())
        self.assertEqual(len(log),3606)
        for k,pin in f.CFG['outputs'].items():
            self.assertEqual(f.digest(files[k]),pin)


if __name__=='__main__':
    unittest.main()
