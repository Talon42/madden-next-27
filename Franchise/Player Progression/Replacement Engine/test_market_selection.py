"""Regression tests for archive-aware roles and paired conditional market selection.

From Madden Mods:
python -B "Franchise/Player Progression/Replacement Engine/test_market_selection.py"

No saves, game install, or cache files are written.
"""
import json
import os
from pathlib import Path
import sys
import unittest

import numpy as np

native=Path(__file__).resolve().parent.parent/'Native Research'
sys.path.insert(0,str(native))
# Native research resolves read-only game/template paths relative to its folder.
original=Path.cwd()
try:
    os.chdir(native)
    import joint_feedback as F
finally:
    os.chdir(original)


class MarketSelectionTests(unittest.TestCase):
    def setUp(self):
        self.rows=np.zeros((16,F.F+len(F.A)),dtype=np.int32)
        r=self.rows
        r[:,F.Y]=2027
        r[:,F.UID]=np.arange(len(r))
        r[:,F.POS]=np.repeat([0,1],8)
        r[:,F.TG]=1009
        r[::3,F.TG]=1
        r[:,F.G]=r[:,F.POS]
        r[:,F.OV]=80
        r[:,F.AGE]=25
        r[:,F.EXP]=2
        self.models={True:(np.array([.5]),np.array([.8]))}
        self.rookie=(self.features,np.array([.4]))
        self.contracts={(g,q,a):(1,40) for g in range(17)
                        for q in range(6) for a in range(3)}
        self.slots={(t,p):1 for t in [0,1,2] for p in [0,1]}

    @staticmethod
    def features(rows,*args):
        return np.ones((len(rows),1))

    def choose(self,rows=None,seed=1,pool=12,slots=None,**kwargs):
        return F.choose(self.rows if rows is None else rows,
                        self.slots if slots is None else slots,
                        self.models,self.rookie,self.contracts,
                        np.random.default_rng(seed),pool,self.features,**kwargs)

    def test_optional_regime_probability_and_no_fa_restoration(self):
        def low(prior,aged,pr,av):
            return np.full(len(pr),.05),np.full(len(av),.1)
        base={};off={}
        self.choose(pool=16,paired_seed=(9,2028),pool_by_position={0:8,1:8},probability_override=low,diagnostics=base)
        r,_,_=self.choose(pool=16,paired_seed=(9,2028),pool_by_position={0:8,1:8},probability_override=low,restore_fa=False,diagnostics=off)
        self.assertGreater(base['forced_pool'],0)
        self.assertEqual(off['forced_pool'],0)
        self.assertEqual(off['selected_fa_restored'],0)
        self.assertEqual(off['pool_shortfall'],16-len(r))
        self.assertEqual(off['selected_club'],6)
        self.assertEqual(off['selected_fa_unforced'],off['selected_fa'])
    def test_archive_room_identity(self):
        r=self.rows[:4].copy()
        r[:,F.TG]=1
        r[:,F.DEP]=[0,1,0,1]
        r[:,F.OV]=[85,75,83,78]
        self.assertEqual(len(list(F.rooms(r))),1)
        keys=np.array([0,0,1,1])
        self.assertEqual(len(list(F.rooms(r,keys))),2)
        d={}
        weights=F.fit_roles(r,archive_ids=keys,diagnostics=d)
        self.assertEqual(d['eligible_rooms'],2)
        self.assertEqual(d['eligible_players'],4)
        self.assertEqual(d['eligible_pairs'],2)
        self.assertEqual(len(weights),17)

    def test_keyed_draw_domains(self):
        ids=np.arange(100000)
        for event in range(1,5):
            u=F.paired_uniform((1,2028),ids,event)
            self.assertTrue(np.all((u>0)&(u<1)))
            self.assertLess(abs(u.mean()-.5),.005)
            np.testing.assert_array_equal(
                u[:100],F.paired_uniform((1,2028),ids[:100],event))
        self.assertNotEqual(F.paired_uniform((1,2028),1,2),
                            F.paired_uniform((1,2028),2,1))

    def test_pairing_reorder_and_unrelated_positions(self):
        a=self.choose(paired_seed=(5,2028))
        b=self.choose(self.rows[::-1],seed=999,paired_seed=(5,2028))
        np.testing.assert_array_equal(a[0],b[0])
        self.assertEqual(a[1:],b[1:])
        changed=self.rows.copy()
        changed[8:,F.UID]+=1000
        c=self.choose(changed,paired_seed=(5,2028))
        club0=lambda z:z[(z[:,F.TG]<32)&(z[:,F.POS]==0)]
        np.testing.assert_array_equal(club0(a[0]),club0(c[0]))

    def test_conditional_position_pool_and_explicit_shortage(self):
        d={}
        a=self.choose(pool=100,paired_seed=(5,2028),
                      pool_by_position={0:3,1:12},diagnostics=d)
        self.assertEqual(len(a[0]),11)
        self.assertEqual(d['pool_shortfall'],4)
        self.assertEqual(d['pool_positions'][0]['selected_available'],3)
        self.assertEqual(d['pool_positions'][1]['selected_available'],8)
        self.assertEqual(d['selected_club'],6)
        pos=d['pool_positions'].values()
        for key,total in [('unfilled_pool','pool_shortfall'),
                          ('forced_pool','forced_pool'),
                          ('trimmed_pool','trimmed_pool'),
                          ('forced_club','forced_club'),
                          ('selected_available','selected_available')]:
            self.assertEqual(sum(v[key] for v in pos),d[total])
        self.assertEqual(sum(g['n'] for g in d['groups']),d['n'])
        self.assertEqual(sum(g['selected_club'] for g in d['groups']),6)
        json.dumps(d,allow_nan=False)
        b=self.choose(self.rows[::-1],seed=999,pool=100,paired_seed=(5,2028),
                      pool_by_position={0:3,1:12})
        np.testing.assert_array_equal(a[0],b[0])

    def test_legacy_pool_and_insufficient_club_supply(self):
        self.assertEqual(len(self.choose()[0]),12)
        with self.assertRaisesRegex(ValueError,'fewer available candidates'):
            self.choose(self.rows[3:],slots={(0,0):6},
                        pool_by_position={0:6,1:8})


if __name__=='__main__':
    unittest.main()
