import csv, io, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
DIR=Path(__file__).resolve().parent
ACS="https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-{}.dat"
NOAA="https://www.ncei.noaa.gov/data/normals-annualseasonal/1991-2020/access/{}.csv"
NOAA_MONTHLY="https://www.ncei.noaa.gov/data/normals-monthly/1991-2020/access/{}.csv"
def get(url):
    with urllib.request.urlopen(url,timeout=70) as r:
        return r.read().decode("utf-8-sig")
def acs(table):
    return {r['GEO_ID'][-5:]:r for r in csv.DictReader(io.StringIO(get(ACS.format(table))),delimiter='|') if r['GEO_ID'][:3]=='310' and len(r['GEO_ID'])==14}
def station(id):
    r=next(csv.DictReader(io.StringIO(get(NOAA.format(id)))))
    assert r['STATION']==id
    return r
def months(station_id):
    rows = {int(r["DATE"]): r for r in csv.DictReader(io.StringIO(get(NOAA_MONTHLY.format(station_id)))) if r["STATION"] == station_id}
    return {key: rows[month]["MLY-TAVG-NORMAL"].strip() for month, key in ((1, "jan_temp_f"), (9, "sep_temp_f"))}
def main():
    src=list(csv.DictReader((DIR/'market_sources.csv').open(encoding='utf-8')))
    assert len(src)==32 and len({r['team_key'] for r in src})==32
    with ThreadPoolExecutor(max_workers=12) as pool:
        inc=pool.submit(acs,'b19013')
        pop=pool.submit(acs,'b01003')
        wx={s:pool.submit(station,s) for s in {r['noaa_station'] for r in src}}
        monthly={s:pool.submit(months,s) for s in wx}
        rows=[]
        for r in src:
            i=inc.result()[r['msa_cbsa']]; p=pop.result()[r['msa_cbsa']]
            w=wx[r['noaa_station']].result()
            out=dict(r,median_household_income_2024_usd=i['B19013_E001'],income_moe_90pct_usd=i['B19013_M001'],population_acs_5yr=p['B01003_E001'],station_name=w['NAME'],station_lat=w['LATITUDE'],station_lon=w['LONGITUDE'])
            out.update(monthly[r['noaa_station']].result())
            assert all(-70 < float(out[k]) < 130 for k in ('jan_temp_f', 'sep_temp_f')), out
            for field,key in [('annual_temp_f','ANN-TAVG-NORMAL'),('annual_precip_inches','ANN-PRCP-NORMAL'),('annual_snow_inches','ANN-SNOW-NORMAL')]:
                v=w.get(key,'').strip()
                out[field]=v if v and float(v)>-900 else ''
            assert 0<int(out['median_household_income_2024_usd']) and 0<int(out['population_acs_5yr']) and out['annual_temp_f'] and out['annual_precip_inches'],out
            rows.append(out)
    with (DIR/'markets_2026.csv').open('w',encoding='utf-8',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]))
        wr.writeheader(); wr.writerows(rows)
if __name__=='__main__':
    main()
