"""Estimate CITY.CYTV from de-seasonalized football kickoff temperatures."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,date,timedelta,timezone
import csv,json,math,statistics
from urllib.parse import urlencode
from city_hourly_precipitation import HERE,API,START,END,download,loc
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

PILOTS=('7','22','27','58')
HOURS=(13,16,20)
WANTED={9,10,11,12,1}

def local_east(epoch):
    utc=datetime.fromtimestamp(epoch,timezone.utc)
    # Explicit historical fallback where Windows Python has no IANA data.
    y=utc.year
    def nth_sunday(m,n):
        d=date(y,m,1);return d+timedelta(days=(6-d.weekday())%7+7*(n-1))
    if y<=2006:
        start=nth_sunday(4,1)
        last=date(y,10,31)
        stop=last-timedelta(days=(last.weekday()-6)%7)
    else:
        start=nth_sunday(3,2);stop=nth_sunday(11,1)
    dst=datetime.combine(start,datetime.min.time(),timezone.utc)+timedelta(hours=7) <= utc < datetime.combine(stop,datetime.min.time(),timezone.utc)+timedelta(hours=6)
    return utc-timedelta(hours=4 if dst else 5)

def samples(lat,lon):
    url=API+'?'+urlencode(dict(latitude=lat,longitude=lon,start_date=START,end_date=END,
        hourly='temperature_2m', models='era5', temperature_unit='fahrenheit',timezone='GMT',timeformat='unixtime'))
    d=json.loads(download(url)); h=d['hourly']
    assert d['hourly_units']['temperature_2m']=='°F'
    assert len(h['temperature_2m'])==len(h['time'])>=131490
    try:
        zone=ZoneInfo('America/New_York')
        convert=lambda t:datetime.fromtimestamp(t,timezone.utc).astimezone(zone)
    except ZoneInfoNotFoundError:
        convert=local_east
    out=[]
    for t,v in zip(h['time'],h['temperature_2m']):
        if v is None:continue
        z=convert(t)
        if not 2006<=z.year<=2020 or z.hour not in HOURS or z.month not in WANTED or z.weekday()!=6:continue
        day=(date(2001 if z.month==1 else 2000,z.month,z.day)-date(2000,9,1)).days
        out.append((z.year,day,z.hour,v))
    assert 950<=len(out)<=1030 and len({a[0] for a in out})==15
    residual=[]
    for yr,day,hour,value in out:
        normal=[v for y,n,h,v in out if y!=yr and h==hour and abs(n-day)<=14]
        assert len(normal)>=18
        residual.append(value-statistics.mean(normal))
    s=statistics.stdev(residual)
    q=statistics.quantiles(residual,n=10,method='inclusive')
    return dict(sample_count=len(out),residual_sd=round(s,2),p10=round(q[0],2),p90=round(q[8],2),
                early_sd=round(statistics.stdev(v for x,v in zip(out,residual) if x[1]<60),2),
                late_sd=round(statistics.stdev(v for x,v in zip(out,residual) if x[1]>=90),2),
                era5_source=url, grid_lat=d['latitude'],grid_lon=d['longitude'])

def sd(c):
    h=c//2
    return math.sqrt(h*(h+2)/6)

def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def main():
    base={r['CYID']:r for r in read(HERE.parents[1]/'TEMPLATES.CITY.csv')}
    source={r['CYID']:r for r in read(HERE/'city-temperatures-2006-2020.csv')}
    keys={}
    for i in PILOTS:
        r=source[i]
        assert r['CYNM']==base[i]['CYNM']
        keys[i]=tuple(round(v,3) for v in loc((r['source'],r['station_or_coordinates'],r['source_url'])))
    coords=sorted(set(keys.values()))
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=dict(zip(coords,pool.map(lambda xy:samples(*xy),coords)))
    rows=[]
    for i in PILOTS:
        r=base[i]; stat=results[keys[i]]; old=int(r['CYTV'])
        candidate=min(range(0,101,2),key=lambda n:abs(sd(n)-stat['residual_sd']))
        rows.append(dict(CYID=i,CYNM=r['CYNM'],CYTV_stock=old,stock_sd=round(sd(old),2),CYTV_match=candidate,match_sd=round(sd(candidate),2),**stat))
    assert len(rows)==4
    with (HERE/'city-temperature-variation-pilot.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    for r in rows:print(r,flush=True)
if __name__=='__main__':main()
