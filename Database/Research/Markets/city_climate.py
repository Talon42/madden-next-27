"""Update known CITY temperature fields from NOAA; never write weather weights."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from decimal import Decimal, ROUND_HALF_UP
from io import StringIO
import os
from pathlib import Path
import sys
import tempfile
from urllib.request import urlopen

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"Tools"))
import database_tables as db
from table_codec import read as read_table

# These are nearby observing stations, not conditions for a particular kickoff.
ACTIVE={
 0:("USW00094846","CHICAGO OHARE"),1:("USW00093814","CINCINNATI"),
 2:("USW00014733","BUFFALO"),3:("USW00003017","DENVER"),
 4:("USW00014820","CLEVELAND"),5:("USW00012842","TAMPA"),
 6:("USW00023183","PHOENIX"),7:("USW00023174","LOS ANGELES INTL"),
 8:("USW00003947","KANSAS CITY"),9:("USW00093819","INDIANAPOLIS"),
 10:("USW00003927","DALLAS FT WORTH"),11:("USW00012839","MIAMI"),
 12:("USW00013739","PHILADELPHIA"),13:("USW00013874","ATLANTA"),
 14:("USC00047821","SAN JOSE"),15:("USW00014734","NEWARK"),
 16:("USW00013889","JACKSONVILLE"),17:("USW00094847","DETROIT"),
 18:("USW00014898","GREEN BAY"),19:("USW00013881","CHARLOTTE"),
 20:("USW00054704","NORWOOD"),21:("USW00023169","LAS VEGAS"),
 22:("USW00023174","LOS ANGELES INTL"),23:("USW00093721","BALTIMORE"),
 24:("USW00013743","WASHINGTON"),25:("USW00012916","NEW ORLEANS"),
 26:("USW00024233","SEATTLE"),27:("USW00094823","PITTSBURGH"),
 28:("USW00013897","NASHVILLE"),29:("USW00014922","MINNEAPOLIS"),
 37:("USW00012918","HOUSTON HOBBY"),
}
PROXIES={
 1:"Cincinnati/Northern Kentucky airport proxy",6:"Phoenix Sky Harbor proxy for Glendale",
 10:"Dallas-Fort Worth airport proxy for Arlington",11:"Miami International proxy for Miami Gardens",
 14:"San Jose station proxy for Santa Clara",15:"Newark airport proxy for East Rutherford",
 20:"Norwood Memorial proxy for Foxborough",21:"Harry Reid airport proxy for Paradise",
 24:"Reagan National proxy for Landover"
}
CATALOG="""36,USW00022521,HONOLULU,Honolulu
39,USW00013743,WASHINGTON,Reagan National proxy for Washington
42,USW00014733,BUFFALO,Buffalo
58,USW00023174,LOS ANGELES,Los Angeles International
59,USW00013893,MEMPHIS,Memphis
61,USC00040192,ANAHEIM,Anaheim local
62,USW00013876,BIRMINGHAM,Birmingham
63,USW00014839,MILWAUKEE,Milwaukee
64,USW00012921,SAN ANTONIO,San Antonio
65,USW00024229,PORTLAND,Portland Oregon
67,USW00026451,ANCHORAGE,Anchorage
68,USW00014739,BOSTON,Boston
69,USW00014821,COLUMBUS,Columbus Ohio
70,USC00047821,SAN JOSE,San Jose local
71,USW00013891,KNOXVILLE,Knoxville
72,USW00014933,DES MOINES,Des Moines
73,USW00013963,LITTLE ROCK,Little Rock
74,USW00014740,HARTFORD,Bradley Airport proxy for Hartford
75,USC00072730,DOVER,Dover
77,USW00024131,BOISE,Boise
78,USW00013995,SPRINGFIELD,Springfield Illinois
79,USW00013996,TOPEKA,Topeka
81,USW00093821,LOUISVILLE,Louisville
82,USW00014605,AUGUSTA,Augusta Maine
84,USW00003940,JACKSON,Jackson Mississippi
85,USW00014939,LINCOLN,Lincoln Nebraska
86,USW00023169,LAS VEGAS,Las Vegas
87,USW00014745,CONCORD,Concord New Hampshire
88,USW00023049,SANTA FE,Santa Fe New Mexico
89,USW00024011,BISMARCK,Bismarck
90,USW00013967,OKLAHOMA CITY,Oklahoma City
91,USW00024232,SALEM,Salem Oregon
92,USW00014765,PROVIDENCE,T F Green proxy for Providence
93,USW00013883,COLUMBIA,Columbia South Carolina
94,USW00024025,PIERRE,Pierre South Dakota
95,USW00024127,SALT LAKE CITY,Salt Lake City
96,USW00094705,MONTPELIER,Montpelier
97,USW00013740,RICHMOND,Richmond Virginia
98,USW00013866,CHARLESTON,Charleston West Virginia
99,USW00024018,CHEYENNE,Cheyenne
101,USW00013958,AUSTIN,Austin
102,USW00012815,ORLANDO,Orlando International
103,USW00014923,MOLINE,Quad Cities airport proxy for Davenport
105,USW00013743,WASHINGTON,Reagan National proxy for Alexandria
112,USW00093805,TALLAHASSEE,Tallahassee
113,USW00013880,CHARLESTON,Charleston South Carolina
114,RQW00011641,SAN JUAN,San Juan
121,USW00094728,NEW YORK CNTRL PK,Manhattan Central Park
124,USW00023232,SACRAMENTO,Sacramento
125,USW00013960,DALLAS,Dallas Love Field
126,USW00023044,EL PASO,El Paso"""
URL="https://www.ncei.noaa.gov/data/normals-monthly/1991-2020/access/{}.csv"
TEMP="MLY-TAVG-NORMAL"
WET="MLY-PRCP-AVGNDS-GE001HI"
SNOW="MLY-SNOW-AVGNDS-GE001TI"
SEASON={"09":30,"10":31,"11":30,"12":31,"01":31}
TARGET="TEMPLATES.CITY.csv"

def norm(row,key):
    val=row.get(key,"").strip()
    if not val:
        return None
    n=Decimal(val)
    return n if n > -900 else None

def percent(months,key,days):
    values=[norm(months[m],key) for m in days]
    if any(v is None for v in values):
        return ""
    return str((100*sum(values)/sum(days.values())).quantize(Decimal("0.1"),rounding=ROUND_HALF_UP))

def fetch(station):
    try:
        with urlopen(URL.format(station),timeout=15) as source:
            rows=list(csv.DictReader(source.read().decode("utf-8-sig").splitlines()))
        db.need(len(rows)==12 and all(r["STATION"]==station for r in rows),f"Unexpected source payload {station}")
        return rows[0]["NAME"],{r["DATE"]:r for r in rows},""
    except (OSError,ValueError,KeyError) as e:
        return "",{},f"No validated NOAA download: {e}"

def main(apply=False):
    _, names=db.registry(ROOT)
    path,index,table=names[TARGET]
    seed=db.read(ROOT/"Local"/"Seed"/path)
    base={str(r["CYID"]):r for r in read_table(seed,index,table).rows}
    raw=db.read(ROOT/TARGET)
    with StringIO(raw.decode("utf-8-sig"),newline="") as f:
        reader=csv.DictReader(f); fields=reader.fieldnames; rows=list(reader)
    stations={k:(i,label,PROXIES.get(k,"Representative local station")) for k,(i,label) in ACTIVE.items()}
    for cyid,station,pattern,note in csv.reader(CATALOG.splitlines()):
        stations[int(cyid)]=station,pattern,note
    with ThreadPoolExecutor(max_workers=12) as ex:
        ids=sorted({sid for sid,_,_ in stations.values()})
        downloads=dict(zip(ids,ex.map(fetch,ids),strict=True))
    scope={}
    for t in csv.DictReader((ROOT/"TEMPLATES.TEAM.csv").open(encoding="utf-8-sig",newline="")):
        if 1<=int(t["TGID"])<=32 and t["TGID"]==t["TOID"]:
            scope.setdefault(int(t["CYID"]),[]).append(t["TSNA"])
    db.need(set(scope)==set(ACTIVE),"Active CITY lookup changed; review club-to-city links first")
    sums={}
    audit=[]
    changes={}
    for city in rows:
        cid=int(city["CYID"])
        total=sum(int(city[k]) for k in ("CYFP","CYRP","CYSP","CYWP"))
        sums[total]=sums.get(total,0)+1
        active=" / ".join(scope.get(cid,[]))
        row={"CYID":cid,"CYNM":city["CYNM"],"CYST":city["CYST"],"clubs":active,"station_id":"","station_name":"","source_url":"",
             "jan_mean_f":"","sep_mean_f":"","CYAJ_before":city["CYAJ"],"CYAJ_after":city["CYAJ"],
             "CYAS_before":city["CYAS"],"CYAS_after":city["CYAS"],
             "sep_wet_days_pct":"","dec_wet_days_pct":"","sep_jan_wet_days_pct":"",
             "sep_snow_days_pct":"","dec_snow_days_pct":"","sep_jan_snow_days_pct":"",
             "CYRP_retained":city["CYRP"],"CYSP_retained":city["CYSP"],"CYFP_retained":city["CYFP"],
             "CYWP_retained":city["CYWP"],"weather_values_sum":total,"review":""}
        audit.append(row)
        if cid not in stations:
            row["review"]=("Special stadium or practice location; keep stock" if cid in {30,32,33,34,35} else "International climate normals not confirmed in this pass; keep stock")
            continue
        sid,expected,note=stations[cid]
        label,months,error=downloads[sid]
        row.update(station_id=sid,station_name=label,source_url=URL.format(sid))
        if error or expected not in label:
            row["review"]=error or f"Station geography not confirmed: expected {expected}"
            continue
        if not months.keys()>=SEASON.keys():
            row["review"]="Incomplete station months; values retained"
            continue
        row.update(sep_wet_days_pct=percent(months,WET,{"09":30}),dec_wet_days_pct=percent(months,WET,{"12":31}),
                   sep_jan_wet_days_pct=percent(months,WET,SEASON),sep_snow_days_pct=percent(months,SNOW,{"09":30}),
                   dec_snow_days_pct=percent(months,SNOW,{"12":31}),sep_jan_snow_days_pct=percent(months,SNOW,SEASON))
        j,s=norm(months["01"],TEMP),norm(months["09"],TEMP)
        if j is None or s is None:
            row["review"]=note+"; missing January or September mean; values retained"
            continue
        vals={"CYAJ":str(j.quantize(Decimal(1),rounding=ROUND_HALF_UP)),
              "CYAS":str(s.quantize(Decimal(1),rounding=ROUND_HALF_UP))}
        if any(not 0<=int(x)<=127 for x in vals.values()):
            row["review"]=note+"; average exceeds unsigned field; values retained"
            continue
        if any(city[f] not in {str(base[str(cid)][f]),v} for f,v in vals.items()):
            row["review"]=note+"; current temperatures differ from the pinned baseline; manual edit retained"
            continue
        row.update(jan_mean_f=str(j),sep_mean_f=str(s),CYAJ_after=vals["CYAJ"],CYAS_after=vals["CYAS"])
        row["review"]=note+("; snowfall frequency unavailable for some months, not treated as zero"
                            if not row["sep_jan_snow_days_pct"] else "")
        diff={f:v for f,v in vals.items() if city[f]!=v}
        if diff:
            changes[cid]=diff
            city.update(diff)
    out=StringIO(newline="")
    writer=csv.DictWriter(out,fieldnames=fields,lineterminator="\r\n");writer.writeheader();writer.writerows(rows)
    payload=out.getvalue().encode("utf-8-sig")
    codec,found=db.import_csv(seed,index,table,payload.decode("utf-8-sig"))
    before,_=db.import_csv(seed,index,table,raw.decode("utf-8-sig"))
    old=read_table(before,index,table).rows
    new=read_table(codec,index,table).rows
    actual={int(a["CYID"]):{f:str(b[f]) for f in a if a[f]!=b[f]}
            for a,b in zip(old,new,strict=True) if a!=b}
    db.need(actual==changes,"Candidate changed unexpected CITY fields")
    with (HERE/"city-climate-audit.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(audit[0]));w.writeheader();w.writerows(audit)
    checked=sum(bool(r["jan_mean_f"]) for r in audit)
    print(f"{checked}/{len(rows)} CITY rows verified ({sum(bool(r['clubs'] and r['jan_mean_f']) for r in audit)}/31 active venue-city rows).")
    print(f"{len(changes)} cities differ; {sum(map(len,changes.values()))} temperature cells. Weather sum counts: {sorted(sums.items())}")
    for r in audit:
        if not r["jan_mean_f"]:
            print(f"REVIEW {r['CYID']:>3} {r['CYNM']}: {r['review']}")
    if apply and changes:
        db.need(db.read(ROOT/TARGET)==raw,"CITY CSV changed during review")
        backup=db.make_backup(ROOT)/"CSV"
        backup.mkdir()
        (backup/TARGET).write_bytes(raw)
        with tempfile.NamedTemporaryFile(dir=ROOT,prefix=".city-climate-",delete=False) as f:
            f.write(payload);tmp=Path(f.name)
        try:
            db.need(db.read(ROOT/TARGET)==raw,"CITY CSV changed before apply")
            os.replace(tmp,ROOT/TARGET)
        finally:
            tmp.unlink(missing_ok=True)
        db.need(db.read(ROOT/TARGET)==payload,"CITY CSV verification failed")
        db.finish_backup(backup.parent)
        print(f"Updated canonical {TARGET}; backup: {backup}.")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply",action="store_true",help="apply only verified temperature cells to the canonical CSV")
    main(parser.parse_args().apply)