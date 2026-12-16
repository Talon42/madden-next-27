"""Read-only financial discovery for the MaddenNext27 PC build. Reports only."""
import csv
import hashlib
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from audit_budget import archive_layout, directory, read_table
from derived import POSITIONS

ROOT = Path(__file__).resolve().parents[3] / "MaddenNext27"
OUT = Path(__file__).resolve().parent / "Inventory"
GROUPS = [(0,), (1,), (2,), (3,), (4,), (5,9), (6,8), (7,), (10,11),
          (12,), (13,15), (14,), (16,), (17,), (18,), (19,), (20,)]
AREAS = {
    "rules": "SLRI SAYP SAYR SADP SACP GOPT PFTA",
    "transactions": "RFST RFTE RFPL RFIN DROS PLRS PLRL FAPL FATM FAIN SCON SIOF",
    "owners": "OWMI OWTI OTIS OTIW OWIN OWNR OWII OBIN OTVI OWTS OTAD OADI OTAI",
    "prices": "OTGO OWGP OWSP OWCP OWFI OGAA",
    "stadiums": "OWSM OSUI OSUP STAD OSSI OCRS OWST OSIN OSAA",
    "markets": "OWCI CITY OTRL OTRI ORCA ORPI ORAD ORBA OTRS",
    "context": "OWFW OACI OFAC OWFS OWCG OWFM OTFI OTPI OWCC OCSI SEAI MOIN TEAM PLAY",
}
AREA = {k: area for area, keys in AREAS.items() for k in keys.split()}
SUBSET = {
    "PLAY": "PCSA PTSA PSBO PVTS PVSB PVCO PCON PCYL TGID PPOS PGID PYRP " +
            " ".join(f"PS{prefix}{i}" for prefix in "AB" for i in range(7)),
    "TEAM": "TGID TOID SGID FRID CYID OWFI OWFW OAC1 OAC2 OAC3 OAC4 OAC5 TMSA TCP0 TCP1",
    "GOPT": "OFSC OOWN OSCP",
}
dbs, tables, reports = {}, {}, {}


def report(name, header, rows):
    reports[name] = [header.split(), *rows]


def load():
    files = []
    for path in [ROOT / "data0" / name for name in
                 ("StreamedData.db", "DB_TEMPLATES.dat", "DB_TEAMS.dat")] + [
                     ROOT / "Saves/Saved" / f"{name}.fra"
                     for name in ("SalaryTest", "SalaryTestOS1", "SalaryTest2")]:
        data = path.read_bytes()
        files.append([path.name, len(data), hashlib.sha256(data).hexdigest()])
        if path.suffix != ".dat":
            dbs[path.stem] = data
            continue
        for i, (_, offset, size) in enumerate(archive_layout(data)[1]):
            if size:
                dbs[f"{path.stem}.{i}"] = data[offset:offset+size]
    report("Sources", "file bytes sha256", files)
    schemas, fields, seen = [], [], set()
    for source, data in dbs.items():
        for key, start, end in directory(data)[1]:
            table = read_table(data, start, end)
            tables[source,key] = table
            area = AREA.get(key, "other")
            if not source.startswith("DB_TEAMS.") or key in AREA:
                schemas.append([source, key.replace(chr(0), r"\0"), area,
                                table.used, table.cap, table.size, len(table.fields)])
            if key not in AREA:
                continue
            if source.startswith("DB_TEAMS."):
                signature = (key,tuple(table.fields.items()))
                if signature in seen:
                    continue
                seen.add(signature)
            names = [f for f in table.fields if key not in SUBSET or f in SUBSET[key].split()]
            rows = list(table.records(data, names))
            for f in names:
                kind, bit, width = table.fields[f]
                values = [r[f] for r in rows] if kind else []
                fields.append([area,source,key,f,kind,bit,width,table.used,
                               min(values,default=""),max(values,default=""),
                               len(set(values)) if values else ""])
    report("Tables", "source table area used capacity row_bytes fields", schemas)
    report("Fields", "area source table field type_code bit_offset bits rows raw_min raw_max distinct", fields)


