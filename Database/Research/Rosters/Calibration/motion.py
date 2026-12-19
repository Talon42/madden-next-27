"""Athletic scale learning. Never receives a target Overall or technical skill."""
import numpy as np,pandas as pd,re
MOVE=['PSPD','PACC','PAGI']
FIELDS=MOVE+['PSTR','PJMP']
def reference(read):
 def attach(df,depth):
  d=read(depth).rename(columns={'DDEP':'ddep'})
  keys=['TGID','PGID','PPOS']
  q=d.groupby(keys).ddep.min().reset_index()
  df=df.merge(q,how='left',on=keys).copy()
  df['role']=np.select([df.ddep.eq(0),df.ddep.gt(0)],['first','reserve'],default='unknown')
  return df
 m=read('PLAY')
 m.PPOS=m.PPOS.replace('',0).astype(int)
 m=attach(m[(m.TGID!=1009)&(m.PPOS<21)],'modern_depth')
 o=attach(read('NFL').query('TGID!=1009'),'stock_depth')
 assert (len(o),len(m))==(1728,1932)
 return o,m
def learn(old,modern,P):
 rows=[]
 for i,p in enumerate(P):
  for f in MOVE:
   x=modern[modern.PPOS==i][f];y=old[old.PPOS==i][f]
   d=x.median()-y.median()
   span=x.quantile(.9)-x.quantile(.1)
   ratio=(y.quantile(.9)-y.quantile(.1))/max(1,span)
   n=min(len(x),len(y))
   reliability=.9*n/(n+8)
   # Limit translation for outlying historical medians and sparse specialists.
   shift=np.clip(d,-17,17)*reliability
   slope=1+.45*reliability*(np.clip(ratio,.7,1.5)-1)
   rows.append([p,f,len(x),len(y),x.median(),y.median(),d,span,ratio,shift,slope,x.quantile(.9)])
 params=pd.DataFrame(rows,columns='position field modern_n stock_n modern50 stock50 median_gap modern_span ratio shift slope modern90'.split())
 params['independent']=params['shift']
 params['shift']=.75*params['independent']+.25*params.groupby('position')['independent'].transform('mean')
 return params
def transform(x,row,strength=1):
 x=np.array(x,dtype=float)
 # Positive shifts return some upper-tail separation without an old maximum cap.
 width=max(2,row.modern_span/7)
 tail=1/(1+np.exp(-(x-row.modern90-2)/width))
 return np.clip(np.rint(x+strength*((row.slope-1)*(x-row.modern50)-row.shift+.55*max(row.shift,0)*tail)),0,99).astype(int)
def apply(orig,positions,P,params,strength=1):
 y=orig.copy()
 for i,p in enumerate(P):
  mask=positions==i
  for row in params[params.position==p].itertuples():
   assert (np.diff(transform(np.arange(100),row,strength))>=0).all()
   y.loc[mask,row.field]=transform(orig.loc[mask,row.field],row,strength)
 return y
def match(src,a,w,read):
 # Conservative identity and season checks. Preserve measurement uncertainty.
 c=pd.read_csv('inputs/combine.csv')
 def norm(s):
  return re.sub('[^a-z0-9]','',re.sub(r'\s+(jr\.?|sr\.?|ii|iii|iv|v)$','',s.lower()))
 m=w[['PGID','Name']].copy()
 m['season']=2026-src.PYRP.replace('',0).astype(int)
 m['key']=m.Name.map(norm)
 c['key']=c.player_name.map(norm)
 keys=['season','key']
 u=m.merge(c[~c.duplicated(keys,False)],on=keys,how='left',validate='m:1')
 ht=u.ht.str.split('-',expand=True).astype(float)
 good=(~m.duplicated(keys,False))&((ht[0]*12+ht[1]-a.PHGT).abs()<=2)&((u.wt-(a.PWGT+160)).abs()<=35)&(a.PWGT!=0)
 u.loc[~good,['player_name','pos','pfr_id','ht','wt','forty','cone','shuttle','vertical','bench']]=np.nan
 u['split10']=np.nan
 u['split_source']=''
 for file,columns,tag in [
   ('drills',{'year':'season','ten_yard_split':'split','height':'height','weight':'mass'},'official archive'),
   ('combine_pro_day',{'Year':'season','10-Yard Split':'split','Height (in)':'height','Weight (lbs)':'mass'},'mixed combine/pro day')]:
  d=pd.read_csv('inputs/'+file+'.csv').rename(columns=columns)
  d['key']=d.player.map(norm)
  j=m.merge(d.loc[~d.duplicated(keys,False),keys+['height','mass','split']],on=keys,how='left')
  valid=(~m.duplicated(keys,False))&((j.height-a.PHGT).abs()<=2)&((j.mass-160-a.PWGT).abs()<=35)&(a.PWGT!=0)&j.split.between(1.25,2.25)&u.split10.isna()
  u.loc[valid,'split10']=j.split[valid]
  u.loc[valid,'split_source']=tag
 for name,yr,time in [('Dallas Turner',2024,1.54),('Armand Membou',2025,1.74)]:
  ix=good&(u.Name==name)&(u.season==yr)
  assert ix.sum()==1
  u.loc[ix,'split10']=time
  u.loc[ix,'split_source']='NFL.com verified'
 return u[['PGID','season','player_name','pos','pfr_id','ht','wt','forty','cone','shuttle','vertical','bench','split10','split_source']]
