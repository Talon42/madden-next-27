"""Read-only PC franchise comparison. Emit CSV to stdout."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "Rosters"))
from db_reader import directory, read_table, archive_layout


def records(data, name):
    _, start, end = next(t for t in directory(data)[1] if t[0] == name)
    table = read_table(data, start, end)
    return list(table.records(data, table.fields))


def audit(path, writer):
    data = path.read_bytes()
    if path.name.lower() == "db_templates.dat":
        _, start, size = archive_layout(data)[1][9]
        writer.writerow(["SEYR", "SCIP", "SLIP"])
        for r in records(data[start:start+size], "SAYR"):
            writer.writerow([r["SEYR"], r["SCIP"], r["SLIP"]])
        return
    year = records(data, "SEAI")[0]["SEYR"]
    rules = records(data, "SLRI")[0]
    options = records(data, "GOPT")[0]
    cap = rules["SCAD"]
    players = records(data, "PLAY")
    for team in records(data, "TEAM"):
        tid = team["TGID"]
        if tid >= 32:
            continue
        roster = [p for p in players if p["TGID"] == tid]
        total = sum(p["PCSA"] for p in roster) * 10000
        errors = future = expiring = 0
        for p in roster:
            slot = p["PCON"] - p["PCYL"]
            if not 0 <= slot < p["PCON"] <= 7:
                errors += 1
                continue
            errors += p["PCSA"] != p[f"PSA{slot}"] + p[f"PSB{slot}"]
            if p["PCYL"] == 1:
                expiring += 1
            else:
                future += p[f"PSA{slot+1}"] + p[f"PSB{slot+1}"]
        writer.writerow([path.name, year, options["OFSC"], options["OSCP"], options["OOWN"],
                         cap, tid, team["TSNA"], len(roster), total, cap-total,
                         team["TMSA"], team["TCP0"], team["TCP1"], errors,
                         expiring, future*10000])


if __name__ == "__main__":
    paths = list(map(Path, sys.argv[1:]))
    if not paths or (len(paths)>1 and any(p.name.lower()=="db_templates.dat" for p in paths)):
        sys.exit("Pass one or more .fra saves OR DB_TEMPLATES.dat")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    if paths[0].name.lower() != "db_templates.dat":
        writer.writerow("save year cap_on penalties_on owner_on cap_usd id team players payroll_usd room_before_penalties_usd TMSA_raw TCP0_raw TCP1_raw slot_errors expiring next_contracts_usd".split())
    for path in paths:
        audit(path, writer)
