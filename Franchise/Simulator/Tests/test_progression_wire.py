"""Synthetic wire tests independent of historical archive availability."""
from pathlib import Path
import struct,tempfile,sys,unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"Tools"))
import progression_wire as w
import full_simulator as full
import paired_experiment as pair
D=full.HERE.parent/"Build Output"
D.mkdir(exist_ok=True)

def legacy_fixture():
    save=b"synthetic native save for wire-only tests"
    prefix=bytearray(w.HEADER+2*w.STATE)
    struct.pack_into('<8sQQiiiI',prefix,0,w.V2,w.save_hash(save),123,3,2,4,2)
    prefix[-4:]=b'ABCD'
    return save,bytes(prefix)+struct.pack('<Q',w.fnv(prefix))
def mk(raw,year=-1,kind=0,rows=(),*,dh=None,ds=None,res=0,magic=w.DISPLAY):
    base=bytearray(raw[:-8]);base[:8]=w.V3
    base+=struct.pack('<Q',w.fnv(base))
    _,h,seed,*_=struct.unpack_from('<8sQQiiiI',base)
    suffix=struct.pack('<8sQQiIII',magic,h if dh is None else dh,seed if ds is None else ds,year,kind,len(rows),res)+b''.join(struct.pack('<4i20B',*row) for row in rows)
    return bytes(base)+suffix+struct.pack('<Q',w.fnv(suffix))
def mutate(raw,idx,val,*,part='display'):
    x=bytearray(raw);x[idx]=val
    if part=='display':
        end=w.parse(raw).mechanical_end
        struct.pack_into('<Q',x,len(x)-8,w.fnv(x[end:-8]))
    return bytes(x)

class WireTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.save,cls.old=legacy_fixture();cls.h=w.save_hash(cls.save)
        cls.rows=[(i,i,-25,-1,*([50]*20)) for i in range(1200)]
        cls.empty=mk(cls.old)
        cls.complete=mk(cls.old,3,1,cls.rows)
    def test_versions(self):
        for new,v in ((self.old,w.V2),(self.empty,w.V3),(self.complete,w.V3)):
            q=w.parse(new,self.h,v)
            self.assertTrue(full._valid_progression_ledger(new,self.h,v))
            self.assertEqual(self.old[8:-8],new[8:q.mechanical_end-8])
        self.assertIsNone(w.parse(self.old).display)
        self.assertEqual(w.parse(self.empty).display.year,-1)
        self.assertEqual(len(w.parse(self.complete).display.rows),1200)
        v1=bytearray(self.old[:-8]);v1[:8]=w.V1;v1+=struct.pack('<Q',w.fnv(v1));self.assertTrue(full._valid_progression_ledger(v1,self.h,w.V1))
        self.assertFalse(full._valid_progression_ledger(self.complete,self.h,w.V2))
    def test_corruption(self):
        q=w.parse(self.complete);d=q.mechanical_end
        bad=[self.old+b'X',self.complete[:-1],self.complete+b'X',self.empty[:-8],
             mutate(self.complete,8,1,part='none'),mutate(self.complete,d+4,0),
             mutate(self.complete,d+8,1),mutate(self.complete,d+16,1),
             mk(self.old,3,1,self.rows,res=1),mk(self.old,3,3,self.rows),
             mk(self.old,-1,1,self.rows),mk(self.old,3,0,self.rows),
             mk(self.old,3,1,self.rows[:-1]),mk(self.old,3,1,self.rows+[self.rows[0]]),
             mk(self.old,3,1,[(-1,*self.rows[0][1:])]+self.rows[1:]),
             mk(self.old,3,1,[(0,65536,*self.rows[0][2:])]+self.rows[1:]),
             mk(self.old,3,1,[(0,0,-100,*self.rows[0][3:])]+self.rows[1:]),
             mk(self.old,3,1,[(0,0,-25,99,*self.rows[0][4:])]+self.rows[1:]),
             mk(self.old,3,1,[(*self.rows[0][:-1],100)]+self.rows[1:])]
        for i,x in enumerate(bad):self.assertFalse(full._valid_progression_ledger(x,self.h),i)
        self.assertFalse(full._valid_progression_ledger(self.complete,self.h^1))
    def test_visual_successor_exact_runtime_and_receipt_pin(self):
        from types import SimpleNamespace
        dll='92a3c3de5233878e4430847283233a108560fa75dda591609dd4de4260ecbaab'
        receipt='97fbc0d365f59b7a00cfab8c449541c69d5b5510de6be284e2009762e354fb51'
        with tempfile.TemporaryDirectory(dir=D) as root:
            g=Path(root)
            (g/'MaddenMods.dll').write_bytes(b'fixture')
            rp=g/'madden05-build.json'
            rp.write_bytes(b'fixture')
            def match(f,_):
                return SimpleNamespace(hexdigest=lambda: dll if Path(f.name).name=='MaddenMods.dll' else receipt)
            with patch.object(w.hashlib,'file_digest',side_effect=match):
                self.assertEqual(w.live_runtime_version(g),w.V3)
                self.assertEqual(w.live_runtime_version(g,'NPRT003'),w.V3)
                with self.assertRaisesRegex(ValueError,'ledger version mismatch'):
                    w.live_runtime_version(g,'NPRT002')
                rp.unlink()
                with self.assertRaisesRegex(ValueError,'missing pinned runtime receipt'):
                    w.live_runtime_version(g)
            rp.write_bytes(b'wrong')
            def mismatch(f,_):
                return SimpleNamespace(hexdigest=lambda: dll if Path(f.name).name=='MaddenMods.dll' else '0'*64)
            with patch.object(w.hashlib,'file_digest',side_effect=mismatch):
                with self.assertRaisesRegex(ValueError,'ledger receipt mismatch'):
                    w.live_runtime_version(g)

    def test_paths(self):
        with tempfile.TemporaryDirectory(dir=D) as root:
            parent=Path(root);live=parent/'Saved';live.mkdir();(parent/'Progression').mkdir()
            f=live/'Demo.fra';f.write_bytes(self.save)
            short,long,legacy=w.companion_names(f);long.write_bytes(self.old);short.write_bytes(self.complete)
            self.assertEqual(full.progression_path(f,w.V3),short)
            self.assertEqual(full.progression_path(f,w.V2),long)
            self.assertEqual(full.read_progression_ledger(f,self.save,True,w.V3),self.complete)
            self.assertEqual(full.read_progression_ledger(f,self.save,True,w.V2),self.old)
            with self.assertRaises(ValueError):w.archive_companion(f)
            long.unlink();self.assertEqual(w.archive_companion(f),short)
            archive=parent/'Archive';archive.mkdir()
            s=archive/'Reg2026.fra'
            self.assertEqual(full.progression_path(s,w.V3,write=True).name,'Reg2026.progression')
            self.assertEqual(full.progression_path(s,w.V2,write=True).name,'Reg2026.fra.progression')
            for v,n in [('NPRT002','Demo.fra.progression'),('NPRT003','Demo.progression')]:
                plan={'arms':{'parent':{'slot':'Demo'}},'seed':{'ledger_version':v}}
                self.assertEqual(pair.branch_files(parent,plan,'parent')[1].name,n)
if __name__=='__main__':unittest.main()
