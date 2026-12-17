"""Generate research-only CYFW/CYWW candidates; never writes the game or the canonical CITY CSV."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
from functools import lru_cache
import io
import json
import math
from pathlib import Path
import statistics
import time
from urllib.parse import urlencode
from urllib.request import urlopen
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
API = 'https://archive-api.open-meteo.com/v1/archive'
START, END = '2006-01-01', '2020-12-31'
THRESHOLD = 0.254  # millimetres, 0.01 inch liquid equivalent
SLOTS = {13, 16, 20}
MONTHS = {9: 'sep', 1: 'jan'}

def download(url, limit=None):
    for delay in (0, 2, 5):
        if delay: time.sleep(delay)
        try:
            with urlopen(url, timeout=50) as f:
                return f.read() if limit is None else f.read(limit)
        except OSError as error:
            last = error
            if getattr(error, 'code', 0) in (400, 429): break
    raise last

@lru_cache(None)
def loc(row):
    mode, ref, url = row
    if mode.startswith('NASA'):
        lat, lon = map(float, ref.split(','))
    elif mode.startswith('NOAA'):
        prefix = download(url, 128_000).decode('utf-8-sig')
        r = next(csv.DictReader(io.StringIO(prefix)))
        assert r['STATION'] == ref
        lat, lon = float(r['LATITUDE']), float(r['LONGITUDE'])
    else:
        raise ValueError('No verified location in temperature audit')
    if not (-90 < lat < 90 and -180 < lon < 180) or lat == lon == 0:
        raise ValueError('Invalid coordinates')
    return lat, lon

@lru_cache(None)
def sample(lat, lon, east):
    url = API + '?' + urlencode(dict(latitude=lat, longitude=lon, start_date=START, end_date=END,
        hourly='precipitation,snowfall', models='era5', timezone='auto', timeformat='unixtime'))
    obj = json.loads(download(url))
    ts, vals, snow = [obj['hourly'][k] for k in ('time','precipitation','snowfall')]
    if not len(ts) == len(vals) == len(snow) or len(ts) < 131490 or obj['hourly_units']['precipitation'] != 'mm' or obj['hourly_units']['snowfall'] != 'cm':
        raise ValueError('Incomplete or incorrectly scaled input')
    zone = ZoneInfo('America/New_York' if east else obj['timezone'])
    yearly = {m: {y: [0,0,0,0] for y in range(2006,2021)} for m in MONTHS}
    missed = 0
    for i,t in enumerate(ts):
        z = datetime.fromtimestamp(t, timezone.utc).astimezone(zone)
        if z.month not in MONTHS or z.weekday()!=6 or z.hour not in SLOTS or z.year not in yearly[z.month]:
            continue
        v=vals[i:i+3]
        if len(v)!=3 or None in v or snow[i] is None or ts[i+2]-t != 7200:
            missed+=1
            continue
        wet, wet_window, snowy, total=yearly[z.month][z.year]
        yearly[z.month][z.year]=[wet + (v[0]>=THRESHOLD), wet_window+(sum(v)>=THRESHOLD),snowy+(snow[i]>=0.1),total+1]
    out = dict(kickoff_zone=zone.key, source_url=url, latitude=lat, longitude=lon,
               grid_latitude=obj['latitude'],grid_longitude=obj['longitude'],missing_samples=missed)
    for m,label in MONTHS.items():
        blocks=list(yearly[m].values())
        wet,window,snowy,n=map(sum,zip(*blocks))
        if n < 165 or any(not tot for _,_,_,tot in blocks):
            raise ValueError('Too few complete September or January kickoff slots')
        p=100*wet/n
        stderr=statistics.stdev(100*w/total for w,_,_,total in blocks) / math.sqrt(len(blocks))
        out.update({label+'_kickoff_pct':f'{p:.1f}',label+'_window_pct':f'{100*window/n:.1f}',
                    label+'_snow_kickoff_pct':f'{100*snowy/n:.1f}',label+'_slots':n,label+'_year_sd_over_sqrt_n_pct':f'{stderr:.1f}'})
        out['CYFW_candidate' if m==9 else 'CYWW_candidate']=math.floor(p+0.5)
    return out

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--output',type=Path,default=HERE/'city-hourly-precipitation-candidates.csv')
    a.add_argument('--pilot',action='store_true')
    o=a.parse_args()
    def load(p):
        with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
    canonical={r['CYID']:r for r in load(HERE.parents[1]/'TEMPLATES.CITY.csv')}
    city=load(HERE/'city-temperatures-2006-2020.csv')
    assert len(city)==len(canonical)==102 and set(canonical)=={r['CYID'] for r in city}
    if o.pilot:city=[r for r in city if r['CYID'] in {'2','5','6','26'}]
    def run(r):
        cid=r['CYID']; c=canonical[cid]
        assert (c['CYNM'],c['CYST'])==(r['CYNM'],r['CYST'])
        result={k:r[k] for k in ('CYID','CYNM','CYST','clubs','station_or_coordinates')}
        result.update(CYFW_stock=c['CYFW'],CYWW_stock=c['CYWW'])
        try:
            lat,lon=loc((r['source'],r['station_or_coordinates'],r['source_url']))
            north_america=bool(r['clubs']) or -170<lon<-50
            result.update(sample(round(lat,3),round(lon,3),north_america))
            result['review']='Research candidate; roof and gameplay calibration not applied'
        except (OSError,ValueError,KeyError,StopIteration) as error:
            result['review']='Retain stock: '+str(error)
        print(cid,r['CYNM'],result.get('CYFW_candidate'),result.get('CYWW_candidate'),result['review'],flush=True)
        return result
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows=list(pool.map(run,city))
    columns='CYID CYNM CYST clubs station_or_coordinates CYFW_stock CYWW_stock CYFW_candidate CYWW_candidate sep_kickoff_pct jan_kickoff_pct sep_window_pct jan_window_pct sep_snow_kickoff_pct jan_snow_kickoff_pct sep_slots jan_slots sep_year_sd_over_sqrt_n_pct jan_year_sd_over_sqrt_n_pct kickoff_zone latitude longitude grid_latitude grid_longitude missing_samples source_url review'.split()
    tmp=o.output.with_suffix('.tmp')
    with tmp.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,columns,lineterminator='\n');w.writeheader();w.writerows(rows)
    tmp.replace(o.output)
    print('RESULT',sum('CYFW_candidate' in r for r in rows),'of',len(rows),flush=True)
if __name__=='__main__':main()
