"""Research-only opening-2026 defense mapping. Python 3, no external packages."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
from statistics import correlation, mean
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
BASE = "https://github.com/nflverse/nflverse-data/releases/download/"
ROLES = ("HC", "OC", "DC", "ST")
# Target club: historical season, team, first and last REG week. Staff name
# comes from the opener CSV unless actual play-caller is listed here.
OVERRIDES = {"BAL": "Jesse Minter", "MIA": "Jeff Hafley", "NYJ": "Aaron Glenn",
             "SEA": "Mike Macdonald", "TB": "Todd Bowles", "TEN": "Robert Saleh"}
NO_WITNESS = {"BUF", "CLE", "DAL", "LAC", "LV", "WAS"}
HISTORY = {
    "ARI": [(2024,"ARI",1,18)], "BAL": [(2025,"LAC",1,18),(2024,"LAC",1,18)],
    "CAR": [(2024,"CAR",1,18)], "CHI": [(2024,"NO",1,8)],
    "DEN": [(2024,"DEN",1,18)], "GB": [(2022,"PHI",1,18)],
    "HOU": [(2025,"HOU",4,18)], "IND": [(2024,"CIN",1,18)],
    "KC": [(2024,"KC",1,18)], "LAR": [(2024,"LA",1,18)],
    "MIA": [(2025,"GB",1,18),(2024,"GB",1,18)], "MIN": [(2024,"MIN",1,18)],
    "NE": [(2025,"NE",2,18)], "NYG": [(2025,"TEN",1,18),(2024,"TEN",1,18)],
    "NYJ": [(2024,"DET",1,18)], "PHI": [(2024,"PHI",1,18)],
    "PIT": [(2025,"LV",1,18),(2024,"LV",1,18)],
    "SEA": [(2024,"SEA",1,18)], "SF": [(2023,"LA",1,18)],
    "TB": [(2024,"TB",1,18)], "TEN": [(2025,"SF",1,18)],
}

def csv_rows(raw):
    return csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))

def download(relative):
    url = BASE + relative
    with urlopen(url, timeout=90) as response:
        raw = response.read()
    return raw, {"url": url, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}

def num(row, name, default=0):
    val = row.get(name)
    return int(float(val)) if val not in (None, "", "NA") else default

def load_season(year):
    chart, chart_pin = download(f"ftn_charting/ftn_charting_{year}.csv")
    pbp, pbp_pin = download(f"pbp/play_by_play_{year}.csv.gz")
    charted = {}
    for row in csv_rows(chart):
        key = (row["nflverse_game_id"], row["nflverse_play_id"])
        if not key[0] or key[1] in ("", "NA"):
            continue
        values = tuple(num(row, field, -1) for field in
                       ("n_defense_box", "n_pass_rushers", "n_blitzers", "n_offense_backfield"))
        if key in charted and charted[key] != values:
            raise ValueError(("conflicting chart rows", year, key))
        charted[key] = values

    coverage = Counter()
    samples = {"box": [], "rush": []}
    for row in csv_rows(gzip.decompress(pbp)):
        if row["season_type"] != "REG" or row["play_type"] not in ("run", "pass"):
            continue
        down, qtr, dist, margin, field = (num(row, f, -999) for f in
            ("down", "qtr", "ydstogo", "score_differential", "yardline_100"))
        if not (1 <= down <= 4 and 1 <= qtr <= 3 and 1 <= dist <= 30 and
                abs(margin) <= 14 and 1 <= field <= 99):
            continue
        if num(row, "qb_kneel") or num(row, "qb_spike"):
            continue
        team, offense = row["defteam"], row["posteam"]
        if not team or not offense:
            continue
        key = (row["game_id"], row["play_id"])
        box, rush, blitz, backs = charted.get(key, (-1, -1, -1, -1))
        situation = (down, 0 if dist <= 3 else 1 if dist <= 7 else 2 if dist <= 10 else 3,
                     -1 if margin < -3 else 1 if margin > 3 else 0, int(field <= 20))
        base = (team, offense, num(row, "week"), situation)
        if down <= 2:
            coverage["box_eligible"] += 1
            if 4 <= box <= 11:
                samples["box"].append((*base, min(3, max(-1, backs)), 7-box,
                                       int(box <= 6), int(box >= 8)))
        if num(row, "qb_dropback") == 1:
            coverage["rush_eligible"] += 1
            if 1 <= rush <= 11:
                samples["rush"].append((*base, 0, int(rush >= 5), int(blitz > 0), int(blitz >= 0)))
    evidence = {}
    for metric, sample in samples.items():
        coverage[f"{metric}_charted"] = len(sample)
        totals, defense_totals = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
        for defense, offense, _, situation, backs, val, _, _ in sample:
            for group in ((offense, situation, backs), (None, situation, backs),
                          (None, situation[:2], backs), (None, (), 0)):
                for cell in (totals[group], defense_totals[(defense, group)]):
                    cell[0] += 1
                    cell[1] += val
        evidence[metric] = defaultdict(lambda: [0, 0, 0., 0, 0])
        for defense, offense, week, situation, backs, val, diag1, diag2 in sample:
            for group in ((offense, situation, backs), (None, situation, backs),
                          (None, situation[:2], backs), (None, (), 0)):
                n, total = totals[group]
                m, own = defense_totals[(defense, group)]
                if n-m >= 25:
                    expected = (total-own)/(n-m)
                    break
            cell = evidence[metric][(defense, week)]
            cell[0] += 1
            cell[1] += val
            cell[2] += val-expected
            cell[3] += diag1
            cell[4] += diag2
    baseline = {"mean_box": 7-mean(x[5] for x in samples["box"]),
                "light_box_share": mean(x[6] for x in samples["box"]),
                "heavy_box_share": mean(x[7] for x in samples["box"]),
                "five_plus_share": mean(x[5] for x in samples["rush"]),
                "second_level_blitz_share": mean(x[6] for x in samples["rush"] if x[7])}
    return evidence, {"sources": (chart_pin, pbp_pin), "coverage": dict(coverage),
                      "raw_league_baseline":baseline}

def read(path):
    return list(csv_rows(path.read_bytes()))

def sample_team(team, metric, seasons):
    tenures = [] if team in NO_WITNESS else HISTORY.get(team, [])
    if team not in NO_WITNESS and not any(year == 2025 for year, *_ in tenures):
        # These openings use another club/older caller or have no 2025 segment.
        if team not in {"GB", "NYJ", "SF"}:
            tenures = [(2025, "LA" if team == "LAR" else team, 1, 18), *tenures]
    n_eff = residual = observed = d1 = d2 = 0.
    n = 0
    for age, old, first, last in tenures:
        weight = .65**(2025-age) * (1 if old == ("LA" if team == "LAR" else team) else .75)
        for week in range(first, last + 1):
            a, b, c, x, z = seasons[age][metric][(old, week)]
            n += a
            n_eff += weight*a
            observed += b
            residual += weight*c
            d1 += x
            d2 += z
    return n, n_eff, residual, observed, d1, d2, tenures

def centered(values):
    # Translate the measured profiles to mean 50 inside the allowed band.
    lo, hi = -100., 100.
    for _ in range(50):
        mid = (lo+hi)/2
        if mean(max(35, min(65, 50+x-mid)) for x in values.values()) > 50:
            lo = mid
        else:
            hi = mid
    float_values = {t:max(35, min(65, 50+x-(lo+hi)/2)) for t,x in values.items()}
    whole = {t:int(x) for t,x in float_values.items()}
    missing = 50*len(whole)-sum(whole.values())
    for t in sorted(whole, key=lambda t: (-(float_values[t]-whole[t]),t))[:missing]:
        whole[t] += 1
    assert sum(whole.values()) == 50*len(whole) and all(35 <= v <= 65 for v in whole.values())
    return whole

def mix32(value):
    value = ((value ^ (value >> 16)) * 0x7FEB352D) & 0xFFFFFFFF
    value = ((value ^ (value >> 15)) * 0x846CA68B) & 0xFFFFFFFF
    return value ^ (value >> 16)

def free_agent_profile(ccid, name, radii):
    seed = 0x4E455854 ^ ccid
    for byte in name.encode("cp1252")[:17].split(b"\x00")[0]:
        seed = ((seed ^ byte) * 16777619) & 0xFFFFFFFF
    return {
        key: 50 + mix32(seed ^ a) % (radii[key]+1) - mix32(seed ^ b) % (radii[key]+1)
        for key,a,b in (("box",0xA6C13EC1,0x74D29B8F), ("rush",0x8F53BE21,0x29C6F047))
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-research", action="store_true")
    args = parser.parse_args()
    opener = HERE/"2026-week1-coaches.csv"
    staff = {(r["team_key"], r["role"]):r["name"] for r in read(opener)}
    teams = sorted({key[0] for key in staff})
    assert len(teams) == 32
    with ThreadPoolExecutor(max_workers=4) as pool:
        data = dict(zip(range(2022, 2026), pool.map(load_season, range(2022, 2026))))
    seasons = {y: d[0] for y,d in data.items()}
    evidence = {}
    indices = {}
    for metric, scale in (("box", 25), ("rush", 140)):
        eligible = {}
        for team in teams:
            n, n_eff, residual, observed, d1, d2, tenures = sample_team(team, metric, seasons)
            evidence[(team,metric)] = (n,n_eff,residual,observed,d1,d2,tenures)
            if n_eff >= 125:
                eligible[team] = scale*residual/(n_eff+250)
        indices[metric] = centered(eligible)

    radius = {}
    association = {}
    for year in (2024, 2025):
        deviations = {key:{} for key in ("box","rush")}
        for key, scale in (("box",25),("rush",140)):
            for club in teams:
                cells = [seasons[year][key][("LA" if club == "LAR" else club, wk)]
                         for wk in range(1,19)]
                effective = sum(x[0] for x in cells)
                if effective >= 125:
                    deviations[key][club] = scale*sum(x[2] for x in cells)/(effective+250)
            if year == 2025:
                league_scores = centered(deviations[key])
                magnitudes = sorted(abs(score-50) for score in league_scores.values())
                radius[key] = min(15,max(6,magnitudes[(9*len(magnitudes)-1)//10]+3))
        both = sorted(deviations["box"].keys() & deviations["rush"].keys())
        association[year] = {"teams":len(both),
                             "pearson":correlation(*( [deviations[k][t] for t in both]
                                                       for k in ("box","rush") ))}
    print("2025 empirical FA radii",radius,"team proxy association",association)

    db = ROOT/"Database"
    native = db/"TEMPLATES.COCH.csv"
    templates = read(native)
    native_rows = read(db/"STREAM.COCH.csv")
    natal = {}
    for team in teams:
        rows = read(db/f"TEAMS.{team}.TEAM.csv")
        assert len(rows) == 1 and rows[0]["TSNA"] == {"LAC":"SD", "LAR":"STL", "LV":"OAK"}.get(team, team)
        natal[rows[0]["TGID"]] = team
    core = {r["CCID"]:r for r in native_rows}
    assert len(core) == len(native_rows)
    copies = [native, *sorted(db.glob("TEAMS.*.COCH.csv"))]
    native_fields = ("CCID","COPS","TGID","CLNA","COTR","COTA","CDTR","CDTA")
    assert {r["CCID"] for r in templates if r["TGID"] in natal} == {
        r["CCID"] for r in native_rows if r["TGID"] in natal}
    for copy in copies:
        all_rows = read(copy)
        assert all(r["CCID"] in core and all(r[k] == core[r["CCID"]][k]
                   for k in native_fields) for r in all_rows), copy
        if copy != native:
            target_team = copy.name.split(".")[1]
            expected = {r["CCID"] for r in native_rows if natal.get(r["TGID"]) == target_team}
            assert len(all_rows) == 4 and {r["CCID"] for r in all_rows} == expected, copy

    rows = []
    for r in sorted(native_rows, key=lambda r:(r["TGID"] not in natal, natal.get(r["TGID"], ""),int(r["COPS"]),int(r["CCID"]))):
        team = natal.get(r["TGID"], "")
        role = ROLES[int(r["COPS"])]
        box = evidence.get((team,"box"),(0,0,0,0,0,0,[]))
        rush = evidence.get((team,"rush"),(0,0,0,0,0,0,[]))
        profile = ({"box":indices["box"].get(team,50),"rush":indices["rush"].get(team,50)}
                   if team else free_agent_profile(int(r["CCID"]),r["CLNA"],radius))
        output = {"team":team,"TGID":r["TGID"],"COPS":r["COPS"],"CCID":r["CCID"],
                  "role":role,"native_name":r["CLNA"],"opener_name":staff.get((team,role),""),
                  "caller":OVERRIDES.get(team,staff.get((team,"DC"),"")),
                  "history":";".join(f"{y}/{t}/{a}-{b}" for y,t,a,b in box[6]),
                  "CDTR":profile["box"],"CDTA":profile["rush"],
                  "assignment":"staff_context" if team else "seeded_unattached",
                  "box_n":box[0],"rush_n":rush[0],
                  "box_effective_n":round(box[1],1),"rush_effective_n":round(rush[1],1),
                  "mean_box":round(7-box[3]/box[0],3) if box[0] else "",
                  "light_box_pct":round(100*box[4]/box[0],2) if box[0] else "",
                  "heavy_box_pct":round(100*box[5]/box[0],2) if box[0] else "",
                  "five_plus_pct":round(100*rush[3]/rush[0],2) if rush[0] else "",
                  "second_level_blitz_pct":round(100*rush[4]/rush[5],2) if rush[5] else "",
                  "box_light_adjusted_defenders":round(box[2]/box[1],4) if box[1] else "",
                  "rush_adjusted_pp":round(100*rush[2]/rush[1],3) if rush[1] else ""}
        rows.append(output)
    assigned = [r for r in rows if r["team"]]
    assert len(assigned) == 128 and len({(r["team"],r["role"]) for r in assigned}) == 128
    print("Native files verified",len(copies)+1,"rows",len(rows),"assigned",len(assigned))
    print("Measured", {k:len(v) for k,v in indices.items()})
    for r in assigned:
        if r["role"] == "HC":
            print(*(r[k] for k in ("team","caller","CDTR","CDTA","box_n","rush_n","history")))
    print({y:d[1]["coverage"] for y,d in data.items()})
    print("2025 raw league baseline",data[2025][1]["raw_league_baseline"])
    if args.write_research:
        with (HERE/"2026-defensive-coach-candidate.csv").open("w",encoding="utf-8",newline="") as out:
            writer = csv.DictWriter(out, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
        receipt = {"cutoff":"2026 opener, NFL REG through 2025 only","data":{y:d[1] for y,d in data.items()},
                   "seeded_pool_radii":radius,"proxy_association":association,
                   "source_definitions":["https://nflreadr.nflverse.com/articles/dictionary_ftn_charting.html",
                                         "https://nfl2mindrill.com/play-callers"],
                   "sha256_local":{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                                   for p in (opener,db/"STREAM.COCH.csv",*copies,*(db/f"TEAMS.{t}.TEAM.csv" for t in teams))}}
        (HERE/"2026-defensive-coach-sources.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")

if __name__ == "__main__":
    main()