@lru_cache(None)
def rows(source, key):
    t = tables[source,key]
    return list(t.records(dbs[source], t.fields))


def index(source, key, field):
    values = rows(source,key)
    by_id = {r[field]:r for r in values}
    if len(by_id) != len(values):
        raise ValueError((source,key,field,"duplicate"))
    return by_id


def signed(v):
    return v - 65536 if v >= 32768 else v


def compare():
    stream, start, off, second = "StreamedData", "SalaryTest", "SalaryTestOS1", "SalaryTest2"
    template = "DB_TEMPLATES.3"
    base = index(stream,"OWSM","SGID")
    upgrades = index(stream,"OSUI","STID")
    sponsors = index(stream,"OSSI","SSID")
    offers = rows(stream,"OTVI")
    for key in ("OCRS","ORPI","OSSI","OWTS","SAYP","SLRI","SAYR","OWSM","OADI"):
        src = {"OWTS":template,"SAYP":template,"SLRI":template,
               "OADI":template,"SAYR":"DB_TEMPLATES.9"}.get(key,stream)
        numeric = [n for n,(kind,_,_) in tables[src,key].fields.items() if kind]
        report("Local/"+key,"row "+" ".join(numeric),
               [[i]+[r[n] for n in numeric] for i,r in enumerate(rows(src,key))])
    report("UpgradeCosts", "STID upgrade STUC STUM_raw STUM_signed STUB STUF STRY",
           [[i,r["STUN"],r["STUC"],r["STUM"],signed(r["STUM"]),r["STUB"],r["STUF"],r["STRY"]]
            for i,r in sorted(upgrades.items())])
    report("TV", "offer_row OTVI OTVM OWTY",
           [[i,r["OTVI"],r["OTVM"],r["OWTY"]] for i,r in enumerate(offers)])
    checks, clubs, tags, prices = [], [], [], []
    team_prices = [(r["TGID"],r["OWGT"],r["OWGP"]) for src,key in tables
                   if src.startswith("DB_TEAMS.") and key=="OTGO" for r in rows(src,key)]
    master = [(r["TGID"],r["OWGT"],r["OWGP"]) for r in rows(template,"OTGO")]
    same = sum((Counter(team_prices) & Counter(master)).values())
    total = max(len(master),len(team_prices))
    checks.append(["DB_TEAMS","template_prices",same,total,total-same])
    report("Markets","source SEYR SEWN MCSA SCAD OWRI OTIW_rows OTIW_capacity",
           [[src,rows(src,"SEAI")[0]["SEYR"],rows(src,"SEAI")[0]["SEWN"],
             rows(src,"MOIN")[0]["MCSA"],rows(src,"SLRI")[0]["SCAD"],
             rows(src,"OWMI")[0]["OWRI"],tables[src,"OTIW"].used,tables[src,"OTIW"].cap]
            for src in (start,off,second)])
    for source in (start,off,second):
        def check(label, tests):
            results = list(tests)
            checks.append([source,label,sum(results),len(results),len(results)-sum(results)])
        teams = {i:t for i,t in index(source,"TEAM","TGID").items() if i<32}
        payments = index(source,"OWTI","TGID")
        bought = defaultdict(list)
        for item in rows(source,"OSUP"):
            bought[item["SGID"]].append(item["STID"])
        p = [r for r in rows(source,"PLAY") if r["TGID"]<32]
        for i,g in enumerate(GROUPS):
            top = sorted([r["PCSA"] for r in p if r["PPOS"] in g], reverse=True)[:5]
            stored = [r["SFAT"] for r in rows(source,"SADP") if r["PDRP"]==i]
            tags.append([source,i,"/".join(POSITIONS[j] for j in g),sum(top)//5,
                         min(stored),max(stored),sum(v==sum(top)//5 for v in stored)])
        check("SFAT_top_five", (v[-1]==10 for v in tags if v[0]==source))
        check("TMSA_includes_TCP0", (sum(r["PCSA"] for r in p if r["TGID"]==i)
                                     + t["TCP0"]==t["TMSA"] for i,t in teams.items()))
        check("TV_amount_term", (any(q["OTVI"]==r["OWIV"] and q["OWTY"]==r["OWTY"]
                                     for q in offers) for r in payments.values() if r["OWIV"]))
        check("sponsor_amount_term", (all(sponsors[r["SSID"]][k]==r[k] for k in ("SSIC","SSYL"))
                                      for r in rows(source,"STAD") if r["SSIC"]))
        check("relocation_offer", (any(q["OWRC"]==r["OWRC"] and q["OWRY"]==r["OWRY"]
                                       and q["CTDI"]<=r["CTMD"]<=q["CTDX"]
                                       for q in rows(stream,"ORPI"))
                                    for r in rows(source,"CITY") if r["OWRC"]))
        maintenance, costs = [], []
        for i,t in sorted(teams.items()):
            sg, r = t["SGID"], payments[i]
            ids = bought[sg]
            expected = base[sg]["OWEM"] + sum(signed(upgrades[j]["STUM"]) for j in ids)
            cost = sum(upgrades[j]["STUC"] for j in ids)
            maintenance.append(expected==r["OWEM"])
            if source==off and (ids or r["OWEU"]):
                costs.append(cost==r["OWEU"])
            clubs.append([source,i,t["TSNA"],t["TOID"],sg,base[sg]["OWEM"],
                          "|".join(map(str,ids)),cost,r["OWEU"],expected,r["OWEM"],r["OWIV"],r["OWTY"]])
        check("maintenance",maintenance)
        if costs:
            check("upgrade_charge", costs)
        ref = {(r["TGID"],r["OWGT"]):r["OWGP"] for r in rows(template,"OTGO")}
        check("template_price_via_TOID", (ref[teams[r["TGID"]]["TOID"],r["OWGT"]]==r["OWGP"]
                                          for r in rows(source,"OTGO")))
        for catalog,field in (("OWSP","SGID"),("OWCP","CYID")):
            lookup = defaultdict(set)
            for r in rows(stream,catalog):
                lookup[r[field],r["OWGT"]].add(r["OWGA"])
            check(catalog+"_price", (lookup[teams[r["TGID"]][field],r["OWGT"]]=={r["OWGP"]}
                                    for r in rows(source,"OTGO") if (r["OWGT"]<6)==(catalog=="OWSP")))
        if source==off:
            paid = Counter((r["SEWN"],r["TGID"]) for r in rows(off,"OTIW") if r["OWIT"])
            games = Counter((r["SEWN"],r["GHTG"]) for r in rows(off,"SCHD") if r["SEWN"]<21)
            check("paid_home_dates", (paid[k]==games[k] for k in paid.keys()|games.keys()))
    for category in rows(template,"OWGP"):
        i = category["OWGT"]
        values = [r["OWGP"] for r in rows(template,"OTGO") if r["OWGT"]==i]
        ref = [r for r in rows(stream,"OWSP" if i<6 else "OWCP") if r["OWGT"]==i]
        prices.append([i,Counter(r["OGRN"] for r in ref).most_common(1)[0][0],
                       min(values),max(values),min(r["OWGA"] for r in ref),max(r["OWGA"] for r in ref),
                       category["OWGM"],category["OWGR"],category["OWGS"],category["OWPP"]])
    report("Prices","OWGT common_label OTGO_min OTGO_max OWGA_min OWGA_max OWGM OWGR OWGS OWPP",prices)
    report("Checks","snapshot test matched tested exceptions",checks)
    report("Clubs","snapshot TGID team TOID SGID base_maintenance STIDs catalog_cost OWEU predicted_maintenance OWEM OWIV OWTY",clubs)
    report("TagBasis","snapshot PDRP positions top5_floor SFAT_min SFAT_max matching_tiers",tags)


if __name__ == "__main__":
    load()
    compare()
    (OUT / "Local").mkdir(parents=True,exist_ok=True)
    for name,content in reports.items():
        with (OUT / (name+".csv")).open("w",encoding="utf-8",newline="") as f:
            csv.writer(f,lineterminator="\n").writerows(content)
        print(name,len(content)-1)
    print(len(dbs),"databases",len(tables),"tables")
