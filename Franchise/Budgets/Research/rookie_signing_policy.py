"""Offline design proof only; never writes saves or invokes a native process."""
from dataclasses import dataclass, replace
from enum import Enum
from collections import Counter

class State(Enum):
    SIGN = 'sign'
    ALREADY = 'already signed to drafting club'
    SKIP = 'not a human-owned picked rookie'
    CAP = 'native cap conflict'
    SIZE = 'native roster conflict'
    HOLD = 'unknown or stale evidence'

@dataclass(frozen=True)
class Pick:
    slot: int
    player: int
    club: int
    current_club: int
    human: bool
    term: int = 0
    remaining: int = 0
    pending: bool = False
    native_status: int = 1
    reliable: bool = True

def decision(pick, phase=175, week=22, stage=20):
    """Native status from read-only 72F770, never a substitute cap estimate."""
    if (phase, week, stage) != (175, 22, 20):
        return State.SKIP
    if not pick.reliable or pick.pending:
        return State.HOLD
    if not (0 <= pick.slot < 224 and 0 <= pick.player < 32767 and
            0 <= pick.club < 32 and pick.human):
        return State.SKIP
    if pick.current_club == pick.club:
        return State.ALREADY if (pick.term == pick.remaining == 4) else State.HOLD
    if pick.current_club != 1015 or pick.term or pick.remaining:
        return State.HOLD
    return {1: State.SIGN, 0x11: State.CAP, 0x12: State.SIZE}.get(
        pick.native_status, State.HOLD)

def plan(picks, phase=175, week=22, stage=20):
    """Order by actual pick. A duplicate slot or player is uncertain, never signed."""
    slots = Counter(p.slot for p in picks)
    players = Counter(p.player for p in picks)
    return [(p, State.HOLD if slots[p.slot] != 1 or players[p.player] != 1
             else decision(p, phase, week, stage))
            for p in sorted(picks, key=lambda p: p.slot)]

def can_advance(picks, phase=175, week=22, stage=20):
    """Design requirement only. No native veto hook has yet been certified."""
    if (phase, week, stage) != (175, 22, 20):
        return True
    return all(s in (State.ALREADY, State.SKIP) for _,s in plan(picks))

def test():
    p=Pick(0,123,1,1015,True)
    assert decision(p)==State.SIGN
    assert decision(replace(p,native_status=0x11))==State.CAP
    assert decision(replace(p,native_status=0x12))==State.SIZE
    assert decision(replace(p,native_status=0x22))==State.HOLD
    assert decision(replace(p,pending=True))==State.HOLD
    assert decision(replace(p,reliable=False))==State.HOLD
    assert decision(replace(p,human=False))==State.SKIP
    assert decision(replace(p,current_club=1009))==State.HOLD
    assert decision(replace(p,current_club=1,term=4,remaining=4))==State.ALREADY
    assert decision(replace(p,current_club=1,term=7,remaining=7))==State.HOLD
    assert decision(replace(p,slot=224))==State.SKIP
    assert decision(replace(p,club=32))==State.SKIP
    assert decision(replace(p,player=32767))==State.SKIP
    for stage in range(24):
        if stage!=20: assert decision(p,stage=stage)==State.SKIP
    assert decision(p,phase=25,week=0)==State.SKIP
    assert decision(p,week=21)==State.SKIP
    assert plan([p,replace(p,slot=1)])[0][1]==State.HOLD
    assert plan([p,replace(p,player=321)])[1][1]==State.HOLD
    assert not can_advance([p])
    assert not can_advance([replace(p,native_status=0x11)])
    assert not can_advance([replace(p,native_status=0x12)])
    assert not can_advance([replace(p,pending=True)])
    assert can_advance([replace(p,current_club=1,term=4,remaining=4)])
    assert can_advance([replace(p,human=False)])
    assert can_advance([p],stage=19)
    # Simulates consecutive native checks as prior commitments consume headroom.
    q=replace(p,slot=1,player=124)
    assert [s for _,s in plan([q,p])]==[State.SIGN,State.SIGN]
    p=replace(p,current_club=1,term=4,remaining=4)
    q=replace(q,native_status=0x11)
    assert [s for _,s in plan([q,p])]==[State.ALREADY,State.CAP]
    assert not can_advance([p,q])
    q=replace(q,native_status=1)
    assert decision(q)==State.SIGN
    q=replace(q,current_club=1,term=4,remaining=4)
    assert can_advance([p,q])
    assert all(s==State.ALREADY for _,s in plan([q,p]))
    print('PASS: draft-only scope, eligibility, native status routing, duplicates, CPU exclusion, sequential capacity recheck, repeat idempotence and close gate policy. No native execution.')

if __name__=='__main__':
    test()
