import csv
import unittest
from ratings import translate, SOURCE, BASE
from derived import overall, importance


class TestRatings(unittest.TestCase):
    def test_projection(self):
        def read(name):
            with (SOURCE / name).open(encoding='utf-8-sig') as f:
                return list(csv.DictReader(f))
        players = read('candidate_pool.csv')
        output = read('ratings05.csv')
        self.assertEqual(len(players), 2232)
        depth = {(x['PGID'], x['TGID'], x['PPOS'] or '0'): int(x['DDEP'] or 0)
                 for x in read('DCHT.csv')}
        for p, r in zip(players, output, strict=True):
            self.assertEqual(p['PGID'], r['SourcePGID'])
            expected = {k: p[k] for k in (
                'PAWR PAGI PCTH PTAK PPBK PRBK PKRT PSPD PSTR PACC PJMP '
                'PCAR PTHP PKPR PKAC PSTA PINJ PTGH').split()}
            expected['PBTK'] = p['PBKT']
            expected['PTHA'] = str(round((int(p['PTAS']) + int(p['PTAM']) + int(p['PTAD'])) / 3))
            pos = int(p['PositionCode'])
            rank = depth.get((p['PGID'], p['TGID'], str(pos)), 0)
            score = overall(pos, {k:int(v) for k,v in expected.items()})
            expected.update(POVR=str(score), PIMP=str(importance(pos, score, rank)))
            self.assertEqual(r, dict(SourcePGID=p['PGID'], Team=p['Team'], Name=p['Name'], **expected))
        for value in ('', '-1', '100'):
            with self.assertRaises(ValueError):
                translate(dict(players[0], PTAM=value))

    def test_stock_calibration(self):
        def stock(name):
            with (SOURCE.parent / 'Stock' / name).open(encoding='utf-8-sig') as f:
                return list(csv.DictReader(f))
        depth = {(x['PGID'], x['TGID'], x['PPOS']):int(x['ddep'])
                 for x in stock('5/DCHT.csv')}
        errors, imp_errors = [], []
        for p in stock('NFL.csv'):
            pos = int(p['PPOS'])
            ovr = overall(pos, {k:int(p[k]) for k in BASE})
            errors.append(abs(ovr - int(p['POVR'])))
            rank = depth.get((p['PGID'],p['TGID'],p['PPOS']), 0)
            imp_errors.append(abs(importance(pos, int(p['POVR']), rank) - int(p['PIMP'])))
        self.assertEqual((len(errors),errors.count(0),max(errors)), (2009,1643,1))
        self.assertEqual((imp_errors.count(0),max(imp_errors)), (144,34))

    def test_boundaries(self):
        self.assertEqual(importance(0, 99, 0), 99)
        self.assertEqual(importance(20, 30, 4), 0)
        self.assertEqual(importance(0, 80, 1), 68)
        with self.assertRaises(ValueError):
            overall(21, {})
