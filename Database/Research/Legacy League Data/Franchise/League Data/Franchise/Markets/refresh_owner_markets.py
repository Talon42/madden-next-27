import csv, io, sys
from pathlib import Path
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
B='https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-{}.dat'
P='https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/metro/totals/cbsa-est2025-alldata.csv'
NY='https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025_36.csv'
N='https://www.ncei.noaa.gov/data/normals-monthly/1991-2020/access/{}.csv'
def rows(url, delimiter=',',encoding='utf-8-sig'):
    for attempt in range(3):
        try:
            with urlopen(url,timeout=45) as f: data=f.read().decode(encoding)
            return list(csv.DictReader(io.StringIO(data),delimiter=delimiter))
        except OSError:
            if attempt==2: raise
def acs(k):
    t=k.upper()+'_E001'
    return {r['GEO_ID'][-5:]:int(r[t]) for r in rows(B.format(k),'|') if ((r['GEO_ID'].startswith('310') and len(r['GEO_ID'])==14) or r['GEO_ID'].endswith('US3651000')) and r[t].isdigit()}
def pop():
    result={}
    for r in rows(P,encoding='latin1'):
        if r['LSAD']!='Metropolitan Statistical Area': continue
        key=r['CBSA']
        assert key and key not in result,key
        result[key]=r
    return result
def monthly(station):
    return {r['DATE']:r for r in rows(N.format(station))}
def number(v):
    return float(v) if v and float(v)>-900 else ''
def k_is_snow(key,row):
    return key=='DEN' or (row['dec_snow_in'] or 0)>=3
def main(source,output):
    with source.open(encoding='utf-8-sig',newline='') as f: teams=list(csv.DictReader(f))
    assert len(teams)==32
    with ThreadPoolExecutor(max_workers=12) as p:
        income=p.submit(acs,'b19025'); hh=p.submit(acs,'b11001'); pp=p.submit(pop)
        ny=p.submit(rows,NY)
        qq={t:p.submit(monthly,t) for t in {r['noaa_station'] for r in teams}}
        data=[]
        for r in teams:
            key,st=r['msa_cbsa'],r['noaa_station']
            x=pp.result()[key]; prev,now=[int(x[f'POPESTIMATE{y}']) for y in (2024,2025)]
            if key=='35620':
                place,= [y for y in ny.result() if y['SUMLEV']=='162' and y['PLACE']=='51000']
                prev,now=[int(place[f'POPESTIMATE{y}']) for y in (2024,2025)]
                key='51000'
            row=dict(r,demographic_geography='New York city (CPOP 24-bit fallback)' if key=='51000' else 'Metro',official_metro_name=x['NAME'],pop_2024=prev,pop_2025=now,growth_pct=round((now-prev)*100/prev,4),mean_household_income_2024_usd=round(income.result()[key]/hh.result()[key]))
            for month,abbr in [('09','sep'),('12','dec')]:
                vals=qq[st].result()[month]
                assert vals['STATION']==st
                for suffix,field in [('high_f','TMAX'),('low_f','TMIN'),('precip_in','PRCP'),('snow_in','SNOW')]:
                    row[f'{abbr}_{suffix}']=number(vals.get(f'MLY-{field}-NORMAL',''))
            row['typical_weather']='snow' if k_is_snow(r['team_key'],row) else 'rain' if max(row['sep_precip_in'],row['dec_precip_in'])>=3.5 else 'sun'
            data.append(row)
    with output.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,data[0].keys()); w.writeheader(); w.writerows(data)
if __name__=='__main__': main(*map(Path,sys.argv[1:]))
