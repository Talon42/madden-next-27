"""Maintained contract and fixed-roster accounting tests."""
import unittest
from pathlib import Path
from dataclasses import replace
from contextlib import contextmanager
from hashlib import sha256
from unittest.mock import patch

import data

from data import read_run, opener_check, raw_schedule, club, first_drafted_contract, pricing_profiles, injury_eligibility
from franchise import load_config, original_rules, calculate, compare
from model import Deal, Player, Rules, grown, reprice_deal, replay, observed_deal, player, availability_bounds



# Historical 13-anchor comparison, confirmed against the original
# compare-latest-2032-staged_salary/salary_profiles.csv and run journal.
# Keep the historical test deterministic without changing production path
# resolution or writing into the actual game/staging directories.
class _FixturePaths:
    def __init__(self, base, redirects):
        self.base, self.redirects = base, redirects

    def __truediv__(self, part):
        return self.redirects.get(str(part), self.base / part)


@contextmanager
def historical_profiles():
    installed = data.HERE / 'Model Outputs/Local/Targeted80SalaryTrial/BeforeInstall/DB_TEMPLATES.dat'
    stage = data.MODS / 'Gameplay/Build Output/InjuryCapGuardRelease/PreviewStage/data0/DB_TEMPLATES.dat'
    expected = {
        installed: 'a9c4e949bd361278ec3de75c07ee0d5af0cdf0df19118d7ce92beba61c570f4c',
        stage: '25a774b0cbafa22391f979e734b150fa2278024a513fa5f5b75c3a3c8caef0e2',
    }
    for path, digest in expected.items():
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise AssertionError(f'Historical finance fixture hash mismatch: {path}')
    # The staged receipt is still checked by the production pricing_profiles().
    root = _FixturePaths(data.ROOT, {'MaddenNext27/data0/DB_TEMPLATES.dat': installed})
    mods = _FixturePaths(data.MODS, {'Database/Build Data/Staged/data0/DB_TEMPLATES.dat': stage})
    with patch.object(data, 'ROOT', root), patch.object(data, 'MODS', mods):
        yield

class FinanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshots=read_run('latest',4)
        cls.cfg=load_config(Path(__file__).with_name('config.json'))
        cls.rules=original_rules(cls.snapshots[0],cls.cfg)

    def test_native_cap_and_salary_inflation(self):
        self.assertEqual(grown(301200000,.06,1),319271968)
        self.assertEqual(grown(301200000,.06,2),338428256)
        self.assertEqual(grown(301200000,.06,0),301200000)
        self.assertGreater(self.rules.minimum(4,2),self.rules.minimum(4,0))

    def test_contract_cash_rollover_and_release(self):
        deal=Deal(1,(100,130,170),(20,20,20),'veteran')
        self.assertEqual([deal.hit(y) for y in range(1,5)],[120,150,190,0])
        self.assertEqual([deal.cash(y) for y in range(1,5)],[160,130,170,0])
        self.assertEqual(deal.remaining_bonus(2),40)
        self.assertEqual(deal.remaining_bonus(4),0)
        # Cut before year 2: replace the original current charge with all remaining bonus.
        self.assertEqual(150-150+deal.remaining_bonus(2),40)
        self.assertEqual(sum(deal.base+deal.bonus),sum(deal.cash(y) for y in range(1,4)))
        inherited=Deal(0,deal.base,deal.bonus,'opening')
        self.assertEqual(inherited.cash(0),100)

    def test_rookie_scale(self):
        early=self.rules.rookie_deal(1,1); late=self.rules.rookie_deal(224,1)
        self.assertEqual(len(early.base),4)
        self.assertEqual(sum(early.base+early.bonus),6071)
        self.assertEqual(sum(early.bonus),3676)
        self.assertGreater(sum(early.base+early.bonus),sum(late.base+late.bonus))
        self.assertTrue(all(v>=self.rules.minimum(i,1) for i,v in enumerate(late.base)))
        self.assertGreater(sum(self.rules.rookie_deal(1,29).base),sum(early.base))

    def test_repricing_total_and_inherited(self):
        d=Deal(1,(100,130),(20,20),'veteran')
        self.assertEqual(reprice_deal(d,1,1),d)
        changed=reprice_deal(d,1.2,1.5)
        self.assertEqual(sum(changed.base+changed.bonus),324)
        self.assertEqual(sum(changed.bonus),60)
        self.assertEqual(changed.hit(0),0)
        self.assertEqual(changed.start,d.start)
        self.assertEqual(changed.end,d.end)

    def test_opening_match_and_native_ledger(self):
        opening=opener_check(self.snapshots[0])
        self.assertEqual(opening['matched_team_contract'],1760)
        rows=replay(self.snapshots,self.rules,self.rules)
        self.assertEqual(len(rows),4)
        for snapshot,(annual,clubs,_,_,_) in zip(self.snapshots,rows):
            self.assertEqual(annual['cap_path_difference_usd'],0)
            self.assertEqual(len(clubs),32)
            self.assertEqual(sum(c['slot_errors'] for c in clubs),0)
            for r in clubs:
                self.assertEqual(r['cap_usd']-r['player_cap_usd']-r['dead_usd'],r['room_usd'])
                native=next(t for t in snapshot.teams.values() if t['TSNA']==r['team'])
                self.assertEqual(native['TCP0']*10000,r['dead_usd'])
                self.assertEqual(native['TMSA']*10000-r['player_cap_usd']-r['dead_usd'],r['cache_residual_usd'])

    def test_fixed_replay_reprices_once(self):
        cfg=self.cfg|{'emit_ledger':True}
        taper=Rules(self.snapshots[0],cfg,cfg['candidates']['elite_taper'])
        result=replay(self.snapshots,taper,self.rules)
        one,two=self.snapshots[1:3]
        rows={p['player']:p for p in result[2][4]}
        matched=0
        for k,p in one.players.items():
            q=two.players.get(k)
            if not club(p) or not q or not club(q) or p['PCON']!=p['PCYL'] or p['PCYL']<2 or not p['PYRP']:
                continue
            if q['PCYL']!=p['PCYL']-1 or p['POVR']==q['POVR'] or raw_schedule(p)!=raw_schedule(q):
                continue
            subject=player(k,p)
            old,ob=self.rules.demand(subject,1); new,nb=taper.demand(subject,1)
            if old==new: continue
            priced=reprice_deal(observed_deal(p,1),new/old,nb/ob if ob else new/old)
            self.assertEqual(rows[str(k)]['cap_hit_usd'],priced.hit(2)*10000)
            matched+=1
        self.assertGreater(matched,0)

    def test_historical_rookie_term_independent(self):
        older=read_run('modern30',2)
        cfg=self.cfg|{'emit_ledger':True}
        original=original_rules(older[0],cfg)
        inflated=Rules(older[0],cfg,{'veteran_base_multipliers':{str(i):2 for i in range(8)}})
        repriced=replay(older,inflated,original)[1][4]
        by_id={row['player']:row for row in repriced}
        examples=[(k,p) for k,p in older[1].players.items() if club(p) and first_drafted_contract(p) and p['PCON'] in (2,3)]
        self.assertGreater(len(examples),20)
        for k,p in examples:
            self.assertEqual(by_id[str(k)]['source'],'rookie_legacy')
            self.assertEqual(by_id[str(k)]['cap_hit_usd'],p['PCSA']*10000)
        overlay=Rules(older[0],cfg,{'rookie_overlay':'modern'})
        estimate={r['player']:r for r in replay(older,overlay,original)[1][4]}
        self.assertTrue(any(estimate[str(k)]['cap_hit_usd']!=p['PCSA']*10000 for k,p in examples))
        for k,p in examples:
            self.assertEqual(estimate[str(k)]['term'],p['PCON'])
            self.assertEqual(estimate[str(k)]['source'],'rookie_overlay_estimate')

    @historical_profiles()
    def test_named_salary_profile_isolation(self):
        profiles,rows=pricing_profiles(self.snapshots[0])
        installed,staged=profiles['installed'],profiles['staged']
        differences=[k for k in installed.bands if installed.bands[k]!=staged.bands[k]]
        self.assertEqual(len(differences),13)
        self.assertTrue(all(g!=0 and t==6 for g,t in differences))
        observed=self.snapshots[0].bands[1,6]['SIDO']
        self.assertEqual(observed,installed.bands[1,6]['SIDO'])
        revised=Rules(staged,self.cfg,{})
        self.assertEqual(replay(self.snapshots,revised,self.rules)[0][0]['player_cap_usd'],
                         replay(self.snapshots,self.rules,self.rules)[0][0]['player_cap_usd'])
        self.assertEqual(self.snapshots[0].bands[1,6]['SIDO'],observed)


    def test_saved_injury_bounds(self):
        self.assertEqual(injury_eligibility([{'INIR':1}]),'unavailable')
        self.assertEqual(injury_eligibility([{'INIR':0}]),'unknown')
        cfg=self.cfg|{'minimum_positions':{'QB':2},'minimum_roster':2}
        pool=[Player(i,0,70,2,24,eligibility=status) for i,status in enumerate(('available','unknown','unavailable'))]
        _,_,lo,hi,eligible_min,eligible_max=availability_bounds(pool,cfg)
        self.assertEqual((lo,hi,eligible_min,eligible_max),(0,1,1,2))

    def test_calculator_dead_money_and_saved_slot(self):
        result=calculate(self.snapshots[1:4],self.cfg)
        snap=self.snapshots[3]
        self.assertEqual(result['league'][0]['season'],snap.year)
        self.assertEqual(len(result['clubs']),32)
        self.assertGreater(sum(t['observed_current_dead_usd'] for t in result['clubs']),0)
        for row in result['clubs']:
            tid=row['team_id']; saved=snap.teams[tid]
            hit=sum(p['PCSA']*10000 for p in snap.players.values() if p['TGID']==tid)
            self.assertEqual(row['observed_room_usd'],snap.cap-hit-saved['TCP0']*10000)
            self.assertEqual(row['observed_next_dead_usd'],saved['TCP1']*10000)
            self.assertEqual(row['cache_residual_usd'],saved['TMSA']*10000-hit-saved['TCP0']*10000)
        for p in result['contracts']:
            self.assertEqual(p['saved_base_usd']+p['saved_bonus_allocation_usd'],p['saved_pcsa_usd'])

    @historical_profiles()
    def test_fixed_comparison_zero_and_price_only_delta(self):
        actual=calculate(self.snapshots[1:4],self.cfg)
        same=compare(self.snapshots,self.cfg,'baseline')
        changed=compare(self.snapshots,self.cfg,'staged_salary')
        original={r['team_id']:r for r in actual['clubs']}
        self.assertEqual(same['league'][0]['usage_delta_pp'],0)
        self.assertEqual(changed['league'][0]['pricing_profile'],'staged')
        self.assertEqual(changed['league'][0]['observed_profile'],'observed_latest')
        self.assertEqual(len(changed['salary_profile_differences']),13)
        self.assertGreater(changed['league'][0]['player_pricing_delta_usd'],0)
        self.assertEqual({r['player'] for r in actual['contracts']},{r['player'] for r in changed['contracts']})
        for row in changed['clubs']:
            observed=original[row['team_id']]
            self.assertEqual(row['observed_room_usd'],observed['observed_room_usd'])
            self.assertEqual(row['modeled_current_dead_usd'],observed['observed_current_dead_usd'])
            self.assertEqual(row['modeled_room_usd'],row['modeled_cap_usd']-row['modeled_player_cap_usd']-row['modeled_current_dead_usd'])
            self.assertEqual(row['room_delta_usd'],row['cap_delta_usd']-row['player_pricing_delta_usd'])
            self.assertEqual(row['modeled_room_with_dead_estimate_usd'],row['modeled_room_usd']-row['estimated_dead_delta_usd'])
        self.assertEqual(sum(p['pricing_delta_usd'] for p in changed['contracts']),changed['league'][0]['player_pricing_delta_usd'])

    def test_raw_slot_mismatch_and_estimated_penalty_stay_separate(self):
        # Read-only in-memory discrepancy: the observed charge remains PCSA;
        # a no-change scenario must not turn a slot difference into savings.
        snap=self.snapshots[-1]
        k,p=next((k,p) for k,p in snap.players.items() if club(p))
        altered=replace(snap,players=snap.players|{k:p|{'PCSA':p['PCSA']+1}})
        history=self.snapshots[:-1]+[altered]
        same=compare(history,self.cfg,'baseline')
        r=next(t for t in same['clubs'] if t['team_id']==p['TGID'])
        self.assertEqual(r['slot_errors'],1)
        self.assertEqual(r['slot_residual_usd'],10000)
        self.assertEqual(r['player_pricing_delta_usd'],0)
        self.assertEqual(r['observed_room_usd'],r['modeled_room_usd'])
        # An observed early departure with adjusted opening bonus has an estimated
        # penalty delta. The primary sensitivity still counts saved TCP0 once.
        cfg=self.cfg|{'candidates':self.cfg['candidates']|{'bonus_test':{'opening_bonus_multiplier':.5}}}
        result=compare(self.snapshots,cfg,'bonus_test')
        rows=[t for t in result['clubs'] if t['estimated_dead_delta_usd']]
        self.assertTrue(rows)
        for t in rows:
            self.assertEqual(t['modeled_current_dead_usd'],t['observed_current_dead_usd'])
            self.assertEqual(t['modeled_room_with_dead_estimate_usd'],t['modeled_room_usd']-t['estimated_dead_delta_usd'])


if __name__=='__main__': unittest.main()
