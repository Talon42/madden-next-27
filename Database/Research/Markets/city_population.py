"""Refresh remaining CITY populations from a reviewed, row-keyed source list."""
import argparse
import csv
from io import BytesIO, StringIO, TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

from city_temperatures_2006_2020 import ROOT, HERE, TABLE, db, encode, atomic, previous

US_URL = "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025.csv"
CA_URL = "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1710014801"
ACTIVE_URL = "https://www.census.gov/data/datasets/time-series/demo/popest/2020s-total-metro-and-micro-statistical-areas.html"
LOCAL = HERE / "city-population-audit.csv"
ACTIVE = {*range(30), 37}
PRESERVE = {32: "Dodge City, Texas is a special venue without a verified municipal match",
            34: "Giza is a special venue with a population sentinel; no city-boundary substitution",
            35: "Shadow Gate is a fictional venue; stock sentinel retained"}
# Census incorporated-place FIPS; match exact national estimate row, not county fragments.
US = dict(zip(
    (30, 33, 42, 58, 59, 61, 62, 63, 64, 65, 67, 68, 69, 70, 71, 72, 73, 74, 75,
     77, 78, 79, 82, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98,
     99, 101, 102, 103, 105, 112, 113, 124, 125, 126),
    ("1242575", "3432250", "3611000", "0644000", "4748000", "0602000", "0107000", "5553000",
     "4865000", "4159000", "0203000", "2507000", "3918000", "0668000", "4740000", "1921000",
     "0541000", "0937000", "1021200", "1608830", "1772000", "2071000", "2302100", "2836000",
     "3128000", "3240000", "3314200", "3570500", "3807200", "4055000", "4164900", "4459000",
     "4516000", "4649600", "4967000", "5046000", "5167000", "5414600", "5613900", "4805000",
     "1253000", "1919000", "5101000", "1270600", "4513330", "0664000", "4819000", "4824000"), strict=True))
CANADA = {60: "535", 116: "505", 117: "462", 118: "933", 119: "835",
          120: "421", 122: "825", 123: "602"}
# Local jurisdictions and published dates. No metro substitution for existing city rows.
OTHER = {
 36: (341868, "2025-07-01", "Urban Honolulu CDP", "https://www.census.gov/quickfacts/fact/table/urbanhonolulucdphawaii/BPS030225"),
 39: (693645, "2025-07-01", "District of Columbia", "https://www.census.gov/quickfacts/fact/table/washingtoncitydistrictofcolumbia/PST045224"),
 51: (941927, "2026-01-01", "Amsterdam municipality", "https://business.gov.nl/facts-and-figures/amsterdam/facts-and-figures-about-amsterdam/"),
 52: (1100076, "2025-12-31", "City of Cologne population register", "https://www.stadt-koeln.de/politik-und-verwaltung/statistik/index.html"),
 53: (3700577, "2025-12-31", "Berlin official census-based estimate", "https://www.statistik-berlin-brandenburg.de/a-i-3-j"),
 54: (760656, "2025-12-31", "Frankfurt am Main municipality", "https://www.statistikportal.de/de/gemeindeverzeichnis/06412000"),
 55: (619444, "2025-12-31", "Dusseldorf municipality", "https://www.statistikportal.de/de/gemeindeverzeichnis/05111000"),
 56: (654330, "2025-06-30", "Glasgow City council area", "https://nrscotland.gov.uk/statistics-and-data/council-area-profiles/glasgow-city/"),
 66: (9165819, "2025", "Ciudad de Mexico (2025 Intercensal Survey; private dwellings only)", "https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2026/ei/EIC2025-def_CDMX.pdf"),
 81: (641962, "2025-07-01", "Louisville/Jefferson County metro government balance; not entire county or MSA", "https://www.census.gov/quickfacts/fact/table/louisvillejeffersoncountymetrogovernmentbalancekentucky/POP715223"),
 114: (329737, "2025-07-01", "San Juan municipio", "https://www.census.gov/quickfacts/sanjuanmunicipiopuertorico"),
 121: (1664862, "2025-07-01", "Manhattan / New York County", "https://www.census.gov/quickfacts/fact/table/36061/PST045225"),
}

