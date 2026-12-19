"""Offline vector small multiples with cohort selector, no external files needed to view."""
from pathlib import Path
import math,html
import numpy as np,pandas as pd
from derived import POSITIONS
def label(x,y,s,size=13,color='#29445c',anchor='start'):
 return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{html.escape(str(s))}</text>'
def line(x,y,x2,y2,c='#dbe4ea'):
 return f'<path d="M{x} {y} L{x2} {y2}" stroke="{c}"/>'
def poly(x,y,c,width):
 pts=' '.join(f'{i:.1f},{j:.1f}' for i,j in zip(x,y))
 return f'<polyline points="{pts}" stroke="{c}" stroke-width="{width}" fill="none"/>'
def build():
 data=pd.read_csv('players.csv')
 dist=pd.read_csv('distribution.csv')
 names=['M27','Previous','Current','Proposed','Target']
 colors=['#516fa6','#c26832','#9664a4','#00826e','#182e42']
 bands=['99','95–98','90–94','85–89','80–84','75–79','70–74','65–69','60–64','<60']
 pal=['#52204e','#92295b','#c94c51','#e69140','#ecc86d','#69bda5','#2a9091','#316e93','#52587c','#c3ccd8']
 doc=['''<!doctype html><meta charset="utf-8"><title>NEXT 27 · Refined calibration</title>
<style>body{background:#edf2f5;color:#192f46;font-family:Segoe UI,Arial;margin:0 auto;max-width:1220px}nav{display:flex;align-items:center;gap:18px;padding:15px 22px;background:#132f46;color:white;position:sticky;top:0}b{margin-right:auto}select{padding:7px;font:inherit;border-radius:5px}svg{display:block;background:white;width:100%}p{padding:0 20px}section{display:none}section.on{display:block}</style><nav><b>NEXT 27 &nbsp; / &nbsp; Refined calibration</b><select id="pop" aria-label="Population"><option value="active">Clubs</option><option>FA</option></select><select id="pos" aria-label="Position">''']
 for pos in ['ALL']+POSITIONS:doc.append(f'<option>{pos}</option>')
 doc.append('</select></nav>')
 Path('charts').mkdir(exist_ok=True)
 for pop in ['active','FA']:
  for pos in ['ALL']+POSITIONS:
   a=data[data.population==pop]
   if pos!='ALL':a=a[a.position==pos]
   d=dist[(dist.population==pop)&(dist.position==pos)&(dist.kind=='integer')]
   t=np.repeat(np.arange(100),d.target)
   v=[a[k].values for k in names[:-1]]+[t]
   n=len(a);key=pop+'_'+pos
   svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 916" font-family="Segoe UI,Arial,sans-serif">','<rect width="1200" height="916" fill="white"/>']
   add=svg.append
   add(label(40,40,('Clubs' if pop=='active' else 'Free agents')+'   /   '+pos+'     ·     '+str(n)+' players',23))
   for j,(name,col) in enumerate(zip(names,colors)):
    add(label(625+112*j,39,'●  '+name,15,col))
   add(label(40,83,'Overall frequency   ·   players per integer',17))
   add(label(648,83,'Overall by percentile',17))
   lo=min(map(min,v))//5*5
   counts=[np.bincount(x,minlength=100) for x in v]
   ymax=max(map(max,counts))
   for i in range(5):
    y=309-i*49
    for x in [66,665]:add(line(x,y,x+484,y))
    add(label(58,y+4,round(i*ymax/4,1),11,anchor='end'))
    add(label(657,y+4,round(lo+(100-lo)*i/4,1),11,anchor='end'))
   start=66;step=484/(100-lo)
   for i in range(lo,100,5):add(label(start+(i-lo+.5)*step,327,i,11,anchor='middle'))
   for i in range(0,101,20):add(label(665+i*4.84,327,str(i)+'%',11,anchor='middle'))
   for i in range(lo,100):
    for j in [3,4]:
     h=counts[j][i]*196/ymax
     add(f'<rect x="{start+(i-lo+(j-3)*.47)*step:.1f}" y="{309-h:.1f}" width="{step*.45:.2f}" height="{h:.1f}" fill="{colors[j]}"><title>{names[j]} {i} · {counts[j][i]}</title></rect>')
   for j,c in enumerate(colors):
    if j<3:add(poly(start+(np.arange(100-lo)+.5)*step,309-counts[j][lo:]*(196/ymax),c,1.35))
    q=np.arange(101)
    add(poly(665+q*4.84,309-(np.percentile(v[j],q)-lo)*196/(100-lo),c,3 if j==3 else 1.4))
   for j,(x,c) in enumerate(zip(v,colors)):
    cx=130+j*235;cy=457
    add(label(cx,375,names[j],16,c,'middle'))
    current=0
    for b,count,col in zip(bands,np.histogram(x,[0,60,65,70,75,80,85,90,95,99,100])[0][::-1],pal):
     if count:
      add(f'<circle cx="{cx}" cy="{cy}" r="52" stroke-width="23" fill="none" stroke="{col}" pathLength="{n}" stroke-dasharray="{count} {n-count}" stroke-dashoffset="{-current}" transform="rotate(-90 {cx} {cy})"><title>{html.escape(b)} · {count}</title></circle>')
      current+=count
    add(label(cx,cy+6,str(sum(x>=90))+' at 90+',14,anchor='middle'))
   for i,(b,c) in enumerate(zip(bands,pal)):add(label(52+i*114,554,'● '+b,14,c))
   for j,(title,col) in enumerate([('Source OVR → proposed OVR',colors[3]),('Source rank → proposed rank gain',colors[0])]):
    left=68+594*j
    add(label(left-25,606,title,17))
    rankmax=max(a.M27_rank)
    span=max(1,math.ceil(max(abs(a.rank_change))))
    for i in range(5):
     y=825-i*47
     add(line(left,y,left+480,y))
     add(label(left-8,y+4,round((lo+(100-lo)*i/4) if not j else span*(i/2-1),1),11,anchor='end'))
     add(label(left+120*i,845,round(1+(rankmax-1)*i/4) if j else round(lo+(100-lo)*i/4),11,anchor='middle'))
    add(line(left,731 if j else 825,left+480,731 if j else 637,'#73879a'))
    for r in a.itertuples():
     xx=left+480*((r.M27_rank-1)/max(1,rankmax-1) if j else (r.M27-lo)/(100-lo))
     yy=731-94*r.rank_change/span if j else 825-188*(r.Proposed-lo)/(100-lo)
     add(f'<circle cx="{xx:.2f}" cy="{yy:.2f}" r="3.2" fill="{col}" opacity=".54"><title>{html.escape(r.Name)} · {r.M27} → {r.Proposed} · rank gain {r.rank_change:+g}</title></circle>')
   add(label(40,890,'Previous = original candidate. Proposed = refined. Current = experimental attributes recomputed. Ranks use position and population. Hover for values.',14))
   add('</svg>')
   text=''.join(svg)
   Path('charts',key+'.svg').write_text(text,encoding='utf8')
   doc.append(f'<section id="{key}" class="{"on" if key=="active_ALL" else ""}">'+text+'</section>')
 doc.append('''<script>function update(){document.querySelector('.on').classList.remove('on');document.getElementById(document.getElementById('pop').value+'_'+document.getElementById('pos').value).classList.add('on')}document.querySelectorAll('select').forEach(el=>el.onchange=update)</script>''')
 Path('Atlas.html').write_text(''.join(doc),encoding='utf8')
if __name__=='__main__':build()
