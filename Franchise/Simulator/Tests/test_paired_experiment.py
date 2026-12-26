import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parents[1]/"Tools"))
import paired_experiment as p

class PairedExperimentTests(unittest.TestCase):
    def setUp(self):
        self.plan={"name":"example","mode":"A/A","design":{},"game":"game","display_base":2026,
             "detail":"all","seed":{"sha256":"seed","year":0,"options":{},"ledger_version":"NPRT002"},
             "reference_pin":"refs","arms":{"parent":{"slot":"slot1","run":"run1","pins":{},
             "runtime_pins":{}},"challenger":{"slot":"slot2","run":"run2","pins":{},"runtime_pins":{}}}}
        self.cfg={"game":"game","slot":"slot1","seed_sha256":"seed","first_year":0,"display_base":2026,
                  "seasons":2,"detail":"all","finish_offseason":False,"options":{},
                  "reference_pin":"refs","progression_ledger_version":"NPRT002","pins":{},"runtime_pins":{}}
    def test_cfg_and_resume_guard(self):
        with patch.object(p,"hash_file",return_value="manifest"):
            token=p.guard_cfg(self.cfg,self.plan,Path("plan"),"parent")
            self.cfg["paired_experiment"]=token
            self.assertEqual(p.guard_cfg(self.cfg,self.plan,Path("plan"),"parent",resume=True),token)
            with self.assertRaises(Exception):
                p.guard_cfg(self.cfg,self.plan,Path("plan"),"challenger",resume=True)
            self.cfg["seasons"]=15
            with self.assertRaises(Exception):
                p.guard_cfg(self.cfg,self.plan,Path("plan"),"parent")
    def test_divergent_AA_not_discarded(self):
        a={"Reg2026":{"metrics":{"position_90plus":101,"player_state_sha256":"A"},"save_sha256":"a","ledger_sha256":"a"}}
        b={"Reg2026":{"metrics":{"position_90plus":104,"player_state_sha256":"B"},"save_sha256":"b","ledger_sha256":"b"}}
        with patch.object(p,"read_results",side_effect=[(a,[]),(b,["Pause1.json"])]):
            report=p.compare(self.plan,Path("plan"))
        self.assertEqual(report["paired"]["Reg2026"]["delta_challenger_minus_parent"]["position_90plus"],3)
        self.assertFalse(report["paired"]["Reg2026"]["player_state_equal"])
        self.assertEqual(report["challenger_pause_files"],["Pause1.json"])
    def test_lean_route_must_be_pinned(self):
        self.plan["detail"]="lean"
        self.cfg["detail"]="lean"
        with patch.object(p,"hash_file",return_value="manifest"):
            p.guard_cfg(self.cfg,self.plan,Path("plan"),"parent")
            self.cfg["detail"]="all"
            with self.assertRaises(Exception):
                p.guard_cfg(self.cfg,self.plan,Path("plan"),"parent")
        self.assertIn('"--detail" "lean"',p.driver_command(self.plan,Path("plan"),"parent"))
    def test_partial_preserves_unmatched_checkpoint(self):
        entry={"metrics":{"position_90plus":101,"player_state_sha256":"A"},
               "save_sha256":"a","ledger_sha256":"a"}
        a={"Reg2026":entry}
        b={"Reg2026":entry,"Post2026":entry}
        with patch.object(p,"read_results",side_effect=[(a,["cap failure"]),(b,[])]):
            report=p.compare(self.plan,Path("plan"),partial=True)
        self.assertEqual(list(report["challenger_only"]),["Post2026"])
        self.assertEqual(report["parent_pause_files"],["cap failure"])
        self.assertTrue(report["partial"])
    def test_receipt_only_accepts_runtime_hash_change(self):
        def receipt(sha,db="unchanged"):
            return {"files":[{"path":"MaddenMods.dll","sha256":sha},{"path":"data0/StreamedData.db","sha256":db}],
                    "mods":[{"id":"borderless-window","assets":[{"id":"display-dll","sha256":sha}]}]}
        with patch.object(p,"in_research",side_effect=lambda x:x):
            with patch.object(p,"stable_json",side_effect=[receipt("aaa"),receipt("bbb")]):
                p.receipt_runtime_change(Path("parent"),Path("challenger"),"aaa","bbb")
            with patch.object(p,"stable_json",side_effect=[receipt("aaa"),receipt("bbb","unexpected")]):
                with self.assertRaises(ValueError):
                    p.receipt_runtime_change(Path("parent"),Path("challenger"),"aaa","bbb")
    def test_trial70_resume_rejects_missing_parity_gate(self):
        self.plan["mode"]="parent/challenger"
        branch=self.plan["arms"]["challenger"]
        branch.update(calibration=70,bridge="pinned-bridge",offline_sha256="pinned-sha")
        self.cfg["slot"]="slot2"
        path=Path("plan")
        with patch.object(p,"hash_file",return_value="manifest"):
            self.cfg["paired_experiment"]=p.guard_cfg(self.cfg,self.plan,path,"challenger")
            with self.assertRaisesRegex(ValueError,"original exact parity gate"):
                p.guard_cfg(self.cfg,self.plan,path,"challenger",resume=True)
            seed,comp=p.branch_files(path.parent,self.plan,"challenger")
            self.cfg["paired_parity"]={"calibration":70,"bridge":"pinned-bridge","offline_sha256":"pinned-sha",
                                      "seed_path":str(seed),"ledger_path":str(comp)}
            p.guard_cfg(self.cfg,self.plan,path,"challenger",resume=True)
    def test_before_market_boundary_is_opt_in_and_pinned(self):
        self.plan["before_market"]=True
        with patch.object(p,"hash_file",return_value="manifest"):
            with self.assertRaisesRegex(ValueError,"market boundary"):
                p.guard_cfg(self.cfg,self.plan,Path("plan"),"parent")
            self.cfg["paired_before_market"]=True
            p.guard_cfg(self.cfg,self.plan,Path("plan"),"parent")
        d=p.full.Driver.__new__(p.full.Driver)
        d.cfg={"detail":"lean"}
        self.assertIsNone(d.checkpoint("offseason-hub"))
        d.cfg["paired_before_market"]=True
        self.assertEqual(d.checkpoint("offseason-hub"),"BeforeMarket")
        self.assertIsNone(d.checkpoint("ufa-player-hub"))
    def test_explicit_route(self):
        cmd=p.driver_command(self.plan,Path("plan"),"parent")
        self.assertIn('"--paired-plan" "plan"',cmd)
        self.assertIn('"--slot" "slot1"',cmd)
        self.assertIn('"--seasons" "2"',cmd)
        self.assertNotIn('"--seasons"',p.driver_command(self.plan,Path("plan"),"parent",resume=True))
        self.assertIn('"--resume"',p.driver_command(self.plan,Path("plan"),"parent",resume=True))

if __name__=="__main__":
    unittest.main()
