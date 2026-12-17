"""Refresh only STREAM.OWCI.CAVI using official sources and a CYID audit."""
import argparse
import csv
from decimal import Decimal, ROUND_HALF_UP
from io import StringIO, TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

from city_population import US, CANADA
from city_temperatures_2006_2020 import ROOT, HERE, db, encode, atomic, previous

TARGET = "STREAM.OWCI.csv"
LABELS = ROOT / "TEMPLATES.CITY.csv"
AUDIT = HERE / "city-income-audit.csv"
ACS = "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/"
STATCAN = "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1110023701"
IRS = "https://www.irs.gov/individuals/international-taxpayers/yearly-average-currency-exchange-rates"
CLUBS = dict(enumerate((
    "16980","17140","15380","19740","17410","45300","38060","31080","28140","26900",
    "19100","33100","37980","12060","41860","35620","27260","19820","24580","16740",
    "14460","29820","31080","12580","47900","35380","42660","38300","34980","33460")))
CLUBS[37] = "26420"

def whole(value):
    return int(value.quantize(Decimal(1), rounding=ROUND_HALF_UP))

def read_acs(folder, number, needed):
    found = {}
    with (folder / f"acsdt5y2024-{number}.dat").open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f, delimiter="|"):
            key = row["GEO_ID"]
            if key in needed:
                raw = row[f"{number.upper()}_E001"]
                db.need(key not in found and raw.isdigit() and int(raw)>0, f"Invalid ACS row {key}/{number}")
                found[key] = int(raw)
    db.need(set(found)==needed, f"Missing ACS geographies: {needed-set(found)}")
    return found

