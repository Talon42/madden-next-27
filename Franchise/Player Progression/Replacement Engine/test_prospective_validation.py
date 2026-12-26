import unittest
import numpy as np
import prospective_validation as V
class ProtocolTests(unittest.TestCase):
 def test_paths_fail_on_late_not_just_pooled(self):
    a=[105]*10+[145]*5
    q=V.path_metric(a,V.THRESHOLDS[0])
    self.assertEqual(q['full_status'],'in');self.assertEqual(q['late_status'],'high');self.assertTrue(q['failed'])
 def test_trend(self):
    q=V.path_metric([100]*5+[112]*5+[120]*5,V.THRESHOLDS[0])
    self.assertTrue(q['sustained_movement']);self.assertFalse(q['failed'])
 def test_namespaces(self):
    self.assertEqual(V.seeds(7,'screen',0),V.seeds(7,'screen',0))
    self.assertTrue(set(V.seeds(7,'screen',0).values()).isdisjoint(V.seeds(7,'finalist',0).values()))
 def scenario(self,n=12,mode='screen',wins=9,bad=False,smoke=False):
    primary=next(iter(V.PRIMARY))
    def audit(i,arm):
        return {str(h):{'target_metrics':{name:V.path_metric([g[2] if not bad or name!='95+' or arm==65 else 45]*h,g) for name,g in zip(V.LABELS,V.THRESHOLDS)},
          'mature':[g[2] for g in V.MATURE],'primary_transitions':{primary:{'rate_pp':50 if arm==66 and i<wins else 60}}} for h in (15,30)}
    records=[{'arm':arm,'path':i,'audit':audit(i,arm)} for i in range(n) for arm in (65,66)]
    meta={'paths_requested':n,'mode':mode,'arms':[65,66],'smoke':smoke,'screen_verified':True,'hypothesis':{'primary_transition':primary,'direction':'decrease','min_effect_pp':5}}
    return records,meta
 def test_primary_and_guardrails(self):
    for wins,bad,smoke,expected in [(9,False,False,True),(8,False,False,False),(9,True,False,False),(9,False,True,False)]:
        r,m=self.scenario(wins=wins,bad=bad,smoke=smoke)
        self.assertEqual(V.gates(r,m,[])['66']['paired_9_of_12_signal'],expected)
    r,m=self.scenario();self.assertFalse(V.gates(r[:-1],m,[{'failed':1}])['66']['paired_9_of_12_signal'])
 def test_quorum_mode(self):
    for n,mode,smoke,expected in [(32,'finalist',False,True),(4,'finalist',False,False),(32,'finalist',True,False),(32,'stress',False,False),(12,'screen',False,False)]:
        r,m=self.scenario(n,mode,wins=n,smoke=smoke)
        self.assertEqual(V.gates(r,m,[])['66']['rating_gate_pass'],expected)
 def test_transition_denominator(self):
    rows=np.array([[2026,1,0,29,6,92,0,1],[2026,2,0,30,7,94,0,1],[2027,1,0,30,7,90,0,1]])
    t=V.primary_transitions(rows,2)['QB_90-94_club_retained_age29-31'];self.assertEqual((t['start'],t['cross_or_remain'],t['rate_pp']),(2,1,50))
 def test_wilson(self):
    lo,hi=V.wilson(0,2);self.assertAlmostEqual(lo,0);self.assertGreater(hi,.5)
    self.assertLess(V.wilson(24,32)[0],.75)
if __name__=='__main__':unittest.main()
