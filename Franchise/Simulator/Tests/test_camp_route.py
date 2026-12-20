from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Tools"))

import unittest
from camp_route import FULL_ORDER, next_stage


class CampRouteTest(unittest.TestCase):
    def test_observed_route_with_or_without_tv(self):
        self.assertEqual(next_stage("start", ["camp"]), "camp")
        self.assertEqual(next_stage("camp", ["preseason-confirm"]), "preseason-confirm")
        self.assertEqual(next_stage("preseason-confirm", ["schedule-select"]), "schedule-select")
        self.assertEqual(next_stage("schedule-select", ["tv-contract"]), "tv-contract")
        self.assertEqual(next_stage("tv-contract", ["preseason-ready"]), "preseason-ready")
        self.assertEqual(next_stage("schedule-select", ["preseason-ready"]), "preseason-ready")

    def test_transition_waits_without_repeat_and_rejects_other_screens(self):
        self.assertIsNone(next_stage("camp", ["camp"]))
        self.assertIsNone(next_stage("camp", []))
        with self.assertRaises(ValueError):
            next_stage("camp", ["preseason-ready"])
        with self.assertRaises(ValueError):
            next_stage("schedule-select", ["tv-contract", "preseason-ready"])
        with self.assertRaises(ValueError):
            next_stage("tv-contract", ["schedule-select"])

    def test_transition_hubs_are_wait_only(self):
        for sent,old,target in [
            ("simulate-entire-preseason","preseason-hub","advance-to-regular"),
            ("simulate-entire-regular","regular-hub","wild-card"),
            ("simulate-entire-playoffs","wild-card","super-bowl"),
            ("super-bowl-sim-menu","super-bowl","pro-bowl"),
        ]:
            self.assertIsNone(next_stage(sent,[old],FULL_ORDER))
            self.assertEqual(next_stage(sent,[target],FULL_ORDER),target)
        with self.assertRaises(ValueError):
            next_stage("simulate-entire-preseason",["super-bowl"],FULL_ORDER)
