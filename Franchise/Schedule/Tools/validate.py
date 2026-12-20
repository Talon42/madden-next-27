"""Offline checks for the 2026 matchup reference. Python 3.10+."""
import csv
from pathlib import Path
from collections import Counter, defaultdict

DIVISIONS = {
    "AE": "Bills Dolphins Patriots Jets", "AN": "Ravens Bengals Browns Steelers",
    "AS": "Texans Colts Jaguars Titans", "AW": "Broncos Chiefs Raiders Chargers",
    "NE": "Cowboys Giants Eagles Redskins", "NN": "Bears Lions Packers Vikings",
    "NS": "Falcons Panthers Saints Buccaneers", "NW": "Cardinals Rams 49ers Seahawks",
}
DIV = {t: d for d, teams in DIVISIONS.items() for t in teams.split()}


def check(rows):
    played = defaultdict(set)
    hosts = Counter()
    games = Counter()
    for phase, week, away, home in rows:
        week = int(week)
        if phase not in ('PRE', 'REG') or not 1 <= week <= (3 if phase == 'PRE' else 18):
            raise ValueError((phase, week))
        for team in (away, home):
            if team not in DIV or week in played[phase, team]:
                raise ValueError((team, phase, week))
            played[phase, team].add(week)
        if phase == 'REG':
            hosts[home] += 1
            games[away, home] += 1
            if week == 18 and DIV[away] != DIV[home]:
                raise ValueError((away, home))
    byes = defaultdict(list)
    for team, division in DIV.items():
        missing = set(range(1, 19)) - played['REG', team]
        if len(played['PRE', team]) != 3 or len(missing) != 1 or not missing <= set(range(5, 15)):
            raise ValueError((team, missing))
        byes[missing.pop()].append(team)
        if hosts[team] != (9 if division.startswith('N') else 8):
            raise ValueError((team, hosts[team]))
        for other in DIV:
            if other == team:
                continue
            if DIV[other] == division:
                if games[team, other] != 1:
                    raise ValueError((team, other))
            elif games[team, other] + games[other, team] > 1:
                raise ValueError((team, other))
    return dict(sorted(byes.items()))


if __name__ == '__main__':
    with (Path(__file__).resolve().parents[1] / "Assets/2026.csv").open(newline='') as f:
        rows = csv.reader(f)
        next(rows)
        for week, teams in check(rows).items():
            print(week, ', '.join(teams))
