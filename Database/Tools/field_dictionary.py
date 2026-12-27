"""Check field reference coverage or initialize a new dictionary without overwriting notes."""
import argparse
import csv
import re
from collections import defaultdict
from pathlib import Path

from database_tables import ROOT, need, registry

# Field meanings are table-specific. Only add a label with evidence.
# Team/city/coach/venue coordinates: Research/League Data/PC Integration.md and
# Research/League Data source evidence. Roster labels: Rosters
# bio, ratings, payroll, and contract scripts, and the roster research notes.
KNOWN = {
    "TEAM": {
        "TGID": "Team ID", "TDNA": "Displayed team name", "TLNA": "Team location text",
        "TMNC": "Team nickname", "TSNA": "Short team code", "CYID": "Market city ID",
        "SGID": "Home stadium ID", "TMSA": "Team payroll (units of $10,000)",
    },
    "STAD": {
        "SGID": "Stadium ID", "SNAM": "Stadium name", "SCAP": "Total seating capacity",
        "CYID": "Venue city ID", "SRES": "Stadium asset reference",
        **dict.fromkeys("SCUE SCLL SCML SCUL SCCS SCLB".split(), "Seat category capacity"),
    },
    "CITY": {
        "CYID": "City ID", "CYNM": "City name", "CYST": "State name",
        "CPOP": "Population", "CREG": "Region code", "CTIZ": "Time zone code",
        "CYAJ": "Average January temperature", "CYAS": "Average September temperature",
    },
    "COCH": {
        "CCID": "Coach ID", "TGID": "Assigned team ID", "COPS": "Coaching role code",
        "CLNA": "Coach display name", "CAGE": "Age", "CCLN": "Contract term field",
        "CCWI": "Career regular-season wins", "CCLO": "Career regular-season losses",
        "CCTI": "Career regular-season ties", "CCPW": "Career postseason wins",
        "CCPL": "Career postseason losses", "CSXP": "Portrait ID", "CPSF": "Face ID",
    },
    "OWCI": {
        "CYID": "City ID", "CAVI": "Average household income",
        "CGPT": "Annual population growth (signed whole percent)",
        "CASH": "September average high", "CASO": "September average low",
        "CADH": "December average high", "CADO": "December average low",
        "CWTY": "Typical weather (0 sun, 1 rain, 2 snow)",
    },
    "PLAB": {"BGID": "Native playbook ID", "BNAM": "Playbook display name (20 characters plus NUL)", "BOFF": "Offensive playbook flag", "BORD": "Menu display order", "PI34": "Native 3-4 flag"},
    "DCHT": {"TGID": "Team ID", "PGID": "Player ID", "ddep": "Depth chart order", "PPOS": "Depth chart position code"},
    "PLAY": {
        "PGID": "Player ID", "TGID": "Assigned team ID", "PPOS": "Position code",
        "PFNA": "First name", "PLNA": "Last name", "POVR": "Overall rating",
        "PAGE": "Age", "PHGT": "Height in inches", "PWGT": "Weight in pounds minus 160",
        "PJEN": "Jersey number", "PHAN": "Handedness code", "PDRO": "Draft round",
        "PDPI": "Draft pick", "PTHP": "Throw power", "PTHA": "Throw accuracy",
        "PBTK": "Break tackle", "PAGI": "Agility", "PAWR": "Awareness", "PSPD": "Speed",
        "PPBK": "Pass blocking", "PRBK": "Run blocking", "PCAR": "Carrying",
        "PACC": "Acceleration", "PSTR": "Strength", "PCTH": "Catching", "PJMP": "Jumping",
        "PTAK": "Tackling", "PKPR": "Kick power", "PKAC": "Kick accuracy",
        "PCON": "Total contract years", "PCYL": "Contract years remaining",
        "PCSA": "Current-year cap charge", "PTSA": "Total contract salary",
        "PSBO": "Total signing bonus",
        **{f"PSA{i}": f"Contract year {i+1} salary" for i in range(7)},
        **{f"PSB{i}": f"Contract year {i+1} bonus charge" for i in range(7)},
    },
}

def render(root):
    _, files = registry(root)
    tables = defaultdict(set)
    uses = defaultdict(set)
    for name, (_, _, table) in files.items():
        with (root / name).open(encoding="utf-8-sig", newline="") as stream:
            header = next(csv.reader(stream))
        need(len(set(header)) == len(header) and header[:2] == ["_row", "_identity"], f"Invalid header: {name}")
        tables[table].add(name)
        for col in header[2:]:
            uses[table, col].add(name)
    lines = [
        "# Table Dictionary", "",
        "Use the [Table Index](_TableIndex.md) to open a CSV and find its exact game location.",
        "This guide lists native field codes from every exported CSV. Meanings apply only to the table shown.",
        "**Unknown** means we have not verified a translation. Do not infer it from a similar code in another table.",
        "The import helpers `_row` and `_identity` are not Madden fields. Leave them unchanged.", "",
        "Tables: " + " · ".join(f"[{t}](#{t.lower()})" for t in sorted(tables)), "",
    ]
    for table in sorted(tables):
        lines += [f"## {table}", "", "| Field | Meaning |", "|---|---|"]
        for t, field in sorted(uses):
            if t != table:
                continue
            meaning = KNOWN.get(t, {}).get(field, "Unknown")
            lines += [f"| `{field}` | {meaning} |"]
        lines.append("")
    return "\n".join(lines), len(files), uses


def validate_labels(body, expected):
    """Check membership, not wording: the Markdown is the maintained dictionary."""
    table = None
    labels = {}
    for line in body.splitlines():
        section = re.fullmatch(r"## ([A-Za-z0-9]{4})", line)
        if section:
            table = section[1]
        if not line.startswith("| `"):
            continue
        row = re.fullmatch(r"\| `([A-Za-z0-9]{4})` \| (.+) \|", line)
        need(table and row, f"Malformed dictionary row: {line}")
        key = table, row[1]
        need(key not in labels, f"Duplicate dictionary entry: {table}.{row[1]}")
        labels[key] = row[2]
    absent = set(expected) - labels.keys()
    extra = labels.keys() - set(expected)
    need(not absent and not extra,
         f"Dictionary fields changed. Add missing or review extra entries manually: "
         f"missing {sorted(absent)}; extra {sorted(extra)}")
    return sum(not label.casefold().startswith("unknown") for label in labels.values())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=ROOT)
    cli.add_argument("--check", action="store_true", help="check coverage without writing")
    args = cli.parse_args()
    body, files, fields = render(args.root)
    out = args.root / "_TableDictionary.md"
    try:
        if not args.check and not out.exists():
            with out.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(body)
        known = validate_labels(out.read_text(encoding="utf-8-sig"), fields)
    except (OSError, ValueError) as exc:
        cli.exit(1, f"{exc}\n")
    print(f"{files} CSVs, {len(fields)} table/field pairs: {known} documented and {len(fields)-known} unknown.")
