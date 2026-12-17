"""Write localized CITY news tickers only, from the reviewed outlets list."""
import argparse
import csv
from io import StringIO
import os
from pathlib import Path
import re
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"Tools"))
import database_tables as db
from table_codec import _open, read as read_table

TARGET="TEMPLATES.CITY.csv"
DOMAIN=re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+")
ENGLISH=("Visit {site} for local news and scores.","Local headlines at {site}.",
         "Follow local news and sports at {site}.","Read the latest local news at {site}.")
LANG={
 "es":"Noticias locales y deportes en {site}.",
 "fr":"Nouvelles locales et sports sur {site}.",
 "de":"Lokalnachrichten und Sport auf {site}.",
 "nl":"Lees lokaal nieuws en sport op {site}.",
 "ro":"Stiri locale si sport pe {site}.",
 "ar-Latn":"Akhbar Giza wal-riyada: {site}.",
}
SPECIAL={"32":"Texas headlines at {site}.","33":"Hoboken news and events at {site}."}

def main(apply=False):
    raw=db.read(ROOT/TARGET)
    with StringIO(raw.decode("utf-8-sig"),newline="") as f:
        r=csv.DictReader(f);fields=r.fieldnames;rows=list(r)
    with (HERE/"city-news-outlets.csv").open(encoding="utf-8-sig",newline="") as f:
        sources=list(csv.DictReader(f))
    by_city={r["CYID"]:r for r in sources}
    db.need(len(by_city)==len(sources)==len(rows) and set(by_city)=={r["CYID"] for r in rows},
            "Expected exactly one verified news source for every CITY row")
    _,files=db.registry(ROOT)
    path,index,table=files[TARGET]
    seed=db.read(ROOT/"Local"/"Seed"/path)
    schema=_open(seed,index,table)[2]
    kind,_,bits=schema.fields["CYNP"]
    db.need(kind==0 and bits%8==0,"Unexpected CYNP layout")
    usable=bits//8-1
    expected={}
    for row in rows:
        cid=row["CYID"]
        data=by_city[cid]
        db.need((data["CYNM"],data["CYST"])==(row["CYNM"],row["CYST"]),f"City identity changed: {cid}")
        site=data["domain"]
        db.need(DOMAIN.fullmatch(site) and not site.startswith("www."),f"Invalid domain: {site}")
        locale=data["locale"]
        template=SPECIAL.get(cid) or (ENGLISH[int(cid)%len(ENGLISH)] if locale=="en" else LANG[locale])
        text=template.format(site=site)
        db.need(len(text.encode("latin-1"))<=usable,f"Ticker exceeds {usable} bytes: {cid} {site}")
        if row["CYNP"]!=text:
            expected[int(cid)]=text
            row["CYNP"]=text
    out=StringIO(newline="")
    w=csv.DictWriter(out,fieldnames=fields,lineterminator="\r\n");w.writeheader();w.writerows(rows)
    payload=out.getvalue().encode("utf-8-sig")
    before,_=db.import_csv(seed,index,table,raw.decode("utf-8-sig"))
    after,_=db.import_csv(seed,index,table,payload.decode("utf-8-sig"))
    old=read_table(before,index,table).rows
    new=read_table(after,index,table).rows
    actual={}
    for a,b in zip(old,new,strict=True):
        changed={k for k in a if a[k]!=b[k]}
        if changed:
            db.need(changed=={"CYNP"},f"Unexpected CITY changes on {a['CYID']}: {changed}")
            actual[a["CYID"]]=b["CYNP"]
    db.need(actual==expected,"Ticker values changed unexpectedly after binary round trip")
    print(f"{len(rows)} verified tickers; {len(actual)} changes; {usable} byte limit; longest {max(len(r['CYNP'].encode('latin-1')) for r in rows)} bytes.")
    if apply and actual:
        db.need(db.read(ROOT/TARGET)==raw,"City table changed during review")
        backup=db.make_backup(ROOT)/"CSV";backup.mkdir()
        (backup/TARGET).write_bytes(raw)
        with tempfile.NamedTemporaryFile(dir=ROOT,prefix=".city-news-",delete=False) as f:
            f.write(payload);tmp=Path(f.name)
        try:
            db.need(db.read(ROOT/TARGET)==raw,"City table changed before apply")
            os.replace(tmp,ROOT/TARGET)
        finally:
            tmp.unlink(missing_ok=True)
        db.need(db.read(ROOT/TARGET)==payload,"Ticker CSV readback failed")
        db.finish_backup(backup.parent)
        print(f"Updated {TARGET}. Original: {backup}.")

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--apply",action="store_true")
    main(cli.parse_args().apply)
