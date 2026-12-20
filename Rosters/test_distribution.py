import unittest
from unittest.mock import patch
from distribution import BASE, FIXED, SOURCE, experiment, read, overall


class DistributionTests(unittest.TestCase):
    def test_selective(self):
        generated = {}
        def capture(name, rows):
            generated[name] = [{k:str(v) for k,v in r.items()} for r in rows]
        with patch('distribution.write', side_effect=capture):
            experiment()
        raw = read(SOURCE/'ratings05.csv')
        trial = generated['trial_selective.csv']
        self.assertEqual(len(trial), 2232)
        for before, after in zip(raw, trial, strict=True):
            self.assertEqual(before['SourcePGID'], after['SourcePGID'])
            pos = int(after['PPOS'])
            for k in BASE:
                if k == "PINJ":
                    continue
                limit = 0 if k in FIXED or pos in (19,20) else 10
                self.assertLessEqual(abs(int(before[k])-int(after[k])), limit)
            score = overall(pos, {k:int(after[k]) for k in BASE})
            self.assertEqual(score, int(after['POVR']))
        for k in ('PAWR',):
            pairs = sorted((int(a[k]), int(b[k])) for a,b in zip(raw,trial)
                           if b['PPOS'] not in ('19','20'))
            for (x,y),(u,v) in zip(pairs,pairs[1:]):
                self.assertLessEqual(y,v)
                if x == u:
                    self.assertEqual(y,v)

        stock = read(SOURCE.parent/'Stock/NFL.csv')
        for fa in (False, True):
            old = [int(p['PINJ']) for p in stock if (p['Team']=='FA') == fa]
            pairs = sorted((int(a['PINJ']), int(b['PINJ'])) for a,b in zip(raw,trial)
                           if (a['Team']=='FA') == fa)
            new = [v for _,v in pairs]
            self.assertEqual(new, sorted(new))
            for cutoff in range(100):
                target = sum(v <= cutoff for v in old)*len(new)/len(old)
                self.assertLessEqual(abs(sum(v <= cutoff for v in new)-target), .500001)
        for row, a, b in zip(generated['ratings_comparison.csv'], raw, trial, strict=True):
            self.assertEqual(row['M05_unadjusted_POVR'],a['POVR'])
            self.assertEqual(row['M05_selective_PINJ'],b['PINJ'])
