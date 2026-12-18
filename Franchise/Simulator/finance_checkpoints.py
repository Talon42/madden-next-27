"""Capture Madden 05 finance evidence without editing the game or its saves."""
import argparse
import csv
import time
from collections import Counter, defaultdict
from pathlib import Path
import sys

import simulator as sim
from db_reader import active_records


# Validated against labeled Madden 05 PC saves. These tags describe the
# capture point, not the screen from which the user opened the Save dialog.
STAGES = {
    "training_camp": (10, 200, 0, 5),
    "opening": (9, 0, 0, 7),
    "regular": (0, 25, 0, 9),
    "year_end": (0, 150, 22, 9),
    "owner": (0, 175, 22, 12),
    "before_market": (0, 175, 22, 14),
    "after_market": (0, 175, 22, 20),
    "after_rookies": (0, 175, 22, 21),
    "rfa": (0, 175, 22, 15),
    "scouting": (0, 175, 22, 16),
}
MONEY = 10000
OWNER = 50000
PAY_FIELDS = tuple(f"P{t}{n}" for n in range(7) for t in ("SA", "SB"))


def snapshot(data, stage, *, expected_phase=None):
    tables = {k: sim.read_table(data, a, b) for k, a, b in sim.directory(data)[1]}
    def rows(table, fields):
        return list(active_records(data, tables[table], fields.split(), table))
    def one(table, fields):
        records = rows(table, fields)
        sim.need(len(records) == 1, f"Expected one {table} row")
        return records[0]
    s = one("SEAI", "SEYR SSYE SEST SEWT SEWN")
    m = one("MOIN", "MCSA MPSA")
    y = s["SEYR"]
    sim.need(0 <= y < 30, "Unexpected career year")
    phase = tuple((s | m)[k] for k in ("SEST", "SEWT", "SEWN", "MCSA"))
    expected = STAGES[stage] if expected_phase is None else expected_phase
    sim.need(phase == expected, f"Expected {stage} {expected}, found {phase}")
    if stage == "opening":
        sim.inspect(data, y)
    games = rows("SCHD", "SEWT SEWN GSTA GHSC GASC")
    if stage == "regular":
        regular = [g for g in games if g["SEWT"] == 25]
        sim.need(len(regular) == 272 and all((g["GSTA"], g["GHSC"], g["GASC"]) == (1, 0, 0)
                                               for g in regular),
                 "Regular-season checkpoint is not a fresh 272-game schedule")
    if stage == "year_end":
        pro_bowl = [g for g in games if g["SEWT"] == 150]
        sim.need(len(pro_bowl) == 1 and pro_bowl[0]["GSTA"] in (2, 3, 4) and
                 all(g["GSTA"] in (2, 3, 4) for g in games if g["SEWT"] == 25),
                 "Year-end checkpoint is before the completed Pro Bowl")
    rules = one("SLRI", "SCAD SMAD SAIP SIIP SAMU RFA1 RFA2 RFA3 RFA4")
    opts = one("GOPT", "OFSC OSCP OOWN")
    teams = sim.league_teams(rows("TEAM", "TGID LGID TTYP TMSA TCP0 TCP1"))
    ids = {t["TGID"] for t in teams}
    sim.need(ids == set(range(32)) and len(teams) == 32, "Expected all 32 clubs")
    players = rows("PLAY", "PGID TGID PPOS POVR PCSA PCON PCYL PSBO " + " ".join(PAY_FIELDS))
    sim.need(len({p["PGID"] for p in players}) == len(players), "Duplicate active player ID")
    players_by_team = defaultdict(list)
    for p in players:
        if p["TGID"] in ids:
            players_by_team[p["TGID"]].append(p)
    owner_blocks = {}
    widths = {}
    for key, fields in {
        "OWMI": "OWRI", "OTIS": "TGID SEYR OWIS OWES",
        "OWTI": "TGID OWIV OWTY", "OTIW": "TGID SEWN OWIT OWIC OWIP OWIM OWEA",
        "PLAY": "PSBO PCSA PSA0 PSB0", "TEAM": "TMSA TCP0 TCP1", "SLRI": "SCAD",
        "FAPL": "PSBO", "PSTA": "PSBO", "SIOF": "PSBO",
    }.items():
        if key in tables:
            widths[key] = {f: tables[key].fields[f][2] for f in fields.split() if f in tables[key].fields}
            if key in ("OWMI", "OTIS", "OWTI", "OTIW"):
                owner_blocks[key] = rows(key, fields)
    shared = owner_blocks.get("OWMI", [])
    sim.need(len(shared) <= 1, "Unexpected shared revenue rows")
    shared = shared[0]["OWRI"] if shared else None
    history_rows = owner_blocks.get("OTIS", [])
    tv = {r["TGID"]: r for r in owner_blocks.get("OWTI", [])}
    weekly = defaultdict(Counter)
    for row in owner_blocks.get("OTIW", []):
        weekly[row["TGID"]].update({k: row[k] for k in ("OWIT", "OWIC", "OWIP", "OWIM", "OWEA")})
    cap = rules["SCAD"]
    flags = []
    if shared is not None and y > 0 and shared != cap // OWNER:
        flags.append({"rule": "shared_revenue_differs_from_cap_floor", "observed_units": shared,
                      "expected_units": cap // OWNER,
                      "matches_storage_wrap": shared == cap // OWNER % (1 << widths["OWMI"]["OWRI"])})
    club_reports = []
    for t in sorted(teams, key=lambda x: x["TGID"]):
        i = t["TGID"]
        roster = players_by_team[i]
        charges = sum(p["PCSA"] for p in roster)
        club = {"team": i, "players": len(roster), "payroll_usd": t["TMSA"] * MONEY,
                "player_charges_usd": charges * MONEY, "room_usd": cap - t["TMSA"] * MONEY,
                "current_penalty_usd": t["TCP0"] * MONEY, "next_penalty_usd": t["TCP1"] * MONEY,
                "payroll_residual_usd": (t["TMSA"] - charges - t["TCP0"]) * MONEY,
                "owner_weekly_units": dict(weekly[i]),
                "owner_tv_units": tv.get(i, {}).get("OWIV"),
                "owner_history": [r for r in history_rows if r["TGID"] == i and r["SEYR"] < y]}
        if club["payroll_residual_usd"]:
            flags.append({"rule": "payroll_residual", "team": i, "usd": club["payroll_residual_usd"]})
        positions = defaultdict(list)
        for p in roster:
            positions[p["PPOS"]].append(p["PCSA"] * MONEY)
        club["position_charge_max_usd"] = {str(k): max(v) for k, v in positions.items()}
        club_reports.append(club)
    # Store every rostered deal, not just league maximums; an individual bonus
    # can wrap downward without making aggregate payroll look extreme.
    deals = []
    for p in sorted((p for p in players if p["TGID"] in ids), key=lambda p: p["PGID"]):
        remaining, length = p["PCYL"], p["PCON"]
        n = length - remaining
        valid = 0 <= n < length <= 7
        current = (p[f"PSA{n}"] + p[f"PSB{n}"]) if valid else None
        deals.append({"player": p["PGID"], "team": p["TGID"], "position": p["PPOS"], "rating": p["POVR"],
                     "length": length, "remaining": remaining, "charge_usd": p["PCSA"] * MONEY,
                     "stored_bonus_usd": p["PSBO"] * MONEY,
                     "scheduled_current_usd": None if current is None else current * MONEY,
                     "salary_usd": [p[f"PSA{j}"] * MONEY for j in range(7)],
                     "annual_bonus_usd": [p[f"PSB{j}"] * MONEY for j in range(7)]})
    return {"sha256": sim.sha(data), "stage": stage, "year": y, "phase": s | m,
            "rules_raw": rules, "options_raw": opts, "owner_base_unit_usd": OWNER,
            "shared_revenue_units": shared, "storage_bits": widths,
            "teams": club_reports, "contracts": deals, "review_flags": flags}


def archive(source, run, stage, expected_hash=None):
    run = run.resolve()
    cfg = sim.jsonread(run / "run.json")
    game = Path(cfg["game"])
    sim.need(not run.is_relative_to(game.resolve()), "Archive directory is inside the game")
    sim.need(sim.build_pins(game) == cfg["pins"], "Test build changed; refusing to mix snapshots")
    allowed = game / "Saves" / "Saved" / (cfg["slot"] + ".fra")
    sim.need(source.absolute() == allowed and allowed.parent.resolve() == allowed.parent,
             "Capture only the reserved Madden run slot")
    data = sim.stable_read(allowed)
    sim.need(expected_hash is None or sim.sha(data) == expected_hash, "Slot changed during capture")
    facts = snapshot(data, stage)
    n = len(sim.history(run, cfg))
    same_year = n > 0 and facts["year"] == n - 1
    next_camp = stage == "training_camp" and facts["year"] == n
    sim.need(same_year or next_camp, "Unexpected year for this finance checkpoint")
    return publish_finance(run, cfg, data, facts)


SAVE_PREFIX = {
    "opening": "Pre", "regular": "Reg", "year_end": "Post", "training_camp": "Camp",
    "owner": "Owner", "before_market": "BeforeFA", "after_market": "AfterFA",
    "after_rookies": "Rookies", "rfa": "RFA", "scouting": "Scout",
}
REQUIRED_ANNUAL = {"opening", "regular", "year_end"}
BOUNDARY_YEARS = {1, 2, 3, 20, 24, 26, 27, 28, 29, 30}


def keep_finance_checkpoint(facts, anomaly_years):
    year, stage = facts["year"], facts["stage"]
    meaningful = any(flag["rule"] != "shared_revenue_differs_from_cap_floor" or
                     stage != "training_camp" or flag.get("matches_storage_wrap")
                     for flag in facts["review_flags"])
    if meaningful:
        anomaly_years.add(year)
    return stage in REQUIRED_ANNUAL or year+1 in BOUNDARY_YEARS or year in anomaly_years


def finance_paths(run, cfg, stage, year):
    base = sim.archive_directory(run, cfg)
    destination = base / "Finance"
    sim.need(destination.resolve() == destination, "Finance output directory was redirected")
    if cfg.get("franchise_sim_storage"):
        label = f'{SAVE_PREFIX[stage]}{cfg["display_base"]+year}'
        return base / (label+".fra"), destination / (label+".json")
    label = f'Y{year+1:02}_{cfg["display_base"]+year}_{stage}'
    return destination / (label+".fra"), destination / (label+".json")


def publish_finance(run, cfg, data, facts):
    stage = facts["stage"]
    # No destination may be overwritten; if interrupted after publishing the
    # save, repeating the exact capture safely reconstructs the receipt.
    save, receipt = finance_paths(run, cfg, stage, facts["year"])
    receipt.parent.mkdir(exist_ok=True)
    sim.need(receipt.parent.resolve() == receipt.parent, "Finance output directory was redirected")
    if save.exists():
        sim.need(sim.sha(sim.stable_read(save)) == facts["sha256"], "Conflicting finance capture")
    else:
        sim.publish(save, data)
    if receipt.exists():
        sim.need(sim.jsonread(receipt) == facts, "Conflicting finance receipt")
    else:
        sim.record(receipt, facts)
    return receipt, facts


def stage_of(data):
    required = {"SEAI": "SEST SEWT SEWN", "MOIN": "MCSA"}
    values = {}
    for key, a, b in sim.directory(data)[1]:
        if key in required:
            table = sim.read_table(data, a, b)
            row, = active_records(data, table, required[key].split(), key)
            values.update(row)
    phase = tuple(values[key] for key in ("SEST", "SEWT", "SEWN", "MCSA"))
    match = next((stage for stage, code in STAGES.items() if code == phase), None)
    sim.need(match is not None, f"Unrecognized checkpoint {phase}; do not advance automatically")
    return match


def poll(run):
    cfg = sim.jsonread(run / "run.json")
    game = Path(cfg["game"])
    source = game / "Saves" / "Saved" / (cfg["slot"] + ".fra")
    last = None
    # Year 1 starts from the immutable journaled seed, not a second Save As.
    seed = sim.opening_paths(run, 0, cfg)[0]
    sim.need(sim.build_pins(game) == cfg["pins"], "Test build changed")
    sim.history(run, cfg)
    data = sim.stable_read(seed)
    publish_finance(run, cfg, data, snapshot(data, "opening"))
    anomaly_years = set()
    if cfg.get("franchise_sim_storage"):
        for previous in (sim.archive_directory(run, cfg) / "Finance").glob("*.json"):
            keep_finance_checkpoint(sim.jsonread(previous), anomaly_years)
    print(f"Watching {source.name}. Leave Madden on each checkpoint until it is archived.", flush=True)
    while True:
        if not source.is_file():
            time.sleep(1)
            continue
        try:
            data = sim.stable_read(source)
        except OSError as e:
            if getattr(e, "winerror", None) not in (32, 33):
                raise
            time.sleep(1)
            continue
        digest = sim.sha(data)
        if digest != last:
            stage = stage_of(data)
            if stage == "opening":
                # Only year openings advance the annual journal.
                facts = sim.inspect(data)
                entries = sim.history(run, cfg)
                if facts["year"] == len(entries):
                    result, info = sim.capture(run, expected_hash=digest)
                    if result == "wait":
                        time.sleep(1)
                        continue
                    print(info, flush=True)
                else:
                    sim.need(facts["year"] == len(entries) - 1, "Unexpected opening year")
                    sim.need(digest == entries[-1]["sha256"], "Opening changed after it was archived")
                # Retain the detailed opening ledger alongside the other phases.
            facts = snapshot(data, stage)
            if not cfg.get("franchise_sim_storage") or keep_finance_checkpoint(facts, anomaly_years):
                path, facts = archive(source, run, stage, expected_hash=digest)
                print(f"{path.name}: {len(facts['review_flags'])} finance review flags.", flush=True)
            else:
                print(f"Checked {stage}; no intermediate archive needed this year.", flush=True)
            last = digest
            if facts["year"] == 29 and stage == "year_end":
                print("Year 30 finished; final ledger captured before career rollover.", flush=True)
                return
        time.sleep(1)


def report(run):
    cfg = sim.jsonread(run / "run.json")
    sim.history(run, cfg)
    writer = csv.DictWriter(sys.stdout, lineterminator="\n", fieldnames=(
        "year", "stage", "team", "cap_usd", "payroll_usd", "room_usd",
        "players", "current_penalty_usd", "next_penalty_usd", "payroll_residual_usd",
        "shared_revenue_usd", "posted_prior_year_income_usd", "posted_prior_year_expense_usd",
        "largest_stored_bonus_usd", "largest_current_charge_usd"))
    writer.writeheader()
    for p in sorted((sim.archive_directory(run,cfg) / "Finance").glob("*.json")):
        f = sim.jsonread(p)
        saved, expected_receipt = finance_paths(run,cfg,f["stage"],f["year"])
        sim.need(p == expected_receipt, "Unexpected finance receipt file")
        data = sim.stable_read(saved)
        sim.need(sim.sha(data) == f["sha256"], f"Hash mismatch: {p.name}")
        sim.need(snapshot(data, f["stage"]) == f, f"Finance receipt differs from archive: {p.name}")
        biggest_bonus, biggest_charge = Counter(), Counter()
        for d in f["contracts"]:
            i = d["team"]
            biggest_bonus[i] = max(biggest_bonus[i], d["stored_bonus_usd"])
            biggest_charge[i] = max(biggest_charge[i], d["charge_usd"])
        for t in f["teams"]:
            prior = next((r for r in t["owner_history"] if r["SEYR"] == f["year"] - 1), {})
            shared = f["shared_revenue_units"]
            out = {k: v for k, v in t.items() if k in writer.fieldnames}
            writer.writerow(out | {
                "year": cfg["display_base"] + f["year"], "stage": f["stage"],
                "cap_usd": f["rules_raw"]["SCAD"],
                "shared_revenue_usd": None if shared is None else shared * OWNER,
                "posted_prior_year_income_usd": prior["OWIS"]*OWNER if prior else None,
                "posted_prior_year_expense_usd": prior["OWES"]*OWNER if prior else None,
                "largest_stored_bonus_usd": biggest_bonus[t["team"]],
                "largest_current_charge_usd": biggest_charge[t["team"]],
            })


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    for mode in ("inspect", "capture"):
        a = sub.add_parser(mode)
        a.add_argument("save", type=Path)
        a.add_argument("stage", choices=STAGES)
        if mode == "capture":
            a.add_argument("--run", type=Path, required=True)
    for mode in ("watch", "report"):
        sub.add_parser(mode).add_argument("run", type=Path)
    a = p.parse_args()
    try:
        if a.mode == "watch":
            poll(a.run.resolve())
            return
        if a.mode == "report":
            report(a.run.resolve())
            return
        if a.mode == "capture":
            path, facts = archive(a.save, a.run, a.stage)
            print(path)
        else:
            facts = snapshot(sim.stable_read(a.save), a.stage)
            import json
            print(json.dumps(facts, indent=2))
            return
        print(f"Year {facts['year']+1} {a.stage}: ${facts['rules_raw']['SCAD']:,} cap; "
              f"{len(facts['review_flags'])} review flags.", file=sys.stderr)
    except KeyboardInterrupt:
        print("Watch stopped; no Madden files changed.", file=sys.stderr)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
        p.exit(2, f"Paused: {e}\n")


if __name__ == "__main__":
    main()
