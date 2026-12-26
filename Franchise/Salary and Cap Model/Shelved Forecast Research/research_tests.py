import unittest
from pathlib import Path
import sys

sys.path.insert(1,str(Path(__file__).resolve().parents[1]))

from data import read_run, opener_check, raw_schedule, club, first_drafted_contract, pricing_profiles, injury_eligibility
from research_forecast import load_config, original_rules
from model import Deal, Player, Rules, Empirical, grown, reprice_deal, replay, synthetic, observed_deal, player, availability_bounds


class FinanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshots=read_run('latest',4)
        cls.cfg=load_config(Path(__file__).with_name('research_config.json'))
        cls.rules=original_rules(cls.snapshots[0],cls.cfg)
        cls.empirical=Empirical(cls.snapshots,cls.rules)






    def test_seed_repeatability_and_candidate_isolation(self):
        args=(self.snapshots[0],self.rules,self.empirical,27,'drift',3)
        a=synthetic(*args); b=synthetic(*args)
        self.assertEqual(a,b)
        self.assertNotEqual(a,synthetic(self.snapshots[0],self.rules,self.empirical,28,'drift',3))
        other=Rules(self.snapshots[0],self.cfg,self.cfg['candidates']['opening_only'])
        self.assertLess(replay(self.snapshots,other,self.rules)[0][0]['usage'],a[0][0]['usage'])
        taper=Rules(self.snapshots[0],self.cfg,self.cfg['candidates']['elite_taper'])
        self.assertEqual(replay(self.snapshots,taper,self.rules)[0][0]['usage'],a[0][0]['usage'])




    def test_injury_bounds_and_reconciliation(self):
        self.assertEqual(injury_eligibility([{'INIR':1}]),'unavailable')
        self.assertEqual(injury_eligibility([{'INIR':0}]),'unknown')
        cfg=self.cfg|{'minimum_positions':{'QB':2},'minimum_roster':2}
        pool=[Player(i,0,70,2,24,eligibility=status) for i,status in enumerate(('available','unknown','unavailable'))]
        low,high,lo,hi,eligible_min,eligible_max=availability_bounds(pool,cfg)
        self.assertEqual((lo,hi,eligible_min,eligible_max),(0,1,1,2))
        from backtest import quantity_price, actual_components, phase_pair, reconcile, captured, current_rules
        origin,target=self.snapshots[2:4]
        pred=synthetic(origin,current_rules(origin,self.cfg,{},{}),self.empirical,27,'drift',2)[1]
        rows=reconcile(pred,captured(target,self.cfg),actual_components(origin,target,phase_pair(origin)),
                       'latest','test','before',27,target)
        self.assertEqual(len([r for r in rows if r['component']=='unmatched']),32)
        self.assertTrue(all(r['error_usd']==0 for r in rows if r['component']=='unmatched'))
        q,p=quantity_price(4,120,3,60)
        self.assertEqual(q+p,60)

    def test_schedule_commitments_and_hindsight(self):
        from schedule_forecast import commitments, commitment_forecast, route_diagnostic, hindsight_layers, forecast_layers
        from backtest import current_rules
        origin,target=self.snapshots[2:4]
        rules=current_rules(origin,self.cfg,{'veteran_base_multipliers':{'7':3}}, {})
        visible=commitments(origin)
        for k,p in origin.players.items():
            if not club(p) or p['PCYL']<=1:
                self.assertNotIn(k,visible); continue
            index=p['PCON']-p['PCYL']+1
            self.assertEqual(visible[k]['base_usd'],p[f'PSA{index}']*10000)
            self.assertEqual(visible[k]['bonus_usd'],p[f'PSB{index}']*10000)
        result=commitment_forecast(origin,rules)
        self.assertEqual(result[0]['player_cap_usd'],sum(v['hit_usd'] for v in visible.values()))
        self.assertEqual(result[0]['dead_usd'],sum(t['TCP1'] for t in origin.teams.values())*10000)
        self.assertEqual(commitment_forecast(origin,rules,2)[0]['dead_usd'],0)
        diag=route_diagnostic(origin,target,'latest','test')
        self.assertGreater(sum(x['route'].startswith('exact_') for x in diag),1000)
        self.assertTrue(all(x['exact_slot_error_usd']==0 for x in diag if x['route'].startswith('exact_')))
        self.assertTrue(all(r['unmatched_usd']==0 for r in hindsight_layers(origin,target,diag,'latest','test')))
        self.assertTrue(all(r['unmatched_usd']==0 for r in forecast_layers(origin,result,'latest','test','commitments',0)))

    def test_schedule_linked_model_layers(self):
        from schedule_forecast import survival_errors, route_diagnostic, forecast_layers, HistoricalFlows
        from backtest import current_rules
        origin,target=self.snapshots[2:4]
        fit=Empirical(self.snapshots[:3],self.rules)
        cfg=self.cfg|{'cpu':self.cfg['cpu']|{'allow_early_recontract':True,'schedule_linked_recontract':True}}
        pricing=current_rules(origin,cfg,{}, {})
        pred=synthetic(origin,pricing,fit,27,'drift',2)[1]
        self.assertGreater(pred[0].get('early_contract_replacements',0),0)
        diag=route_diagnostic(origin,target,'latest','test')
        errors=survival_errors(origin,diag,pred,'latest','test','linked',27)
        self.assertTrue(all(r['forecast_exact_slot_absolute_error_usd']==0 and r['unmatched_usd']==0 for r in errors))
        layers=forecast_layers(origin,pred,'latest','test','linked',27)
        self.assertTrue(all(r['unmatched_usd']==0 and r['removed_or_replaced_commitment_usd']==r['reset_removed_usd']+r['other_departure_removed_usd'] for r in layers))
        flows=HistoricalFlows(self.snapshots[:3]); rows,parts=flows.forecast(origin,pricing)
        self.assertEqual(len(rows),32)
        for r in parts:
            additions=sum(r[k] for k in r if k.startswith('new_') and k.endswith('_usd'))
            self.assertAlmostEqual(r['player_cap_usd'],r['gross_commitment_usd']-r['removed_commitment_usd']+r['reset_new_usd']+r['renewal_new_usd']+additions,places=3)


if __name__=='__main__': unittest.main()
