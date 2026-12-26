from extract import *
def read(name):return list(csv.DictReader(open(name+'.csv')))
rates=read('Evidence Data/rates')
def start(title,note):
 global art
 art=['<style>text{font:14px Segoe UI,sans-serif;fill:#173453} .title{font-size:24px;font-weight:bold}</style>',f'<text class="title" x="30" y="38">{title}</text>']
 label(30,67,note)
def label(x,y,t):art.append(f'<text x="{x}" y="{y}">{t}</text>')
def end(name,h):Path(name+'.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {h}"><rect width="100%" height="100%" fill="#fafbfd"/>'+''.join(art)+'</svg>',encoding='utf8')
def line(points,color):
 art.append('<polyline fill="none" stroke="'+color+'" stroke-width="2.5" points="'+' '.join(f'{x},{y}' for x,y in points)+'"/>')
blue='#13669d';red='#cc5529'
start('Stored OVR change by position  /  both careers','Blue = % gaining Reg–Post     Orange = % losing Post–RFA     Left half age 21–37 • right half years pro 0–16 • minimum 20 matches per point')
for i,pos in enumerate(POSITIONS):
 x=35+i%3*390;y=114+i//3*155
 label(x,y,pos)
 for j,(dim,low) in enumerate([('posAge',21),('posExp',0)]):
  left=x+32+j*180
  for q in [0,50,100]:line([(left,y+100-q),(left+144,y+100-q)],'#dbe3ea')
  if not j:label(x,y+22,'100')
  for v in [0,8,16]:label(left+9*v-4,y+118,v+low)
  for event,col,metric in [('Reg-Post',blue,'gain'),('Post-RFA',red,'loss')]:
   d=defaultdict(Counter)
   for r in rates:
    if r['dimension']==dim and r['event']==event:
     d[r['value']].update({k:int(r[k]) for k in ['n',metric]})
   pts=[]
   for v in range(17):
    t=d[pos+str(low+v)]
    if t['n']>=20:pts.append((left+9*v,y+100-100*t[metric]/t['n']))
    else:line(pts,col);pts=[]
   line(pts,col)
end('age',1180)
start('How often did any raw trait change?','Same-position matches including FA • blue baseline / orange wide • Post–Camp spans missing stages • 19 detailed offseasons, 39 gaps, 2 terminal Posts')
for j,run in enumerate(['base','wide']):
 for i,r in enumerate(a for a in rates if a['dimension']=='all' and a['run']==run):
  y=110+62*i+j*22
  if not j:label(30,y+10,r['event'])
  p=int(r['raw'])/int(r['n'])
  line([(215,y),(215+1550*p,y)],[blue,red][j])
  label(235+1550*p,y+4,f"{p:.2%}   {r['raw']} / {r['n']}")
end('events',680)
start('Rostered rookies  /  2027–2047 entry classes','Stored OVR • blue current mean • orange same players at entry • gray entire entry class • n = rostered at each observation, including returns')
c=read('Evidence Data/cohorts')
for j,run in enumerate(['base','wide']):
 x=70+j*575;label(x,107,run)
 for v in range(60,86,5):
  y=465-(v-60)*13;label(x-29,y,v);line([(x,y),(x+480,y)],'#dae1ea')
 for field,color in [('meanEntry','#888'),('currentStored',blue),('survivorEntry',red)]:
  pts=[]
  for i in range(9):
   rows=[r for r in c if r['position']=='All' and r['run']==run and 2027<=int(r['entry'])<=2047 and int(r['elapsed'])==i]
   w='entryN' if field=='meanEntry' else 'remaining'
   n=sum(int(r[w]) for r in rows)
   v=sum(int(r[w])*float(r[field]) for r in rows)/n
   pts.append((x+i*60,465-(v-60)*13))
   if color==blue:label(x+i*60-6,490,i);label(x+i*60-12,514,n)
  line(pts,color)
end('rookies',540)
start('Club ratings at regular season opening  /  share in each band','Stored POVR • target from approved active integer distribution • columns run 2026–2055 • darker blue = higher share • cells show rounded percent')
t=Counter()
for r in read('../../../Database/Research/Rosters/Distribution/ratings'):
 if (r['population'],r['kind'],r['position'])==('active','integer','ALL'):t[int(r['Overall'])//5]+=int(r['target'])
for j,run in enumerate(['base','wide']):
 y=115+j*405;label(25,y,run);label(115,y,'Goal')
 for i in range(11):
  b=i+9;label(25,y+27+i*31,'0–49' if not i else f'{5*b}–{5*b+4}')
 for k,r in enumerate([None]+[r for r in read('Evidence Data/distribution') if r['pool']=='club' and r['metric']=='POVR' and r['position']=='All' and r['run']==run]):
  x=115+34*k
  if k:label(x,y,r['year'][2:])
  for b in range(9,20):
   v=sum((t[z]/1759 if not r else int(r['b'+str(z*5)])/int(r['n'])) for z in (range(10) if b==9 else [b]))
   a=y+8+(b-9)*31
   art.append(f'<rect x="{x}" y="{a}" width="32" height="29" fill="#1684c0" opacity="{min(.7,v*3)}"/>')
   label(x+6,a+20,round(v*100))
end('league',900)
