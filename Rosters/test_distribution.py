import unittest
from distribution import BASE, FIXED, SOURCE, experiment, read, overall


class DistributionTests(unittest.TestCase):
    def test_selective(self):
        experiment()
        raw = read(SOURCE/'ratings05.csv')
        trial = read(SOURCE/'trial_selective.csv')
        self.assertEqual(len(trial), 2232)
        for before, after in zip(raw, trial, strict=True):
            self.assertEqual(before['SourcePGID'], after['SourcePGID'])
            pos = int(after['PPOS'])
            for k in BASE:
                limit = 0 if k in FIXED or pos in (19,20) else 10
                self.assertLessEqual(abs(int(before[k])-int(after[k])), limit)
            score = overall(pos, {k:int(after[k]) for k in BASE})
            self.assertEqual(score, int(after['POVR']))
        for k in ('PAWR','PINJ'):
            pairs = sorted((int(a[k]), int(b[k])) for a,b in zip(raw,trial)
                           if b['PPOS'] not in ('19','20'))
            for (x,y),(u,v) in zip(pairs,pairs[1:]):
                self.assertLessEqual(y,v)
                if x == u:
                    self.assertEqual(y,v)
