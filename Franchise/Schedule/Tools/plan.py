"""Pure matchup planner; no file, save, or engine writes."""
from collections import Counter, defaultdict
from itertools import permutations
from validate import DIV, DIVISIONS, check

AFC = tuple(DIVISIONS)[:4]
NFC = tuple(DIVISIONS)[4:]
TEAMS = frozenset(DIV)
DIV_TEAMS = {d: frozenset(s.split()) for d, s in DIVISIONS.items()}


def resolve(league):
    """Map known mascots to unique native team IDs; never match on city."""
    result = {}
    used_ids = set()
    for mascot, native_id in league:
        team = "Redskins" if mascot == "Commanders" else mascot
        if (team not in TEAMS or team in result or native_id in used_ids
                or type(native_id) is not int or not 0 <= native_id < 1024):
            raise ValueError("Unknown or ambiguous native team")
        result[team] = native_id
        used_ids.add(native_id)
    if result.keys() != TEAMS:
        raise ValueError("Expected 32 active NFL teams")
    return result


def inspect(games, pre_weeks, reg_weeks, host_conference=None):
    dates, homes, games_by_week, pairings = set(), Counter(), Counter(), Counter()
    for phase, week, away, home in games:
        if phase not in ("PRE", "REG") or not 1 <= week <= (
            pre_weeks if phase == "PRE" else reg_weeks
        ):
            raise ValueError("Invalid phase or week")
        for team in away, home:
            key = phase, week, team
            if team not in TEAMS or key in dates:
                raise ValueError("Invalid team or doubleheader")
            dates.add(key)
        games_by_week[phase, week] += 1
        if phase == "REG":
            homes[home] += 1
            pairings[away, home] += 1
    if any(games_by_week["PRE", w] != 16 for w in range(1, pre_weeks + 1)):
        raise ValueError("Incomplete preseason")
    if any(not games_by_week["REG", w] for w in range(1, reg_weeks + 1)):
        raise ValueError("Empty regular-season week")
    for t in TEAMS:
        if sum(("REG", w, t) in dates for w in range(1, reg_weeks + 1)) != reg_weeks - 1:
            raise ValueError(f"{t} must have exactly one bye")
        if homes[t] != 8 + (DIV[t][0] == host_conference):
            raise ValueError(f"{t} has the wrong home/away split")
        for u in TEAMS - {t}:
            if DIV[t] == DIV[u]:
                if pairings[t, u] != 1:
                    raise ValueError(f"Missing or repeated divisional series: {t}, {u}")
            elif pairings[t, u] + pairings[u, t] > 1:
                raise ValueError(f"Repeated nondivision pairing: {t}, {u}")
    return pairings


def opening(csv_rows):
    """Validate the canonical CSV and return phase-relative matchups."""
    games = tuple((p, int(w), a, h) for p, w, a, h in csv_rows)
    check(games)
    inspect(games, 3, 18, "N")
    return games


def rollover(stock, ranks, season_index, preferred=None):
    """Expand one stock year; ranks are final native tiebroken division ranks.

    The caller is responsible for proving creation/ownership, capturing the
    prior standings and providing a complete unplayed native schedule.
    """
    if type(season_index) is not int or season_index < 1:
        raise ValueError("Rollover requires a later franchise season")
    stock = tuple(stock)
    pairings = inspect(stock, 4, 17)
    if ranks.keys() != TEAMS:
        raise ValueError("Missing division ranks")
    rank_order = {}
    for division, teams in DIV_TEAMS.items():
        if {ranks[t] for t in teams} != {1, 2, 3, 4}:
            raise ValueError(f"Expected unique final ranks in {division}")
        rank_order[division] = sorted(teams, key=ranks.__getitem__)

    def meets(a, b):
        return bool(pairings[a, b] or pairings[b, a])

    full = {}
    for a in AFC:
        divisions = [n for n in NFC if all(
            meets(t, u) for t in DIV_TEAMS[a] for u in DIV_TEAMS[n]
        )]
        if len(divisions) != 1:
            raise ValueError(f"Missing or ambiguous stock cross-conference rotation for {a}")
        full[a] = divisions[0]
    if set(full.values()) != set(NFC):
        raise ValueError("Stock cross-conference rotation is not one-to-one")

    options = []
    for order in permutations(NFC):
        pairs = tuple(zip(AFC, order))
        if any(n == full[a] or any(meets(t, u) for t, u in
                zip(rank_order[a], rank_order[n])) for a, n in pairs):
            continue
        matches = sum(preferred.get(a) == n for a, n in pairs) if preferred else 0
        options.append((-matches, order))
    if not options:
        raise ValueError("No non-overlapping same-rank pairing")

    weeks = defaultdict(list)
    for game in stock:
        if game[0] == "REG":
            weeks[game[1]].append(game)
    extra_week = next((w for w in range(17, 0, -1) if len(weeks[w]) == 16
                       and all(DIV[a] == DIV[h] for _, _, a, h in weeks[w])), 18)
    expanded = [(p, 18 if p == "REG" and w == extra_week else w, a, h)
                for p, w, a, h in stock if p != "PRE" or w != 4]
    nfc_hosts = season_index % 2 == 0
    for a, n in zip(AFC, min(options)[1]):
        for afc, nfc in zip(rank_order[a], rank_order[n]):
            away, home = (afc, nfc) if nfc_hosts else (nfc, afc)
            expanded.append(("REG", extra_week, away, home))
    inspect(expanded, 3, 18, "N" if nfc_hosts else "A")
    return tuple(sorted(expanded, key=lambda g: (g[0], g[1])))
