"""Team-relative Madden 05 Patch 6 PIMP (VA 70AE00)."""
from collections import defaultdict

GROUP = (0, 1, 2, 3, 4, 5, 6, 7, 6, 5, 8, 8, 9, 10, 11, 10, 12, 13, 14, 15, 16)
WEIGHT = (125, 120, 93, 112, 93, 110, 105, 97, 115, 115, 107, 107, 112, 107, 107, 75, 62)
CLUBS = frozenset(range(1, 33))
FREE_AGENT = 1009


def native_room(players):
    """Return scores for one native cursor of (position, stored OVR) pairs."""
    players = list(players)
    if not players:
        return []
    sizes = [0] * len(WEIGHT)
    totals = [0] * len(WEIGHT)
    groups = []
    for position, ovr in players:
        if not 0 <= position < len(GROUP) or not 0 <= ovr <= 99:
            raise ValueError(f"Invalid position/OVR: {position}, {ovr}")
        group = GROUP[position]
        groups.append(group)
        sizes[group] += 1
        totals[group] += ovr
    mean = sum(totals) // len(players)
    result = []
    for (_, ovr), group in zip(players, groups, strict=True):
        score = (ovr + ovr // 4 if sizes[group] == 1
                 else 2 * ovr - totals[group] // sizes[group])
        result.append(min(99, max(0, (score + 50 - mean) * WEIGHT[group] // 100)))
    return result


def opening_values(players):
    """Resolve (club ID, final position, final OVR, existing IMP, generated rookie).

    Existing unsigned players keep authored values, including zero; an explicitly
    generated unsigned rookie may default to zero. Unknown veterans remain None.
    Affiliations are mapped Madden 05 opening IDs, never raw foreign team codes.
    """
    output = []
    clubs = defaultdict(list)
    for team, position, ovr, existing, rookie in players:
        index = len(output)
        if team in CLUBS:
            clubs[team].append((index, position, ovr))
            output.append(None)
        elif team == FREE_AGENT:
            if existing is not None and not 0 <= existing <= 127:
                raise ValueError(f"Invalid stored free-agent PIMP: {existing}")
            output.append(existing if existing is not None else 0 if rookie else None)
        else:
            raise ValueError(f"Invalid opening team ID: {team}")
    for club in clubs.values():
        values = native_room((pos, ovr) for _, pos, ovr in club)
        for (index, _, _), score in zip(club, values, strict=True):
            output[index] = score
    return output
