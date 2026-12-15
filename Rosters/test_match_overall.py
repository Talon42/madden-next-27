import unittest
from match_overall import BASE, FIXED, SOURCE, fit, overall, importance, read, histogram


class MatchTests(unittest.TestCase):
    def test_full_curve(self):
        fit()
        old = read(SOURCE.parent/'Stock/NFL.csv')
        new = read(SOURCE/'ratings05_matched.csv')
        previous = read(SOURCE/'trial_selective.csv')
        self.assertEqual(len(new),2232)
        for fa in (None,True,False):
            def counts(rows):
                return histogram(r for r in rows if fa is None or (r['Team']=='FA')==fa)
            a,b = counts(old), counts(new)
            for k in range(100):
                expected = a[k]*sum(b.values())/sum(a.values())
                error = abs(b[k]-expected)
                if fa is False and error > .1*expected:
                    self.assertLessEqual(error,.5)
                else:
                    self.assertLessEqual(error,.1*expected + 1e-9)
        depths = {(p['PGID'],p['TGID'],int(p['PPOS'] or 0)):int(p['DDEP'] or 0)
                  for p in read(SOURCE/'DCHT.csv')}
        for r,s,p in zip(new,previous,read(SOURCE/'candidate_pool.csv'),strict=True):
            self.assertEqual(r['SourcePGID'],s['SourcePGID'])
            self.assertEqual(r['SourcePGID'],p['PGID'])
            pos = int(r['PPOS'])
            values = {k:int(r[k]) for k in BASE}
            for k in BASE:
                limit = 0 if k in FIXED or k=='PINJ' or pos>=19 else 10
                self.assertLessEqual(abs(values[k]-int(s[k])),limit)
            ovr=overall(pos,values)
            self.assertEqual(ovr,int(r['POVR']))
            depth=depths.get((p['PGID'],p['TGID'],pos),0)
            self.assertEqual(importance(pos,ovr,depth),int(r['PIMP']))
