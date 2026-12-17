"""Build conservative active-market CYTV candidates and check late snow with fixed wet rolls."""
from concurrent.futures import ThreadPoolExecutor
import csv,random,io,math,statistics
from datetime import date
from functools import lru_cache
from urllib.parse import urlencode
from city_temperature_variation import HERE,loc,samples,sd,read,download
from replay_kickoff_weather import replay,rolls

@lru_cache(None)
def daily(station):
    url='https://www.ncei.noaa.gov/access/services/data/v1?'+urlencode(dict(dataset='daily-summaries',
        dataTypes='TMAX,TMIN',stations=station,startDate='2011-01-01',endDate='2020-12-31',
        units='standard',format='csv',includeAttributes='true'))
    raw=[]
    for r in csv.DictReader(io.StringIO(download(url).decode('utf-8-sig'))):
        d=date.fromisoformat(r['DATE'])
        if d.month not in (9,10,11,12,1) or d.weekday()!=6: continue
        if not r['TMAX'] or not r['TMIN']:continue
        if any(len(r[k+'_ATTRIBUTES'].split(','))<2 or r[k+'_ATTRIBUTES'].split(',')[1] for k in ('TMAX','TMIN')):continue
        v=(float(r['TMAX'])+float(r['TMIN']))/2
        t=(date(2001 if d.month==1 else 2000,d.month,d.day)-date(2000,9,1)).days
        raw.append((d.year,t,v))
    assert len(raw)>=190,len(raw)
    res=[]
    for y,t,v in raw:
        match=[w for y2,t2,w in raw if y2!=y and abs(t2-t)<=14]
        if len(match)>=14:res.append(v-statistics.mean(match))
    assert len(res)>=185
    return dict(residual_sd=round(statistics.stdev(res),2),sample_count=len(res),source_url=url,
                method='NOAA daily midpoint proxy, 2011-2020')
def main():
    cities={r['CYID']:r for r in read(HERE.parents[1]/'TEMPLATES.CITY.csv')}
    temps={r['CYID']:r for r in read(HERE/'city-temperatures-2006-2020.csv')}
    wet=read(HERE/'city-precipitation-rank.csv')
    pilot={r['CYID']:r for r in read(HERE/'city-temperature-variation-pilot.csv')}
    assert len(wet)==31 and sum(len(r['clubs'].split('/')) for r in wet)==32
    def err(r,e):return dict(residual_sd='',sample_count=0,source_url='',method='Retain stock: '+str(e))
    # Primary estimates use hourly values. Stop sending more hourly requests
    # once the provider reports a quota limit; use the NOAA proxy independently.
    import threading
    rate=threading.Event()
    def fetch(r):
        cid=r['CYID']
        if cid in pilot:
            p=pilot[cid]
            return dict(residual_sd=float(p['residual_sd']),sample_count=int(p['sample_count']),source_url=p['era5_source'],method='ERA5 hourly kickoff, 2006-2020')
        if not rate.is_set():
            try:
                t=temps[cid]
                xy=tuple(round(v,3) for v in loc((t['source'],t['station_or_coordinates'],t['source_url'])))
                q=samples(*xy)
                return dict(residual_sd=q['residual_sd'],sample_count=q['sample_count'],source_url=q['era5_source'],method='ERA5 hourly kickoff, 2006-2020')
            except (OSError,ValueError,KeyError,AssertionError) as e:
                if getattr(e,'code',0)==429:rate.set()
        try:return daily(r['station'])
        except (OSError,ValueError,KeyError,AssertionError) as e:return err(r,e)
    with ThreadPoolExecutor(max_workers=5) as pool:
        evidence=[]
        for r,val in zip(wet,pool.map(fetch,wet)):
            evidence.append(val);print(r['clubs'],val['residual_sd'],val['method'],flush=True)
    rng=random.Random(2026)
    fixtures=[(.75+.25*rng.random(),rolls(rng)) for _ in range(30000)]
    plans=[]
    for r,e in zip(wet,evidence):
        cid=r['CYID'];c=cities[cid];old=int(c['CYTV']); clim=e['residual_sd']
        # Widen the existing roll by about 30% of the measured SD gap, never
        # more than four degrees of half-range. Preserve stock zeroes.
        h=old//2
        if not clim or not h: target=h
        else: target=min(range(h,h+5),key=lambda k:abs(sd(2*k)-(sd(old)+.30*max(0.,clim-sd(old)))))
        candidate=old if target==h else 2*target+(old%2)
        def measure(k):
            ff,ww,ss,jj=[int(c[a]) for a in ('CYFW','CYWW','CYAS','CYAJ')]
            wet=snow=0
            for phase,rr in fixtures:
                a=replay(ff,ww,ss,jj,k,phase,rr,gate_scale=.85)
                wet+=a['forecast']!='Fair';snow+=a['forecast']=='Snow'
            return 100*wet/len(fixtures),100*snow/len(fixtures)
        a,b=measure(old);g,j=measure(candidate)
        while abs(j-b)>1.5 and candidate>old:
            candidate-=2;g,j=measure(candidate)
        assert a==g and 0<=candidate-old<=8 and abs(j-b)<=1.5
        plans.append(dict(CYID=cid,CYNM=c['CYNM'],CYST=c['CYST'],clubs=r['clubs'],CYTV_before=old,
                          CYTV_proposed=candidate,CYTV_before_sd=round(sd(old),2),CYTV_proposed_sd=round(sd(candidate),2),
                          late_wet_pct=round(a,2),late_snow_before_pct=round(b,2),late_snow_proposed_pct=round(j,2),**e))
    # Both Inglewood slots represent the same venue. Preserve the original
    # relative spread in the first pass rather than making an unsupported roof change.
    path=HERE/'city-temperature-variation-league.csv'
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,list(plans[0]),lineterminator='\n');w.writeheader();w.writerows(plans)
    from collections import Counter
    print('RESULT',Counter(x['method'] for x in plans),'changed',sum(x['CYTV_before']!=x['CYTV_proposed'] for x in plans),flush=True)
    for x in plans:
        if x['clubs'] in ('SEA','BUF','ARI','GB','STL','SD','PIT'):print(x,flush=True)
    print('MAX snow delta',max((abs(x['late_snow_proposed_pct']-x['late_snow_before_pct']),x['clubs']) for x in plans),flush=True)
if __name__=='__main__':main()
