import csv
import unittest
from ratings import translate, SOURCE


class TestRatings(unittest.TestCase):
    def test_projection(self):
        def read(name):
            with (SOURCE / name).open(encoding='utf-8-sig') as f:
                return list(csv.DictReader(f))
        players = read('candidate_pool.csv')
        output = read('ratings05.csv')
        self.assertEqual(len(players), 2232)
        for p, r in zip(players, output, strict=True):
            self.assertEqual(p['PGID'], r['SourcePGID'])
            expected = {k: p[k] for k in (
                'PAWR PAGI PCTH PTAK PPBK PRBK PKRT PSPD PSTR PACC PJMP '
                'PCAR PTHP PKPR PKAC PSTA PINJ PTGH').split()}
            expected['PBTK'] = p['PBKT']
            expected['PTHA'] = str(round((int(p['PTAS']) + int(p['PTAM']) + int(p['PTAD'])) / 3))
            self.assertEqual(r, dict(SourcePGID=p['PGID'], Team=p['Team'], Name=p['Name'], **expected))
        for value in ('', '-1', '100'):
            with self.assertRaises(ValueError):
                translate(dict(players[0], PTAM=value))
