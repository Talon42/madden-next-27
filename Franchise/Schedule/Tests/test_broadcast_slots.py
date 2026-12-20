from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Tools"))

import csv
import unittest
from collections import Counter
from datetime import date
from pathlib import Path

from broadcast_slots import Slot, plan_broadcast, validate_rest
from plan import opening


class BroadcastTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (Path(__file__).resolve().parents[1] / "Assets/2026.csv").open(newline="") as stream:
            cls.games = opening((r["phase"], r["week"], r["away"], r["home"])
                                for r in csv.DictReader(stream))

    def test_reject_monday_to_thursday(self):
        with self.assertRaisesRegex(ValueError, "less than 96 hours"):
            validate_rest([(10, "A", "B", Slot(date(2026, 11, 16), 1230, "monday")),
                           (11, "A", "C", Slot(date(2026, 11, 19), 1230, "thursday"))])

    def test_fall_back_measures_elapsed_hours(self):
        start = Slot(date(2026, 10, 29), 1230, "thursday")
        end = Slot(date(2026, 11, 2), 1170, "monday")
        self.assertEqual(end.utc - start.utc, 96 * 60)
        validate_rest([(8,"A","B",start),(9,"A","C",end)])

    def test_christmas_every_weekday_and_existing_matchups(self):
        original = Counter((a,h) for ph,_,a,h in self.games if ph == "REG")
        for year in range(8):
            with self.subTest(year=2026+year):
                plan = plan_broadcast(year,self.games)
                validate_rest(plan)
                self.assertEqual(len(plan),272)
                self.assertEqual(Counter((a,h) for _,a,h,_ in plan),original)
                christmas = date(2026+year,12,25)
                self.assertEqual(sorted(s.minute for _,_,_,s in plan if s.day == christmas),
                                 [780,990,1215])
                thanksgiving = [(h,s.minute) for _,_,h,s in plan if s.label=="thanksgiving"]
                self.assertEqual(set(thanksgiving),{("Lions",780),("Cowboys",990)})


if __name__ == "__main__":
    unittest.main(verbosity=2)
