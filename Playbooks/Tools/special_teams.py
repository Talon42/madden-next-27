"""Offline return personnel policy: never use TE1/RB1 as a replacement blocker."""
from dataclasses import dataclass
from typing import Iterable, Mapping

RB = 1
TE = 4
LB = (13, 14, 15)
OL = tuple(range(5, 10))
KICKOFF_ORDER = ((TE,), (RB,), LB, OL)

def protected_starters(depth):
    return {pid for (pos, rank), pid in depth.items()
            if 0 <= pos <= 20 and (rank == 0 or (pos == 14 and rank == 1))}

@dataclass(frozen=True)
class Player:
    player_id: int
    position: int
    kick_return: int
    run_block: int
    available: bool = True

def rank_returners(roster: Iterable[Player]) -> list[int]:
    """Eligible players sorted by descending KR; stable ID breaks equal scores."""
    return [p.player_id for p in sorted(
        (p for p in roster if p.available),
        key=lambda p: (-p.kick_return, p.player_id))]

def pick_blockers(roster: Iterable[Player],
                  depth: Mapping[tuple[int, int], int],
                  occupied: Iterable[int], count: int) -> tuple[int, ...] | None:
    """Depth ranks are zero based. Return None, not a starter, when short."""
    if count < 0:
        raise ValueError("Negative blocker count")
    by_id = {p.player_id:p for p in roster if p.available}
    used = set(occupied) | {pid for (pos, rank), pid in depth.items()
                            if pos in (TE, RB) and rank == 0}
    candidates: dict[int, tuple[int, int, int, int]] = {}
    for (pos, rank), pid in depth.items():
        p = by_id.get(pid)
        if pos not in (TE, RB) or rank <= 0 or p is None or p.position != pos or pid in used:
            continue
        # Deepest first across both rooms, then better block rating, then TE.
        score = (-rank, -p.run_block, 0 if pos == TE else 1, pid)
        if pid not in candidates or score < candidates[pid]:
            candidates[pid] = score
    ranked = tuple(sorted(candidates, key=candidates.__getitem__))
    return ranked[:count] if len(ranked) >= count else None

def kickoff_blockers(roster, depth, occupied=()):
    """Reserve TE, RB, LB, OL in order; deepest first within a group."""
    by_id = {p.player_id: p for p in roster if p.available}
    used = set(occupied) | protected_starters(depth)
    groups = {p:g for g, positions in enumerate(KICKOFF_ORDER) for p in positions}
    possible = {}
    for (pos, rank), pid in depth.items():
        p = by_id.get(pid)
        if pos not in groups or rank <= 0 or p is None or p.position != pos or pid in used:
            continue
        score = (groups[pos], -rank, -p.run_block, pid)
        if pid not in possible or score < possible[pid]:
            possible[pid] = score
    return tuple(sorted(possible, key=possible.__getitem__))
def unseen_reserves(roster, depth, occupied):
    starters = protected_starters({k: v for k, v in depth.items() if k[0] != 2})
    groups={p:g for g, ps in enumerate(((4,),(1,),(13,14,15),(5,6,7,8,9))) for p in ps}
    bypos={p:max((rank for (pos,rank) in depth if pos==p), default=0)+1 for p in groups}
    out=tuple(sorted((p for p in roster if p.available and p.position in groups
                       and p.player_id not in starters and p.player_id not in occupied
                       and not any(pos==p.position and pid==p.player_id for (pos,_),pid in depth.items())),
                     key=lambda p:(groups[p.position],-bypos[p.position],-p.run_block,p.player_id)))
    return out
def resolve_lineup(roster, depth, slots, expand=False, joint=False, reserve=False):
    """Choose complete 11 unique IDs or fail. Does not run in Madden."""
    roster=list(roster)
    if joint:
        strict=resolve_lineup(roster,depth,slots,True)
        if strict is not None:return strict
    valid={p.player_id:p for p in roster if p.available}
    result=[None]*len(slots)
    ret_indices=sorted((i for i,(q,d) in enumerate(slots) if q==21),
                       key=lambda i:slots[i][1])
    eligible=rank_returners(roster)
    if len(eligible)<len(ret_indices):return None
    used=set()
    for i,pid in zip(ret_indices,eligible):
        result[i]=pid
        used.add(pid)
    joint = joint and expand and bool(ret_indices) and all(q != 22 for q,_ in slots)
    fallback=kickoff_blockers(roster,depth,used) if joint else ()
    if joint and reserve:
        fallback += tuple(p.player_id for p in unseen_reserves(roster,depth,used))
        # The added players are unlisted, but the requested position order still wins.
        group = {p:i for i, positions in enumerate(KICKOFF_ORDER) for p in positions}
        fallback = tuple(sorted(fallback, key=lambda pid: group[valid[pid].position]))
    starters=protected_starters(depth)
    opts={}
    active=[(i,q,d) for i,(q,d) in enumerate(slots) if q!=21]
    for i,q,d in active:
        if q==2 and expand:
            pool=fallback if joint else kickoff_blockers(roster,depth,used)
        elif q==2:
            pool=[]
            ex=used.copy()
            while nxt:=pick_blockers(roster,depth,ex,1):
                pool.append(nxt[0])
                ex.add(nxt[0])
        elif q==22:
            pool=[depth.get((q,d-1))]
        else:
            incumbent=depth.get((q,d-1))
            pool=[incumbent]+[p for (k,_),p in sorted(depth.items()) if k==q and (not joint or p not in starters)]
            if joint and 0 <= q <= 18:
                pool.extend(fallback)
        opts[i]=tuple(dict.fromkeys(p for p in pool if p in valid and p not in used))
    # Fix the lowest-ranked available blocker before filling flexible slots.
    # Any losing assignment backtracks without ever choosing a starter blocker.
    priorities={i:(q!=2,len(opts[i]),i) for i,q,_ in active}
    order=sorted(opts,key=priorities.__getitem__)
    def match(at):
        if at==len(order):return True
        i=order[at]
        for p in opts[i]:
            if p in used:continue
            used.add(p);result[i]=p
            if match(at+1):return True
            used.remove(p);result[i]=None
        return False
    return tuple(result) if match(0) else None


