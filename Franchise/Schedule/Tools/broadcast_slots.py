"""Offline 18-week broadcast planner. Returns a validated plan or fails closed."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from random import Random

from holiday_slots import christmas_slots, week_one_thursday

REST_MINUTES = 96 * 60


@dataclass(frozen=True)
class Slot:
    day: date
    minute: int
    label: str

    @property
    def utc(self):
        # Modern US Eastern fall-back; all scheduled kicks are after 02:00 ET.
        november = date(self.day.year, 11, 1)
        ends = november + timedelta(days=(6 - november.weekday()) % 7)
        offset = 240 if 3 <= self.day.month and self.day < ends else 300
        return self.day.toordinal() * 1440 + self.minute + offset


def validate_rest(plan):
    """Plan rows: (week, away, home, Slot). Includes every regular game."""
    clubs = defaultdict(list)
    for week, away, home, slot in plan:
        for team in (away, home):
            clubs[team].append((slot.utc, week))
    for team, games in clubs.items():
        games.sort()
        for (a, wa), (b, wb) in zip(games, games[1:]):
            if b - a < REST_MINUTES:
                raise ValueError(f"{team}: Weeks {wa} and {wb} are less than 96 hours apart")


def _matching(games, slots, compatible, rng):
    domains = [[i for i, slot in enumerate(slots) if compatible(game, slot)] for game in games]
    for domain in domains:
        rng.shuffle(domain)
    chosen = {}
    def assign(g, seen):
        for i in domains[g]:
            if i in seen:
                continue
            seen.add(i)
            if i not in chosen or assign(chosen[i], seen):
                chosen[i] = g
                return True
        return False
    for g in sorted(range(len(games)), key=lambda j: len(domains[j])):
        if not assign(g, set()):
            return None
    return [(games[g], slots[i]) for i, g in chosen.items()]


def plan_broadcast(season_index, games):
    year = 2026 + season_index
    first = week_one_thursday(year)
    weeks = defaultdict(list)
    by_team = Counter()
    for phase, w, a, h in games:
        if phase == "REG":
            weeks[w].append((a, h))
            by_team.update((a, h))
    if set(weeks) != set(range(1, 19)) or len(by_team) != 32 or set(by_team.values()) != {17}:
        raise ValueError("Expected a complete 17-game schedule with one bye per team")
    if any(len({team for game in v for team in game}) != 2 * len(v) for v in weeks.values()):
        raise ValueError("A team is double-booked")
    nov = date(year, 11, 1)
    turkey = nov + timedelta(days=(3 - nov.weekday()) % 7 + 21)
    tw = 1 + (turkey - first).days // 7
    hosts = ("Lions", "Cowboys")
    if not set(hosts).issubset(h for _, h in weeks[tw]):
        if not season_index or not set(hosts).issubset(h for _, h in weeks[12]):
            raise ValueError("Cannot preserve both Thanksgiving home games")
        weeks[tw], weeks[12] = weeks[12], weeks[tw]
    fixed = defaultdict(dict)
    for team, m in zip(hosts, (780, 990)):
        game, = (g for g in weeks[tw] if g[1] == team)
        fixed[tw][game] = Slot(turkey, m, "thanksgiving")
    calendar_games = [('REG', w, a, h) for w, group in weeks.items() for a,h in group]
    for w, day, m, a, h in christmas_slots(season_index, calendar_games):
        fixed[w][a,h] = Slot(day, m, "christmas")
    next_fixed = {(w, team): slot.utc for w, games in fixed.items()
                  for matchup, slot in games.items() for team in matchup}
    christmas = date(year, 12, 25)
    for attempt in range(64):
        rng = Random(2026 + season_index * 1000 + attempt)
        previous = {}
        plan = []
        for w in range(1, 19):
            th = first + timedelta(weeks=w-1)
            sat, sun, mon = (th + timedelta(days=d) for d in (2, 3, 4))
            feature = [Slot(d, m, k) for d, m, k in ((th, 1220 if w == tw else 1215, "thursday"),
                       (sun, 1220, "sunday-night"), (mon, 1215, "monday"))
                       if (w < 18 or d == sun) and d != christmas]
            if w >= 16 and sat != christmas:
                feature += [Slot(sat, 990, "saturday"), Slot(sat, 1200, "saturday")]
            normal = [g for g in weeks[w] if g not in fixed[w]]
            def filter_rest(g, slot):
                return all(slot.utc - previous.get(team, 0) >= REST_MINUTES
                           and next_fixed.get((w+1,team), 10**10) - slot.utc >= REST_MINUTES for team in g)
            if not all(filter_rest(g, s) for g, s in fixed[w].items()):
                break
            matched = None
            filler = len(normal) - len(feature)
            # A Sunday Christmas has exactly three games; move the other
            # ordinary Sunday games to Saturday daytime, not to Christmas.
            ordinary = sat if sun == christmas else sun
            early = 780
            late = 900 if ordinary == sat else 985
            if christmas.weekday() == 2 and th == christmas + timedelta(days=1) and attempt >= 16:
                late = 990
            # Keep a useful late Sunday window, but expand it if rest requires.
            for nl in range(min(4, filler), filler+1):
                ordinary_slots = [Slot(ordinary, early, "daytime")] * (filler-nl) + [
                    Slot(ordinary, late, "daytime")] * nl
                if ordinary == sun and nl >= 3 and attempt % 4 != 3:
                    ordinary_slots[-1] = Slot(ordinary, 965, "daytime")
                matched = _matching(sorted(normal), feature + ordinary_slots, filter_rest, rng)
                if matched is not None:
                    break
            if matched is None:
                break
            for (a, h), slot in [*matched, *fixed[w].items()]:
                previous[a] = previous[h] = slot.utc
                plan.append((w,a,h,slot))
        else:
            validate_rest(plan)
            if len(plan) != 272 or Counter((a,h) for _,a,h,_ in plan) != Counter((a,h) for _,_,a,h in calendar_games):
                raise ValueError("Broadcast pass changed a matchup")
            return sorted(plan, key=lambda item: (item[0], item[3].utc, item[1], item[2]))
    raise ValueError("Could not fit all television slots with 96 hours of rest; no plan returned")
