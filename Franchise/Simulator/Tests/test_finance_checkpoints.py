"""Synthetic end-to-end tests of finance capture and audited CSV output."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Tools"))

import argparse
import contextlib
import io
from pathlib import Path
import tempfile
import unittest

import finance_checkpoints as finance
import simulator as sim
from test_simulator import edit, synthetic_opening


def seed(stage="opening"):
    specs = {
        "PLAY": ("TGID PCSA PGID PPOS POVR PCON PCYL PSBO " + " ".join(finance.PAY_FIELDS),
                 [(i, 10, 100 + i, 0, 90, 1, 1, 4, 6, 4) + (0,) * 12 for i in range(32)]),
        "SLRI": ("SCAD SMAD SAIP SIIP SAMU RFA1 RFA2 RFA3 RFA4",
                 [(301200000, 1400, 8, 8, 10000, 15, 20, 25, 30)]),
        "GOPT": ("OFSC OSCP OOWN", [(1, 1, 1)]),
        "OWMI": ("OWRI", [(6024,)]),
        "OTIS": ("TGID SEYR OWIS OWES", [(i, 0, 6024, 120) for i in range(32)]),
    }
    if stage in ("regular", "year_end"):
        status = 1 if stage == "regular" else 3
        games = [(25, i // 16, 0, 1, status, 0, 0) for i in range(272)]
        games.append((150, 22, 0, 1, status, 0, 0))
        specs["SCHD"] = (sim.FIELDS["SCHD"], games)
    return synthetic_opening(specs)


def phase(data, name):
    for (table, field), value in zip(
        (("SEAI","SEST"), ("SEAI","SEWT"), ("SEAI","SEWN"), ("MOIN","MCSA")),
        finance.STAGES[name],
    ):
        data = edit(data, table, field, value)
    return data


class FinanceTests(unittest.TestCase):
    def test_snapshot_and_wrong_stage(self):
        data = seed()
        self.assertEqual(finance.stage_of(data), "opening")
        with self.assertRaisesRegex(ValueError, "Expected year_end"):
            finance.snapshot(data, "year_end")
        facts = finance.snapshot(data, "opening")
        self.assertEqual(len(facts["teams"]), 32)
        self.assertEqual(facts["review_flags"], [])
        self.assertEqual(facts["contracts"][0]["stored_bonus_usd"], 40_000)
        self.assertEqual(facts["contracts"][0]["scheduled_current_usd"], 100_000)
        with self.assertRaisesRegex(ValueError, "before the completed Pro Bowl"):
            finance.snapshot(phase(seed("regular"), "year_end"), "year_end")
        r = phase(data, "before_market")
        self.assertEqual(finance.stage_of(r), "before_market")
        self.assertEqual(finance.snapshot(edit(r, "TEAM", "TMSA", 9), "before_market")
                         ["review_flags"], [{"rule": "payroll_residual", "team": 0, "usd": -10000}])

    def test_final_watch_and_report(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmp)
            game, run = root/"mock", root/"run"
            saves = game/"Saves"/"Saved"
            saves.mkdir(parents=True)
            for f in ("mainapp.exe", "DB_TEMPLATES.dat"):
                (game/f).write_bytes(f.encode())
            f = root/"Seed.fra"
            f.write_bytes(seed())
            sim.start(argparse.Namespace(game=game, run=run, seed=f, slot="SimTest", display_base=2026))
            slot = saves/"SimTest.fra"
            y = phase(seed("regular"), "regular")
            slot.write_bytes(y)
            with self.assertRaisesRegex(ValueError, "reserved"):
                finance.archive(f, run, "opening")
            with self.assertRaisesRegex(ValueError, "changed"):
                finance.archive(slot, run, "regular", expected_hash="wrong")
            saved, _ = finance.archive(slot, run, "regular")
            self.assertEqual(saved.name, "Y01_2026_regular.json")
            self.assertEqual(finance.archive(slot, run, "regular")[0], saved)
            slot.write_bytes(edit(y, "TEAM", "TMSA", 15))
            with self.assertRaisesRegex(ValueError, "Conflicting"):
                finance.archive(slot, run, "regular")
            for n in range(1, 30):
                slot.write_bytes(edit(seed(), "SEAI", "SEYR", n))
                sim.capture(run)
            slot.write_bytes(phase(edit(seed("year_end"), "SEAI", "SEYR", 29), "year_end"))
            finance.poll(run)
            result = io.StringIO()
            with contextlib.redirect_stdout(result):
                finance.report(run)
            self.assertIn("2055,year_end", result.getvalue())
            self.assertEqual(len(result.getvalue().splitlines()), 97)
            saved.write_text(saved.read_text().replace('"payroll_usd": 100000', '"payroll_usd": 100001'),
                             encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "receipt differs"):
                finance.report(run)


if __name__ == "__main__":
    unittest.main()
