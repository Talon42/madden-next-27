"""Refresh CITY January and September temperatures to 2006–2020."""
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, ROUND_HALF_UP
from io import StringIO
import argparse
import csv
import json
import os
from pathlib import Path
import tempfile
from urllib.request import urlopen

import city_climate as previous

ROOT, HERE, db = previous.ROOT, previous.HERE, previous.db
TABLE = ROOT / previous.TARGET
AUDIT = HERE / "city-temperatures-2006-2020.csv"
NOAA = previous.URL.replace("1991-2020", "2006-2020")
NASA = ("https://power.larc.nasa.gov/api/temporal/monthly/point"
        "?parameters=T2M&community=SB&longitude={lon}&latitude={lat}"
        "&format=JSON&start=2006&end=2020")
# City-center coordinates. POWER represents the local MERRA-2 grid cell,
# not a station reading or the game venue's exact elevation.
WORLD = {
    51: ("Amsterdam", "52.37", "4.90"),
    52: ("Cologne", "50.94", "6.96"),
    53: ("Berlin", "52.52", "13.41"),
    54: ("Frankfurt", "50.11", "8.68"),
    55: ("Dusseldorf", "51.23", "6.77"),
    56: ("Glasgow", "55.86", "-4.25"),
    60: ("Toronto", "43.65", "-79.38"),
    66: ("Mexico City", "19.43", "-99.13"),
    116: ("Ottawa", "45.42", "-75.70"),
    117: ("Montreal", "45.50", "-73.57"),
    118: ("Vancouver", "49.28", "-123.12"),
    119: ("Edmonton", "53.55", "-113.49"),
    120: ("Quebec", "46.81", "-71.21"),
    122: ("Calgary", "51.04", "-114.07"),
    123: ("Winnipeg", "49.90", "-97.14"),
}
SPECIAL = {30, 32, 33, 34, 35}
FIELDS = ("CYAJ", "CYAS")

def download(url):
    # Retry transient network or service errors without changing source.
    for attempt in range(3):
        try:
            with urlopen(url, timeout=20) as f:
                return f.read().decode("utf-8-sig")
        except OSError:
            if attempt == 2:
                raise

def lookup(sid, expected):
    url = NOAA.format(sid)
    rows = list(csv.DictReader(StringIO(download(url))))
    months = {r["DATE"]: r for r in rows}
    db.need(len(rows) == len(months) == 12, "Incomplete NOAA series")
    db.need(all(r["STATION"] == sid and expected in r["NAME"] for r in rows),
            "NOAA station ID or name mismatch")
    temps = tuple(previous.norm(months[m], previous.TEMP) for m in ("01", "09"))
    db.need(all(n is not None for n in temps), "Missing NOAA monthly mean")
    return temps, rows[0]["NAME"]

def world(lat, lon):
    obj = json.loads(download(NASA.format(lat=lat, lon=lon)), parse_float=Decimal)
    header = obj["header"]
    db.need(header["sources"] == ["MERRA2"] and header["start"] == "20060101"
            and header["end"] == "20201231", "Unexpected POWER source or date range")
    db.need(obj["parameters"]["T2M"]["units"] == "C", "Unexpected POWER temperature units")
    series = obj["properties"]["parameter"]["T2M"]
    means = []
    for month in ("01", "09"):
        values = [Decimal(series[f"{y}{month}"]) for y in range(2006, 2021)]
        db.need(all(-90 < v < 60 for v in values), "Missing or invalid POWER monthly observation")
        means.append(sum(values) / len(values) * Decimal("1.8") + 32)
    return tuple(means), "NASA POWER MERRA-2 grid cell"

def encode(rows, fields, bom=False):
    out = StringIO(newline="")
    w = csv.DictWriter(out, fieldnames=fields, lineterminator="\r\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue().encode("utf-8-sig" if bom else "utf-8")

def atomic(path, payload):
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".city-climate-", delete=False) as f:
        f.write(payload)
        temp = Path(f.name)
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)