def build(folder, apply):
    us = {k:"1600000US"+v for k,v in US.items()}
    us.update({k:"310M700US"+v for k,v in CLUBS.items()})
    us.update({
        15:"1600000US3651000",    # NYC proper, same as the active market population
        36:"1600000US1571550",    # Urban Honolulu CDP
        39:"0400000US11",        # District of Columbia
        81:"1600000US2148006",    # Louisville/Jefferson County metro government (balance)
        114:"0500000US72127",    # San Juan Municipio
        121:"0500000US36061",    # Manhattan (New York County)
    })
    need = set(us.values())
    income, hh = (read_acs(folder, t, need) for t in ("b19025", "b11001"))
    sources = {}
    for cid,key in us.items():
        geo = "Metro area" if cid in CLUBS and cid!=15 else "City or equivalent jurisdiction"
        sources[cid] = (whole(Decimal(income[key])/hh[key]), "2020-2024", geo, key,
                        "Mean household income: B19025 aggregate / B11001 households",
                        f"{income[key]} USD / {hh[key]} households", "1", ACS, "Source verified")
    with ZipFile(folder/"11100237-eng.zip") as z, z.open("11100237.csv") as f:
        ca = {d:r for r in csv.DictReader(TextIOWrapper(f,encoding="utf-8-sig"))
              if (d:=r["DGUID"]).startswith("2021S0503") and d[-3:] in CANADA.values()
              and r["REF_DATE"]=="2024" and r["Income concept"]=="Total income"
              and r["Statistics"]=="Average income"
              and r["Economic family type"]=="Economic families and persons not in an economic family"}
    for cid,cma in CANADA.items():
        key="2021S0503"+cma
        if key not in ca or not ca[key]["VALUE"].isdigit():
            continue
        r=ca[key]
        sources[cid]=(whole(Decimal(r["VALUE"])/Decimal("1.370")),"2024",r["GEO"]+" CMA",r["VECTOR"],
                      "Mean total income of economic families and unattached individuals (proxy, not household units)",
                      r["VALUE"]+" CAD/year","1.370",STATCAN,"Verified proxy")
    sources[66]=(whole(4*Decimal(110685)/Decimal("18.330")),"2024","Ciudad de Mexico","ENIGH 2024",
                 "Mean total current household income (monetary and nonmonetary); quarterly figure annualized",
                 "110685 MXN/quarter","18.330","https://www.inegi.org.mx/app/tabulados/interactivos/?opc=t&os=win&pxq=Hogares_Hogares_10_8a5eaa85-f8a0-41f2-ae0a-cdc75a171b32","Source verified")
    sources[51]=(whole(Decimal(58100)/Decimal("0.886")),"2025 provisional","Amsterdam municipality","CBS 86380NED",
                 "Mean disposable household income (after tax, proxy)","58100 EUR/year","0.886",
                 "https://www.cbs.nl/nl-nl/cijfers/detail/86380NED","Verified proxy")

    sources[56]=(whole(Decimal(34430)/Decimal("0.783")),"2022-2024","Glasgow City local authority","SHCS Table 19, all dwellings",
                 "Published mean household income","34430 GBP/year","0.783",
                 "https://www.gov.scot/publications/scottish-house-condition-survey-local-authority-tables-2022-2024/documents/","Source verified")
    # Official accounts sheet 1.1 2022 aggregates (EUR millions) and 2022 Census household counts.
    for cid,name,key,total,count in (
        (52,"Cologne","05315","39564.587",541262),
        (53,"Berlin","11","113175.497",1960342),
        (54,"Frankfurt am Main","06412","32416.360",386587),
        (55,"Dusseldorf","05111","27668.373",334861),
    ):
        sources[cid]=(whole(Decimal(total)*10**6/count/Decimal("0.951")),"2022",name+" district or city-state",key,
                      "Regional primary income including household-serving nonprofits divided by Census private households (proxy)",
                      f"{total} million EUR / {count} households","0.951",
                      "https://www.statistikportal.de/de/veroeffentlichungen/einkommen-der-privaten-haushalte","Verified proxy")

    table = ROOT / TARGET
    raw=table.read_bytes()
    reader=csv.DictReader(StringIO(raw.decode("utf-8-sig")))
    rows=list(reader)
    it=csv.DictReader(StringIO(LABELS.read_text(encoding="utf-8-sig")))
    labels={int(r["CYID"]):r for r in it}
    owci={int(r["CYID"]):r for r in rows}
    db.need(len(owci)==len(rows)==127 and len(labels)==102 and labels.keys()<=owci.keys(), "Unexpected CITY/OWCI coverage")
    pending = {
        32: "Special Dodge City venue; no matching Texas city",
        34: "Special Giza venue; no comparable local figure within five years",
        35: "Fictional Shadow Gate; no source exists",
    }
    audit, changes=[],{}
    for idx,row in owci.items():
        old=int(row["CAVI"])
        label=labels.get(idx,{})
        if idx in sources:
            new, year, region, key, method, inputs, rate, link, state=sources[idx]
            db.need(0<new<2**18, f"CAVI out of range for city {idx}")
            if new!=old:
                changes[idx]=new
                row["CAVI"]=str(new)
        else:
            new,year,region,key,method,inputs,rate,link=old,"","","","","","",""
            state=pending.get(idx,"No corresponding CITY record; preserve this native slot" if not label else "No verified local value in current sources")
        audit.append(dict(CYID=idx,CYNM=label.get("CYNM",""),CYST=label.get("CYST",""),
                          previous_usd=old,proposed_usd=new,reference_period=year,geography=region,
                          source_id=key,method=method,inputs=inputs,local_currency_per_usd=rate,source_url=link,
                          fx_source=IRS if rate and rate!="1" else "",review=state))
    _, names = db.registry(ROOT)
    path,index,name = names[TARGET]
    seed = db.read(ROOT/"Local"/"Seed"/path)
    payload=encode(rows,reader.fieldnames,raw.startswith(b"\xef\xbb\xbf"))
    one,_ = db.import_csv(seed,index,name,raw.decode("utf-8-sig"))
    two,_ = db.import_csv(seed,index,name,payload.decode("utf-8-sig"))
    before=previous.read_table(one,index,name).rows
    after=previous.read_table(two,index,name).rows
    observed={a["CYID"]:{k:b[k] for k in a if a[k]!=b[k]}
              for a,b in zip(before,after,strict=True) if a!=b}
    db.need(observed=={k:{"CAVI":v} for k,v in changes.items()}, "Only OWCI.CAVI may change")
    print(f"{len(labels)} named cities; {len(sources)} sourced ({len(changes)} differ); {len(owci)-len(labels)} unlinked OWCI slots preserved")
    print("Unsourced named rows:",", ".join(f"{i} {labels[i]['CYNM']}" for i in labels.keys()-sources.keys()))
    if apply:
        db.need(table.read_bytes()==raw,"Source CSV changed during verification")
        if changes:
            b=db.make_backup(ROOT)/"CSV"
            b.mkdir()
            (b / table.name).write_bytes(raw)
            atomic(table,payload)
            db.need(table.read_bytes()==payload,"CAVI read-back failed")
            db.finish_backup(b.parent)
        atomic(AUDIT,encode(audit,list(audit[0])))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source_folder",type=Path)
    p.add_argument("--apply",action="store_true")
    a=p.parse_args()
    build(a.source_folder,a.apply)
