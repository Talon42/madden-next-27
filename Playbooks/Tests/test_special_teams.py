import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"Tools"))
from special_teams import Player, kickoff_blockers, pick_blockers, rank_returners, resolve_lineup

class SpecialTeams(unittest.TestCase):
    def test_best_returner_can_be_any_position_and_must_be_available(self):
        players=[Player(7,1,94,40),Player(2,8,95,88),Player(5,17,99,35,False),
                 Player(4,4,95,66)]
        self.assertEqual(rank_returners(players),[2,4,7])

    def test_bottom_of_depth_and_skip_duplicate_roles_or_injuries(self):
        players=[Player(1,1,90,99),Player(2,1,96,42),Player(3,1,85,55),
                 Player(4,4,85,81),Player(5,4,50,75),Player(6,4,60,77,False)]
        depth={(1,0):1,(1,1):2,(1,2):3,(4,0):4,(4,1):5,(4,2):6}
        self.assertEqual(pick_blockers(players,depth,[2],2),(3,5))
        self.assertEqual(pick_blockers(players,depth,[2,3],1),(5,))
        self.assertIsNone(pick_blockers(players,depth,[2,3,5],1))

    def test_cross_listed_starter_not_reused_as_reserve(self):
        players=[Player(1,1,80,62),Player(2,4,74,81)]
        depth={(1,0):1,(4,1):1,(4,2):2,(4,0):2}
        self.assertIsNone(pick_blockers(players,depth,[],1))


    def test_kickoff_group_order_and_bottom_of_depth(self):
        players = [Player(i, p, 30, 60) for i,p in ((1,4),(2,4),(3,1),(4,13),(5,6),(6,4),(7,14),(8,6))]
        depth = {(4,0):1,(4,1):2,(1,3):3,(13,2):4,(6,1):5,(4,2):6,(14,1):7,(6,0):8}
        self.assertEqual(kickoff_blockers(players,depth), (6,2,3,4,5))
        self.assertEqual(kickoff_blockers(players,depth,[2,6,3]), (4,5))

    def test_full_kickoff_lineup_uses_lb_when_te_and_rb_are_already_needed(self):
        players = [Player(1,4,95,60),Player(2,1,40,60),Player(3,13,50,60)]
        depth = {(4,1):1,(1,1):2,(13,1):3}
        self.assertIsNone(resolve_lineup(players,depth,[(21,1),(1,2),(2,1)]))
        self.assertEqual(resolve_lineup(players,depth,[(21,1),(1,2),(2,1)],True),(1,2,3))


    def test_joint_reassigns_native_conflict_with_an_unlisted_reserve(self):
        players = [Player(1,4,99,50),Player(2,6,20,55),Player(3,13,30,80)]
        depth = {(4,1):1,(6,1):2,(2,0):3}
        slots = [(21,1),(4,2),(2,1)]
        self.assertIsNone(resolve_lineup(players,depth,slots,True))
        self.assertEqual(resolve_lineup(players,depth,slots,True,True,True),(1,2,3))

    def test_joint_does_not_steal_a_real_starter_for_an_fb_spot(self):
        players = [Player(1,4,99,50),Player(2,6,20,55),Player(3,13,30,80)]
        depth = {(4,1):1,(6,1):2,(2,0):3,(13,0):3}
        self.assertIsNone(resolve_lineup(players,depth,[(21,1),(4,2),(2,1)],True,True,True))

if __name__=="__main__":
    unittest.main()