def main(us_path, ca_path, apply):
    us = {}
    with us_path.open(encoding="latin1", newline="") as f:
        for r in csv.DictReader(f):
            k = r["STATE"] + r["PLACE"]
            if r["SUMLEV"] == "162" and k in US.values():
                db.need(k not in us, f"Duplicate Census place {k}")
                us[k] = r
    ca = {}
    with ZipFile(ca_path) as z, z.open("17100148.csv") as f:
        for r in csv.DictReader(TextIOWrapper(f, encoding="utf-8-sig", newline="")):
            c = r["DGUID"]
            if (r["REF_DATE"] == "2025" and c.startswith("2021S0503") and c[-3:] in CANADA.values()
                and r["Gender"] == "Total - gender" and r["Age group"] == "All ages"):
                db.need(c[-3:] not in ca, f"Duplicate StatCan CMA {c}")
                ca[c[-3:]] = r
    db.need(set(us) == set(US.values()), f"Missing Census places: {set(US.values())-set(us)}")
    db.need(set(ca) == set(CANADA.values()), f"Missing StatCan CMAs: {set(CANADA.values())-set(ca)}")
    raw = TABLE.read_bytes()
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""))
    rows = list(reader)
    ids = {int(r["CYID"]) for r in rows}
    db.need(len(rows) == len(ids) == 102 and ids == ACTIVE | PRESERVE.keys() | US.keys() | CANADA.keys() | OTHER.keys(),
            "Unexpected CITY lookup coverage")
    _, names = db.registry(ROOT)
    path, member, name = names[previous.TARGET]
    seed = db.read(ROOT / "Local" / "Seed" / path)
    native = {r["CYID"]: r for r in previous.read_table(seed, member, name).rows}
    audit, planned = [], {}
    for row in rows:
        cid = int(row["CYID"])
        label, state = row["CYNM"], row["CYST"]
        db.need((label, state) == (native[cid]["CYNM"], native[cid]["CYST"]), f"CITY identity changed: {cid}")
        old = int(native[cid]["CPOP"])
        tid = ""
        if cid in ACTIVE:
            new = old
            when = "2025-07-01"
            geo = "Previously updated club market"
            url = ACTIVE_URL
            if cid == 15:
                geo = "New York City proper; metro exceeds field width"
                url = "https://www.census.gov/quickfacts/newyorkcitynewyork"
            status = "Already updated; retained"
        elif cid in PRESERVE:
            new, when, geo, url, status = old, "", "", "", PRESERVE[cid]
        elif cid in US:
            d = us[US[cid]]
            db.need(d["STNAME"] == state and d["NAME"].casefold().startswith(label.casefold()+" "), f"Bad Census city match {cid}")
            new, when, geo, url, tid, status = int(d["POPESTIMATE2025"]), "2025-07-01", d["NAME"], US_URL, US[cid], "Verified"
        elif cid in CANADA:
            d = ca[CANADA[cid]]
            new, when, geo, url, tid, status = int(d["VALUE"]), "2025-07-01", d["GEO"], CA_URL, d["DGUID"], "Verified"
        else:
            new, when, geo, url = OTHER[cid]
            status = "Verified"
        db.need(0 < new <= 16777215, f"Out of CPOP range: {cid}")
        current = int(row["CPOP"])
        db.need(current in {old, new}, f"Manual CPOP edit detected for {label}: {current}")
        audit.append(dict(CYID=cid,CYNM=label,CYST=state,CPOP_before=old,CPOP_after=new,
                          reference_date=when,source_geography=geo,source_id=tid,source_url=url,review=status))
        if new != current:
            planned[cid] = new
            row["CPOP"] = str(new)
    payload = encode(rows, reader.fieldnames, True)
    before, _ = db.import_csv(seed, member, name, raw.decode("utf-8-sig"))
    after, _ = db.import_csv(seed, member, name, payload.decode("utf-8-sig"))
    old_rows = previous.read_table(before, member, name).rows
    new_rows = previous.read_table(after, member, name).rows
    actual = {a["CYID"]: {k:b[k] for k in a if a[k] != b[k]}
              for a,b in zip(old_rows,new_rows,strict=True) if a != b}
    db.need(actual == {k:{"CPOP":v} for k,v in planned.items()}, "Only CPOP may change")
    print(f"Verified {len(rows)-len(ACTIVE)-len(PRESERVE)} previously unrefreshed records; {len(planned)} changes; {len(PRESERVE)} special cases retained")
    if apply:
        db.need(TABLE.read_bytes() == raw, "CITY CSV changed during review")
        if planned:
            backup = db.make_backup(ROOT) / "CSV"
            backup.mkdir()
            (backup / TABLE.name).write_bytes(raw)
            atomic(TABLE, payload)
            db.need(TABLE.read_bytes() == payload, "CSV write verification failed")
            db.finish_backup(backup.parent)
            print(f"Updated {TABLE.name}; backup {backup}")
        atomic(LOCAL, encode(audit, list(audit[0])))

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--us-csv", type=Path, required=True)
    p.add_argument("--canada-zip", type=Path, required=True)
    p.add_argument("--apply", action="store_true")
    a=p.parse_args()
    main(a.us_csv, a.canada_zip, a.apply)