def main(apply):
    raw = TABLE.read_bytes()
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""))
    rows = list(reader)
    with (HERE / "city-climate-audit.csv").open(encoding="utf-8-sig", newline="") as f:
        prior = {int(r["CYID"]): r for r in csv.DictReader(f)}
    stations = dict(previous.ACTIVE)
    for cid, sid, pattern, _ in csv.reader(previous.CATALOG.splitlines()):
        stations[int(cid)] = (sid, pattern)
    # The older San Jose station has no 15-year file. Use the local airport.
    for cid in (14, 70):
        stations[cid] = ("USW00023293", "SAN JOSE")
    db.need(len(rows) == len(prior) == 102, "Unexpected CITY row count")
    db.need({int(r["CYID"]) for r in rows} == stations.keys() | WORLD.keys() | SPECIAL,
            "Unexpected CITY lookup coverage")
    sources, pending = {}, {}
    with ThreadPoolExecutor(max_workers=12) as pool:
        for row in rows:
            cid, name = int(row["CYID"]), row["CYNM"]
            db.need(name == prior[cid]["CYNM"], f"City changed for ID {cid}")
            if cid in stations:
                sid, pattern = stations[cid]
                key = (sid, pattern)
                if key not in pending:
                    pending[key] = pool.submit(lookup, *key)
                sources[cid] = (key, "NOAA station normal", NOAA.format(sid), sid)
            elif cid in WORLD:
                expected, lat, lon = WORLD[cid]
                db.need(expected == name, f"Coordinate mapping does not match {name}")
                key = (lat, lon)
                pending[key] = pool.submit(world, lat, lon)
                sources[cid] = (key, "NASA POWER MERRA-2", NASA.format(lat=lat, lon=lon), f"{lat},{lon}")
    audit, planned = [], {}
    for row in rows:
        cid = int(row["CYID"])
        old = {field: prior[cid][field + "_after"] for field in FIELDS}
        report = dict(CYID=cid, CYNM=row["CYNM"], CYST=row["CYST"],
                      clubs=prior[cid]["clubs"], period="2006–2020", source="",
                      station_or_coordinates="", location="", source_url="",
                      january_f="", september_f="", CYAJ_before=old["CYAJ"],
                      CYAS_before=old["CYAS"], CYAJ_after=row["CYAJ"],
                      CYAS_after=row["CYAS"], review="")
        audit.append(report)
        if cid in SPECIAL:
            report["review"] = "Preserved special venue/practice climate"
            continue
        key, method, url, locator = sources[cid]
        report.update(source=method, station_or_coordinates=locator, source_url=url)
        try:
            (jan, sep), label = pending[key].result()
        except (OSError, ValueError, KeyError) as exc:
            report["review"] = f"Not verified: {exc}"
            continue
        new = {f: str(int(v.quantize(Decimal(1), rounding=ROUND_HALF_UP)))
               for f, v in zip(FIELDS, (jan, sep), strict=True)}
        if any(not 0 <= int(v) <= 127 for v in new.values()):
            report["review"] = "Not applied: outside unsigned CITY field range"
            continue
        if any(row[f] not in {old[f], new[f]} for f in FIELDS):
            report["review"] = "Not applied: manual edit differs from prior and proposed values"
            continue
        report.update(location=label, january_f=f"{jan:.2f}", september_f=f"{sep:.2f}",
                      CYAJ_after=new["CYAJ"], CYAS_after=new["CYAS"], review="Verified")
        diff = {f: v for f, v in new.items() if row[f] != v}
        if diff:
            planned[cid] = diff
            row.update(diff)
    verified = [r for r in audit if r["review"] == "Verified"]
    if len(verified) < 97:
        for r in audit:
            if r["review"] != "Verified" and int(r["CYID"]) not in SPECIAL:
                print(r["CYID"], r["CYNM"], r["review"])
    print(f"{len(verified)}/102 verified, {sum(bool(r['clubs']) for r in verified)}/31 active city records")
    print(f"{len(planned)} cities changed, {sum(map(len, planned.values()))} cells to update")
    _, registry = db.registry(ROOT)
    path, index, table = registry[previous.TARGET]
    seed = db.read(ROOT / "Local" / "Seed" / path)
    payload = encode(rows, reader.fieldnames, True)
    before, _ = db.import_csv(seed, index, table, raw.decode("utf-8-sig"))
    after, _ = db.import_csv(seed, index, table, payload.decode("utf-8-sig"))
    original = previous.read_table(before, index, table).rows
    updated = previous.read_table(after, index, table).rows
    actual = {int(a["CYID"]): {f: str(b[f]) for f in a if a[f] != b[f]}
              for a, b in zip(original, updated, strict=True) if a != b}
    db.need(actual == planned, "Codec does not preserve unrelated CITY values")
    if apply:
        db.need(len(verified) == 97, "Partial coverage; review before replacing the complete data set")
        db.need(TABLE.read_bytes() == raw, "CITY CSV changed during download")
        if planned:
            backup = db.make_backup(ROOT) / "CSV"
            backup.mkdir()
            (backup / TABLE.name).write_bytes(raw)
            atomic(TABLE, payload)
            db.need(TABLE.read_bytes() == payload, "CSV write verification failed")
            db.finish_backup(backup.parent)
            print(f"Updated canonical CSV, backup: {backup}")
        atomic(AUDIT, encode(audit, list(audit[0])))

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--apply", action="store_true")
    main(p.parse_args().apply)
