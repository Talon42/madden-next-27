from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Tools"))

import argparse
from dataclasses import replace
from pathlib import Path
from struct import pack_into
import tempfile
import unittest
from unittest import mock
import simulator as sim
from db_reader import crc, directory, read_table
from replay_gate import Frame, Gate

def synthetic_opening(specs=None):
    games = [(0, week, home, home+1, 1, 0, 0)
             for week in range(3) for home in range(0, 32, 2)]
    # Each layout reserves a separate native flag bit. None of the player
    # records contains original game data.
    data = {
        "SEAI": [(0, 2026, 9, 0, 0)],
        "MOIN": [(7, 6)],
        "MOPT": [(30,)],
        "SCHD": games,
        "TEAM": [(i, 0, 0, 10, 0, 0) for i in range(32)],
        "PLAY": [(i, 10) for i in range(32)],
        "SLRI": [(301200000,)],
    }
    specs = specs or {}
    data.update({key: rows for key, (_, rows) in specs.items()})
    end = 24 + 8*len(data)
    out = bytearray(end+4)
    out[:4] = b"DB\0\x08"
    pack_into("<I", out, 16, len(data))
    for i, (key, rows) in enumerate(data.items()):
        names = (specs[key][0] if key in specs else sim.FIELDS[key]).split()
        start = len(out)-4
        pack_into("<4sI", out, 24+i*8, key.encode("ascii"), start-end)
        size = len(names)*4+1
        header = bytearray(40)
        pack_into("<II", header, 8, size, size*8-1)
        pack_into("<HHHH", header, 20, len(rows), len(rows), 0, 65535)
        header[28] = len(names)
        pack_into("<I", header, 36, crc(header[4:36]))
        payload = bytearray(len(names)*16)
        for j, name in enumerate(names):
            pack_into("<II4sI", payload, j*16, 3, j*32, name.encode("ascii"), 32)
        for row in rows:
            payload.extend(b"".join(x.to_bytes(4,"little") for x in row)+b"\0")
        out.extend(header[4:])
        out.extend(payload)
        out.extend(crc(payload).to_bytes(4,"little"))
    pack_into("<I", out, 8, len(out))
    pack_into("<I", out, 20, crc(out[:20]))
    pack_into("<I", out, end, crc(out[24:end]))
    return bytes(out)


def edit(data, table, field, value, index=0):
    _, start, end = next(x for x in directory(data)[1] if x[0] == table)
    tab = read_table(data, start, end)
    _, bit, bits = tab.fields[field]
    assert value < 1 << bits
    at = start + 40 + len(tab.fields)*16 + index*tab.size
    out = bytearray(data)
    old = int.from_bytes(out[at:at+tab.size], "little")
    new = (old & ~(((1<<bits)-1)<<bit)) | (value<<bit)
    out[at:at+tab.size] = new.to_bytes(tab.size, "little")
    pack_into("<I", out, end, crc(out[start+40:end]))
    return bytes(out)

FIXTURE = synthetic_opening()
REJECT = edit(FIXTURE, "MOIN", "MCSA", 9)

