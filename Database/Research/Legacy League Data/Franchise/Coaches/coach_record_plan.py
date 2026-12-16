"""Seed career regular and playoff W/L/T in active head coaches only."""
import csv
from pathlib import Path
from coach_plan import TEAMS,display

def plan_records(tables, source):
    if not tables.get("COCH"):
        return {}
    with Path(source).open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    data = {r["team_key"]:r for r in rows}
    if len(rows) != 32 or set(data) != set(TEAMS.values()):
        raise ValueError("Expected exactly 32 distinct coach-record clubs")
    columns = {"CCWI":"regular_wins","CCLO":"regular_losses","CCTI":"regular_ties",
               "CCPW":"postseason_wins","CCPL":"postseason_losses"}
    edits = {}
    for i,r in enumerate(tables["COCH"]):
        if r["TGID"] not in TEAMS or r["COPS"] != 0:
            continue
        s = data[TEAMS[r["TGID"]]]
        expected = display(s["head_coach"])
        aliases = {"B.Schottenheim","B.Schottenheimer"}
        if r["CLNA"] != expected and not {r["CLNA"], expected} <= aliases:
            raise ValueError(f"Active head coach identity mismatch: {r['CLNA']} / {expected}")
        values = {k:int(s[v]) for k,v in columns.items()}
        if any(not 0 <= v <= (255 if k == "CCPW" else 1023) for k,v in values.items()):
            raise ValueError(f"Career count exceeds field capacity for {expected}")
        edits[i] = {k:v for k,v in values.items() if r[k] != v}
    return {"COCH":{i:e for i,e in edits.items() if e}}
