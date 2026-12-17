"""Build City weather recommendations from 2006-2020 kickoff or daily data. No game writes."""
from calendar import monthrange
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import csv, io, json, math, statistics
from urllib.parse import urlencode
from city_hourly_precipitation import HERE, THRESHOLD, download

def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

@lru_cache(None)
def daily(source, ident, source_url):
    if source.startswith('NOAA'):
        r=list(csv.DictReader(io.StringIO(download(source_url).decode('utf-8-sig'))))
        assert len(r)==12 and all(x['STATION']==ident for x in r)
        fld='MLY-PRCP-AVGNDS-GE001HI'
        return (100*float(r[8][fld])/30, 100*float(r[0][fld])/31, source_url, 'NOAA station days')
    if source.startswith('NASA'):
        lat,lon=map(float,ident.split(','))
        url='https://power.larc.nasa.gov/api/temporal/daily/point?'+urlencode(dict(
            parameters='PRECTOTCORR',community='SB',longitude=lon,latitude=lat,
            start='20060101',end='20201231',format='JSON'))
        d=json.loads(download(url))['properties']['parameter']['PRECTOTCORR']
        pct=[]
        for month in (9,1):
            v=[x for t,x in d.items() if int(t[4:6])==month and x>=0]
            assert len(v)==15*monthrange(2020,month)[1]
            pct.append(100*sum(x>=THRESHOLD for x in v)/len(v))
        return (*pct,url,'NASA POWER grid days')
    raise ValueError('No verified weather location')

def main():
    raw=read(HERE/'city-temperatures-2006-2020.csv')
    stock={r['CYID']:r for r in read(HERE.parents[1]/'TEMPLATES.CITY.csv')}
    assert len(raw)==len(stock)==102 and {r['CYID'] for r in raw}==set(stock)
    hourly={}
    for fn in ('city-hourly-precipitation-candidates.csv','city-hourly-precipitation-pilot.csv'):
        for r in read(HERE/fn):
            if r['CYFW_candidate']: hourly[r['CYID']]=r
    def fetch(r):
        try:
            if r['CYID']=='75':
                return daily('NOAA', 'USW00013781', 'https://www.ncei.noaa.gov/data/normals-monthly/2006-2020/access/USW00013781.csv')
            return daily(r['source'],r['station_or_coordinates'],r['source_url'])
        except (OSError,KeyError,ValueError,AssertionError) as err:return str(err) or 'Invalid daily source'
    with ThreadPoolExecutor(max_workers=6) as pool:
        observed=dict(zip((r['CYID'] for r in raw),pool.map(fetch,raw)))
    factors=[{},{}]
    for cid,h in hourly.items():
        d=observed[cid]
        if not isinstance(d,str) and d[3]=='NOAA station days':
            key=h['station_or_coordinates']
            for i,m in enumerate(('sep','jan')):
                if d[i]>=4:factors[i][key]=float(h[m+'_kickoff_pct'])/d[i]
    assert all(len(d)>=7 for d in factors),[len(d) for d in factors]
    scale=[statistics.median(f.values()) for f in factors]
    print('Fallback median conversion',scale,'unique calibration stations',[len(f) for f in factors])
    rows=[]
    for r in raw:
        cid=r['CYID']; b=stock[cid]; h=hourly.get(cid); d=observed[cid]
        v={k:r[k] for k in ('CYID','CYNM','CYST','clubs')}
        v.update(CYFW_stock=b['CYFW'],CYWW_stock=b['CYWW'],CYFW_candidate=int(b['CYFW']),CYWW_candidate=int(b['CYWW']))
        if not isinstance(d,str):
            v.update(sep_daily_wet_pct=f'{d[0]:.1f}',jan_daily_wet_pct=f'{d[1]:.1f}',daily_source=d[2])
        if h:
            v.update({k:h[k] for k in ('sep_kickoff_pct','jan_kickoff_pct','jan_window_pct','jan_snow_kickoff_pct')})
            v.update(CYFW_candidate=int(h['CYFW_candidate']),CYWW_candidate=int(h['CYWW_candidate']),
                     method='ERA5 hourly kickoff',hourly_source=h['source_url'])
        elif not isinstance(d,str):
            v.update(CYFW_candidate=math.floor(d[0]*scale[0]+.5),CYWW_candidate=math.floor(d[1]*scale[1]+.5),
                     method=d[3]+' scaled from hourly comparison',
                     review='Approximation; no direct hourly coverage for this city')
            if cid=='75':v['review'] += '; Wilmington station proxy for Dover'
            if max(abs(v[k+'_candidate']-int(v[k+'_stock'])) for k in ('CYFW','CYWW'))>=20:
                v['review'] += '; large change, verify hourly before applying'
        else:
            v.update(method='Retain stock',review=d)
        assert all(0<=v[k]<=100 for k in ('CYFW_candidate','CYWW_candidate'))
        rows.append(v)
    assert len({r['CYID'] for r in rows})==102
    assert all(r['method']!='Retain stock' for r in rows if r['clubs'])
    p=HERE/'city-weather-recommendations.csv';t=p.with_suffix('.tmp')
    cols='CYID CYNM CYST clubs CYFW_stock CYWW_stock CYFW_candidate CYWW_candidate method sep_kickoff_pct jan_kickoff_pct jan_window_pct jan_snow_kickoff_pct sep_daily_wet_pct jan_daily_wet_pct hourly_source daily_source review'.split()
    with t.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,cols,lineterminator='\n');w.writeheader();w.writerows(rows)
    t.replace(p)
    from collections import Counter
    print('RESULT',dict(Counter(r['method'] for r in rows)))
    for r in rows:
        if r['clubs'] in ('ARI','BUF','GB','SEA','TB'):print(r)
if __name__=='__main__':main()
