"""Deterministic synthetic checks for read-only veteran economics diagnostics."""
import unittest
from contract_economics import (
    coherent, decompose, effective_charge, metrics, renewal_kind, summarize, renewal_cell_rows, extension_route
)

from native_finance_trace_plan import min_hit_for_floor

def player(**changes):
    result = dict(PGID=10, POID=30, PFNA="Test", PLNA="Player", PHGT=72,
                  PCOL=3, PAGE=25, PYRP=4, PPOS=0, POVR=80, TGID=1,
                  PDRO=1, PDPI=1, PCON=4, PCYL=3, PTSA=1000, PSBO=200,
                  PCSA=250)
    for i, value in enumerate((150,200,250,200,0,0,0)):
        result[f"PSA{i}"] = value
        result[f"PSB{i}"] = 50 if i < 4 else 0
    result.update(changes)
    return result

class EconomicsTest(unittest.TestCase):
    def test_schedule_and_vintage(self):
        p = player()
        s = dict(year=2030, cap=400_000_000, ir=set())
        row = metrics(p, s, {2029: 377_358_491})
        self.assertFalse(row['slot_error'])
        self.assertAlmostEqual(row['hit_pct'], 0.625)
        self.assertAlmostEqual(row['aav_now_pct'], 0.625)
        self.assertAlmostEqual(row['aav_vintage_pct'], 0.6625, places=6)
        self.assertEqual(row['next_scheduled_hit_usd'], 3_000_000)
        self.assertAlmostEqual(row['next_scheduled_pct_current'], 0.75)
        self.assertIsNone(metrics(p,s,{})['aav_vintage_pct'])

    def test_ir_relief_team_specific(self):
        p = player()
        self.assertEqual(effective_charge(p,{(1,10)}),0)
        self.assertEqual(effective_charge(p,{(2,10)}),250)

    def test_first_drafted_renewal_and_ambiguous_reset(self):
        prior=player(PYRP=3,PCYL=1,PAGE=24)
        p=player(PCYL=4)
        self.assertTrue(coherent(prior,p))
        self.assertEqual(renewal_kind(prior,p,2030),'first_drafted_renewal_proxy')
        self.assertEqual(renewal_kind(player(PCYL=3),p,2030),'ambiguous_reset')
        self.assertFalse(coherent(prior,player(PAGE=34)))

    def test_decomposition_preserves_unmatched(self):
        a=[dict(pos='QB',effective_pct=2),dict(pos='WR',effective_pct=1)]
        b=[dict(pos='QB',effective_pct=3),dict(pos='TE',effective_pct=1)]
        d=decompose(a,b,['pos'],ly=1,ry=1)
        self.assertAlmostEqual(d['delta_pp'],1/32)
        self.assertAlmostEqual(d['within_cell_price_pp'],1/32)
        self.assertEqual(d['overlap_open_n'],1)
        self.assertEqual(d['overlap_late_n'],1)
        self.assertEqual(d['unmatched_composition_pp'],0)

    def test_renewal_cell_period_denominators(self):
        p=player(PCYL=4)
        rows=[]
        for year in (2026,2027,2030,2031,2035,2036,2040):
            row=metrics(p,dict(year=year,cap=400_000_000,ir=set()),{year:400_000_000})
            row.update(year=year,event='expiring_incumbent',next_scheduled_pct_next_year=None)
            rows.append(row)
        cells={r['period']:r for r in renewal_cell_rows(rows)}
        self.assertEqual(set(cells),{'early','mid','late'})
        self.assertEqual(sum(r['n'] for r in cells.values()),6)
        self.assertAlmostEqual(cells['early']['players_per_club'],2/32/4)
        self.assertAlmostEqual(cells['late']['players_per_club'],2/32/5)
        self.assertAlmostEqual(cells['late']['cap_contribution_pp'],2*rows[-1]['effective_pct']/32/5)

    def test_native_bound_uses_all_terms(self):
        bounds=min_hit_for_floor(93)
        self.assertEqual([r['overall_bound'] for r in bounds],[93,83,74,66,59,53,48])
        self.assertTrue(all(r['overall_bound']>47 for r in bounds))
        self.assertEqual(min(x['overall_bound'] for x in min_hit_for_floor(94)),48)
        
    def test_early_extension_scheduled_next(self):
        p=player(PFHO=0,PCPH=1,PLPL=90,PIMP=75)
        q=player(PCYL=4,PCSA=270)
        bounds=extension_route(p,q)
        self.assertTrue(bounds['savings_vs_scheduled_next'])
        self.assertFalse(bounds['savings_both_slots'])
        self.assertFalse(bounds['remaining_under_half_after_rollover'])
        
    def test_empty_summary(self):
        d=summarize([])
        self.assertEqual(d['n'],0)
        self.assertIsNone(d['mean_aav_vintage_pct'])

if __name__=='__main__':
    unittest.main()
