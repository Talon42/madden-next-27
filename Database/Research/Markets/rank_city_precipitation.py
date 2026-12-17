"""Rank active Madden cities on 2011-2020 NOAA liquid-equivalent precipitation."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from collections import defaultdict
from itertools import groupby
from urllib.parse import urlencode
import csv,io,statistics
from pathlib import Path
from city_hourly_precipitation import HERE,download
from PIL import Image,ImageDraw,ImageFont

def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def measure(r):
    station={'DEN':'USW00093067','NE':'USW00014739'}.get(r['clubs'], r['station_or_coordinates'])
    url='https://www.ncei.noaa.gov/access/services/data/v1?'+urlencode(dict(
        dataset='daily-summaries',dataTypes='PRCP',stations=station,startDate='2011-01-01',
        endDate='2020-12-31',units='standard',format='csv',includeAttributes='true'))
    d={}; labels=defaultdict(list)
    for x in csv.DictReader(io.StringIO(download(url).decode('utf-8-sig'))):
        assert x['STATION']==station and x['DATE'] not in d
        d[x['DATE']]=None
        if not x['PRCP'] or x['PRCP_ATTRIBUTES'].split(',')[1]:continue
        v=Decimal(x['PRCP'])
        if not Decimal(0)<=v<=25:continue
        d[x['DATE']]=v; labels[int(x['DATE'][:4])].append(v)
    years=[]
    for y in range(2011,2021):
        num=(date(y+1,1,1)-date(y,1,1)).days
        a=labels[y]
        if len(a)>=.98*num:years.append(sum(a)*num/len(a))
    weather=[v for k,v in d.items() if v is not None and int(k[5:7]) in (1,9,10,11,12)]
    if len(years)<10 or len(weather)<1450:
        return dict(station=station,period='insufficient station coverage',source_url=url,valid_days=sum(len(x) for x in labels.values()),years=len(years))
    return dict(station=station,period='2011-2020 NOAA daily observed',source_url=url,valid_days=sum(len(x) for x in labels.values()),years=len(years),
                inch=statistics.mean(years),wet=100*sum(v>=Decimal('.01') for v in weather)/len(weather))

def ranks(rows,key):
    eligible=sorted((r for r in rows if key in r),key=lambda r:r[key])
    for value,g in groupby(enumerate(eligible),key=lambda v:v[1][key]):
        group=list(g)
        rank=sum(i for i,_ in group)/len(group)
        for i,r in group:r[key+'_rank']=rank+1;r[key+'_roll']=round(2+24*rank/(len(eligible)-1),2)

def plot(rows,out):
    im=Image.new('RGB',(1500,1100),'#101923');d=ImageDraw.Draw(im)
    F=r'C:\Windows\Fonts\segoeui.ttf';B=r'C:\Windows\Fonts\segoeuib.ttf'
    def txt(x,y,s,n=26,fill='#eaf1f6',bold=False,anchor=None):d.text((x,y),s,font=ImageFont.truetype(B if bold else F,n),fill=fill,anchor=anchor)
    txt(66,38,'Madden weather: what the linear scale changes',43,bold=True)
    txt(69,98,'31 active city records  |  NOAA daily observations, 2011–2020',24,'#adbdcd')
    def box(x1,y1,x2,y2):d.rounded_rectangle((x1,y1,x2,y2),radius=18,fill='#172534')
    box(50,155,1450,551);box(50,573,1450,1050)
    txt(76,179,'1   The wet roll is nearly linear',30,bold=True)
    txt(76,224,'A higher threshold catches more random draws. It does not set rainfall intensity.',22,'#adbdcd')
    x0,y0,w,h=120,482,1230,192
    for n in (0,10,20,30):
        y=y0-h*n/32
        d.line((x0,y,x0+w,y),fill='#35495c',width=1)
        txt(x0-14,y,str(n)+'%',19,'#adbdcd',anchor='rm')
    for n in (0,5,10,15,20,25,30):
        x=x0+w*n/30
        txt(x,y0+12,str(n),19,'#adbdcd',anchor='mt')
    d.line((x0,y0,x0+w,y0-h*30/32),fill='#64d8d2',width=6)
    for n in (2,26):
        x=x0+w*n/30;y=y0-h*n/32
        d.ellipse((x-7,y-7,x+7,y+7),fill='#ffd285')
    txt(825,273,'Highlighted: proposed range 2–26',21,'#ffd285')
    txt(735,526,'CITY threshold  →',19,'#adbdcd',anchor='mm')
    txt(76,599,'2   Annual accumulation and wet game-season days rank cities differently',29,bold=True)
    txt(76,646,'Dots show the threshold each ranking would assign (lowest → highest).',22,'#adbdcd')
    ex=['ARI','LAC/LAR','BUF','CHI','SEA','TB','MIA','NO']
    # Show named comparison markets, combining the two Inglewood city rows.
    shown=[]
    for k in ex:
        r=next((x for x in rows if x['clubs'] in ((k,) if k!='LAC/LAR' else ('SD','LAC')) and 'inch_roll' in x),None)
        if r:shown.append((k,r))
    xpos=lambda p:390+34*(p-2)
    for i,(k,r) in enumerate(shown):
        y=694+i*37
        txt(80,y,k+'  '+r['CYNM'],22)
        xa,xb=xpos(r['inch_roll']),xpos(r['wet_roll'])
        d.line((xa,y+15,xb,y+15),fill='#64798f',width=3)
        d.ellipse((xa-7,y+8,xa+7,y+22),fill='#ffd285')
        d.rectangle((xb-6,y+9,xb+6,y+21),fill='#64d8d2')
        txt(1265,y,f"{r['inch']:.1f} in/yr",21,'#adbdcd')
    for n in (2,8,14,20,26):txt(xpos(n),980,str(n),19,'#adbdcd',anchor='mt')
    txt(1020,1015,'● Annual inches',19,'#ffd285')
    txt(1200,1015,'■ Sep–Jan wet days',19,'#64d8d2')
    im.save(out)

def main():
    t=read(HERE/'city-temperatures-2006-2020.csv')
    tune={r['CYID']:r for r in read(HERE/'city-weather-tuned.csv')}
    active=[r for r in t if r['clubs']]
    assert len(active)==31 and sum(len(r['clubs'].split('/')) for r in active)==32
    with ThreadPoolExecutor(max_workers=7) as pool:
        result=list(pool.map(measure,active))
    rows=[]
    for r,v in zip(active,result):
        x=tune[r['CYID']]
        rows.append(dict(CYID=r['CYID'],CYNM=r['CYNM'],clubs=r['clubs'],
                         CYFW_installed=int(x['CYFW_tuned']),CYWW_installed=int(x['CYWW_tuned']),**v))
    ranks(rows,'inch')
    ranks(rows,'wet')
    for r in rows:
        if 'inch_roll' not in r:continue
        # Keep a bounded seasonal lean while keeping the seasonal midpoint ranked.
        c=round(r['inch_roll']); w=round(r['wet_roll'])
        tilt=(r['CYWW_installed']-r['CYFW_installed'])/2
        for label,b in [('annual',c),('wetdays',w)]:
            a=round(min(6,b-1,32-b,max(-6,tilt))) if tilt>=0 else -round(min(6,b-1,32-b,-tilt))
            r['CYFW_'+label]=b-a;r['CYWW_'+label]=b+a
            assert (r['CYFW_'+label]+r['CYWW_'+label])/2==b
    rows.sort(key=lambda r:r.get('inch',999))
    for r in rows:print(r['clubs'],r['CYNM'],round(r.get('inch',0),2),r.get('inch_rank'),round(r.get('wet',0),2),r.get('wet_rank'),r.get('CYFW_annual'),r.get('CYWW_annual'),r['years'],flush=True)
    cols='CYID CYNM clubs station period valid_days years inch inch_rank inch_roll wet wet_rank wet_roll CYFW_installed CYWW_installed CYFW_annual CYWW_annual CYFW_wetdays CYWW_wetdays source_url'.split()
    with (HERE/'city-precipitation-rank.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,cols,lineterminator='\n');w.writeheader();w.writerows(rows)
    plot(rows,HERE/'Madden weather rank.png')
if __name__=='__main__':main()
