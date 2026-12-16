"""Apply the 2026 opening-week staff data without changing native IDs or portraits."""
import csv
from pathlib import Path
import unicodedata
from collections import Counter

# IDs verified against unmodified DB_TEAMS TEAM.TGID/TSNA and active coach rows.
TEAMS = dict(enumerate(
    "CHI CIN BUF DEN CLE TB ARI LAC KC IND DAL MIA PHI ATL SF NYG JAX NYJ DET GB CAR NE LV LAR BAL WAS NO SEA PIT TEN MIN HOU".split(), 1))
ROLE = dict(enumerate(("HC", "OC", "DC", "ST")))
# Calendar anchors for reported contracts. These are contract start/end years,
# not role tenure guesses or offer lengths.
START = {name: 2026 for name in (
    "Mike LaFleur", "Kevin Stefanski", "Jeff Ulbrich", "Jesse Minter", "Joe Brady",
    "Todd Monken", "Klint Kubiak", "Jeff Hafley", "John Harbaugh", "Mike McCarthy",
    "Robert Saleh")}
START.update({"Dave Canales":2024, "Ben Johnson":2025, "Brian Schottenheimer":2025,
              "DeMeco Ryans":2023, "Shane Steichen":2023, "Liam Coen":2025,
              "Jim Harbaugh":2024, "Kellen Moore":2025, "Aaron Glenn":2025,
              "Mike Macdonald":2024})
END = {"Zac Taylor":2027, "Sean Payton":2030, "Nick Sirianni":2029, "Todd Bowles":2028}
ALIAS = {"Brian Schottenheimer": "B.Schottenheim"}

def display(name):
    if name in ALIAS:
        return ALIAS[name]
    first, last = name.split(" ", 1)
    last = last.removesuffix(" Jr.")
    out = unicodedata.normalize("NFKD", f"{first[0]}.{last}").encode("ascii").decode()
    if not 1 <= len(out) <= 15:
        raise ValueError(f"Choose an explicit CLNA display alias for {name!r}")
    return out

def years_left(src, audit):
    if src["role"] == "HC":
        # Sourced remaining-season calculation includes end-only reports.
        report = audit.get(src["team_key"])
        if not report or report["head_coach"] != src["name"] or not report["source"]:
            raise ValueError(f"Missing or inconsistent head-coach audit for {src['name']}")
        value = int(report["remaining_from_2026_inclusive"] or 1)
    elif src["contract_term_years"] and src["contract_source"] and src["name"] in START:
        value = START[src["name"]] + int(src["contract_term_years"]) - 2026
    else:
        value = 1
    if not 1 <= value <= 7:
        raise ValueError(f"Contract does not fit CCLN for {src['name']}")
    return value

def plan(tables, stage):
    rows = tables.get("COCH", ())
    active = [r for r in rows if r["TGID"] in TEAMS]
    if not active:
        return {}
    roles = Counter((r["TGID"],r["COPS"]) for r in active)
    if len(active) not in (4,128) or set(roles.values()) != {1} or any(
        {r["COPS"] for r in active if r["TGID"]==tid} != set(ROLE)
        for tid in {r["TGID"] for r in active}
    ):
        raise ValueError("Unexpected 2026 active COCH topology")
    raw_path = Path(__file__).with_name("2026-week1-coaches.csv")
    with raw_path.open(encoding="utf-8-sig", newline="") as f:
        src = {(r["team_key"], r["role"]):r for r in csv.DictReader(f)}
    if set(src) != {(code, role) for code in TEAMS.values() for role in ROLE.values()}:
        raise ValueError("Source does not map exactly four positions per franchise")
    with (raw_path.parent / "2026-head-coach-contract-audit.csv").open(encoding="utf-8-sig", newline="") as f:
        audit = {r["team_key"]:r for r in csv.DictReader(f)}
    if set(audit) != set(TEAMS.values()):
        raise ValueError("Head-coach audit must contain all 32 teams")
    edits = {}
    for i, r in enumerate(rows):
        if r["TGID"] not in TEAMS:
            continue
        s = src[TEAMS[r["TGID"]], ROLE[r["COPS"]]]
        if not s["name"]:
            if (s["team_key"],s["role"],s["slot_status"]) != ("TB","DC","no_dedicated_dc"):
                raise ValueError("Unexpected empty coach")
            continue
        changes = {"CLNA":display(s["name"]), "CCLN":years_left(s,audit)}
        if s["age_at_2026_09_09"]:
            age = int(s["age_at_2026_09_09"])
            if not 25 <= age <= 85 or not s["dob_evidence"]:
                raise ValueError(f"Unverified or implausible age for {s['name']}")
            changes["CAGE"] = age
        edits[i] = {k:v for k,v in changes.items() if r[k] != v}
    return {"COCH":{i:values for i,values in edits.items() if values}}