class CheckpointTests(unittest.TestCase):
    def test_external_archive_root_and_legacy_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp).resolve()
            game = parent / "MaddenNext27"
            (game / "Saves").mkdir(parents=True)
            run = parent / "Run Data" / "Run-test"
            cfg = {"game": str(game), "franchise_sim_storage": True,
                   "archive_root": str(parent / "FranchiseSim")}
            out = sim.archive_directory(run, cfg, create=True)
            self.assertEqual(out, parent / "FranchiseSim" / run.name)
            self.assertEqual(sim.archive_directory(run, cfg), out)
            legacy_cfg = {"game": str(game), "franchise_sim_storage": True}
            self.assertEqual(sim.archive_directory(run, legacy_cfg), out)
            old_run = parent / "Run Data" / "Run-old"
            old_out = game / "Saves" / "FranchiseSim" / old_run.name
            old_out.mkdir(parents=True)
            self.assertEqual(sim.archive_directory(old_run, legacy_cfg), old_out)
            (game / "Saves" / "FranchiseSim" / run.name).mkdir()
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                sim.archive_directory(run, legacy_cfg)
            with self.assertRaisesRegex(ValueError, "root changed"):
                sim.archive_directory(run, dict(cfg, archive_root=str(parent / "Other")))
            self.assertEqual(sim.archive_directory(run, cfg), out)

    def test_experiment_pins_keep_legacy_build_pins_compatible(self):
        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp)
            for name in ("mainapp.exe", "DB_TEMPLATES.dat", "MaddenMods.dll", "MaddenMods.ini"):
                (game / name).write_bytes(name.encode())
            legacy = sim.build_pins(game)
            runtime = sim.runtime_pins(game)
            self.assertEqual(set(legacy), {"mainapp.exe", "DB_TEMPLATES.dat"})
            self.assertEqual(set(runtime), {"MaddenMods.dll", "MaddenMods.ini"})
            (game / "MaddenMods.dll").write_bytes(b"new build")
            self.assertNotEqual(runtime, sim.runtime_pins(game))
            self.assertEqual(legacy, sim.build_pins(game))

    def test_source_revision_records_dirty_state_but_tolerates_missing_git(self):
        with mock.patch.object(sim.subprocess, "run", side_effect=[
            mock.Mock(stdout="123abc\n"), mock.Mock(stdout=" M file.py\n?? added.py\n")
        ]):
            self.assertEqual(sim.source_revision(Path(".")),
                             {"commit": "123abc", "changes": [" M file.py", "?? added.py"]})
        with mock.patch.object(sim.subprocess, "run", side_effect=FileNotFoundError):
            self.assertEqual(sim.source_revision(Path(".")), {"commit": None, "changes": None})

    def test_bad_phase_partial_truncation_and_year(self):
        y = sim.inspect(FIXTURE)["year"]
        with self.assertRaisesRegex(ValueError, "Expected raw year"):
            sim.inspect(FIXTURE, y+1)
        with self.assertRaisesRegex(ValueError, "Not preseason"):
            sim.inspect(REJECT)
        with self.assertRaisesRegex(ValueError, "Wrong DB"):
            sim.inspect(FIXTURE[:-1])
        with self.assertRaisesRegex(ValueError, "non-opening game"):
            sim.inspect(edit(FIXTURE, "SCHD", "GSTA", 3))
        with self.assertRaisesRegex(ValueError, "missing or duplicated"):
            sim.inspect(edit(FIXTURE, "SCHD", "GHTG", 1023))

    def test_full_archive_recovery_and_pins(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Synthetic inputs for path/hash tests, not a second game installation.
            root = Path(tmp)
            game, run = root/"mock", root/"study"
            saved = game/"Saves"/"Saved"
            saved.mkdir(parents=True)
            (game/"mainapp.exe").write_bytes(b"fake")
            (game/"DB_TEMPLATES.dat").write_bytes(b"test")
            unrelated = saved/"Unrelated.fra"
            unrelated.write_bytes(FIXTURE)
            seed = root/"Seed.fra"
            seed.write_bytes(edit(FIXTURE, "SEAI", "SEYR", 0))
            args = argparse.Namespace(game=game, run=run, seed=seed, slot="SimTest", display_base=2026)
            sim.start(args)
            slot = saved/"SimTest.fra"
            self.assertEqual(sim.capture(run)[0], "wait")
            slot.write_bytes(edit(FIXTURE, "SEAI", "SEYR", 2))
            with self.assertRaisesRegex(ValueError, "Expected raw year"):
                sim.capture(run)
            cfg = sim.jsonread(run/"run.json")
            out, receipt = sim.paths(run, 1, 2026)
            sim.publish(out, edit(FIXTURE, "SEAI", "SEYR", 1))
            self.assertFalse(receipt.exists())
            self.assertEqual(sim.capture(run)[0], "saved")
            self.assertTrue(receipt.exists())
            with self.assertRaises(FileExistsError):
                sim.publish(out, b"wrong")
            for y in range(2,30):
                slot.write_bytes(edit(FIXTURE, "SEAI", "SEYR", y))
                self.assertEqual(sim.capture(run)[0], "complete" if y==29 else "saved")
            self.assertEqual(len(sim.history(run, cfg)),30)
            self.assertEqual(unrelated.read_bytes(), FIXTURE)
            (game/"DB_TEMPLATES.dat").write_bytes(b"new")
            with self.assertRaisesRegex(ValueError, "Test build changed"):
                sim.capture(run)

class RehearsalTests(unittest.TestCase):
    def test_no_unverified_or_repeat_dispatch(self):
        f = Frame(0,"preseason","hub",9,0,0,True)
        g = Gate()
        g.arm(1)
        self.assertIsNone(g.observe(f))
        g = Gate({("preseason","hub",9,"advance"):"sim_season",
                  ("preseason","hub",9,"save"):"save"})
        g.arm(1)
        self.assertEqual(g.observe(f),"sim_season")
        self.assertIsNone(g.observe(f))
        self.assertIsNone(g.observe(replace(f,progress=20)))
        self.assertIsNone(g.observe(replace(f,year=1,modal="unclassified")))
        self.assertIsNone(g.observe(replace(f,year=1,save_ready=True)))
        f = replace(f,year=1,schedule_ready=True,save_ready=True)
        self.assertEqual(g.observe(f),"save")
        self.assertIsNone(g.observe(f))
        with self.assertRaises(ValueError):
            g.archived(2)
        g.archived(1)
        self.assertEqual(g.count,2)
        self.assertEqual(g.observe(f),"sim_season")
        g.watchdog_expired()
        self.assertIsNone(g.observe(f))

    def test_camp_requires_explicit_route_then_ready_opening(self):
        routes = {("training_camp", "drills", 10, "advance"): "skip_training_camp",
                  ("preseason", "hub", 9, "save"): "save"}
        camp = Frame(1, "training_camp", "drills", 10, 0, 0, True)
        g = Gate()
        g.arm(1)
        self.assertIsNone(g.observe(camp))
        g = Gate(routes)
        g.arm(1)
        self.assertIsNone(g.observe(replace(camp, modal="unclassified")))
        self.assertEqual(g.observe(camp), "skip_training_camp")
        self.assertIsNone(g.observe(camp))
        opening = Frame(1, "preseason", "hub", 9, 0, 0, True)
        self.assertIsNone(g.observe(opening))
        self.assertEqual(g.observe(replace(opening, schedule_ready=True, save_ready=True)), "save")
        g.archived(1)
        self.assertEqual(g.count, 2)

    def test_stop_before_final_season(self):
        g = Gate({("preseason","hub",9,"save"):"save"})
        g.arm(29)
        f = Frame(29,"preseason","hub",9,0,0,True,schedule_ready=True,save_ready=True)
        self.assertEqual(g.observe(f),"save")
        g.archived(29)
        self.assertEqual(g.count,30)
        self.assertIsNone(g.observe(f))

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--opening", type=Path)
    p.add_argument("--regular", type=Path)
    a = p.parse_args()
    if bool(a.opening) != bool(a.regular):
        p.error("Supply both real fixtures or neither")
    if a.opening:
        FIXTURE,REJECT = a.opening.read_bytes(),a.regular.read_bytes()
    unittest.main(argv=[__file__])
