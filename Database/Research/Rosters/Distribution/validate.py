from pathlib import Path
import pandas as pd, numpy as np,re
from urllib.parse import unquote
from reader import P
def r(n):return pd.read_csv(n+'.csv')
def md(a):
 def line(row):return '| '+' | '.join(f'{v:.2f}' if isinstance(v,float) else str(v) for v in row)+' |'
 return '\n'.join([line(a.columns),line(['---']*len(a.columns)),*[line(row) for row in a.itertuples(index=False,name=None)]])
s=Path('Study.md').read_text(encoding='utf8')
b=r('ratings').query('population=="active" and kind=="band"')
p=b.pivot(index='position',columns='Overall',values='target').loc[P,b.Overall.unique()]
p.insert(0,'N',p.sum(axis=1))
assert p.N.sum()==1759
e=r('economy')
x=e.query('year==2026 and scenario!="elite_only"')[['curve','scenario','premium90','top99','new_market_M']].copy()
x['2055 use %']=e.query('year==2055 and scenario!="elite_only"').use_pct.values
x['2055 P90 %']=e.query('year==2055 and scenario!="elite_only"').use_p90.values
y=e.query('scenario in ["central","recalc"] and year in [2027,2055]')['curve scenario year use_pct use_p10 use_p90 median_room_M over_cap under5pct'.split()]
d=r('drift').iloc[[0,4,9,14,19,24,29]].copy()
d['90+ %']=d.elite*100/d.n;d['low']=np.floor(d.n*96/1759).astype(int);d['high']=np.ceil(d.n*136/1759).astype(int)
for k,a in dict(BANDS=b.query('position=="ALL"')['Overall stored actual actual_pct target target_pct'.split()],POSITIONS=p.reset_index(),ECON=x,PRESSURE=y,SHARES=r('shares'),DRIFT=d).items():
 s=s.replace('%%'+k+'%%',md(a))
assert '%%' not in s
for u in re.findall(r'\]\(([^)]+)\)',s):
 if not u.startswith('https'):assert Path(unquote(u)).exists(),u
for key,a in r('ratings').groupby(['population','kind','Overall']):
 for col in ['actual','target','stored','low_case','high_case']:
  assert a[col].sum()==2*a.loc[a.position=='ALL',col].iloc[0]
assert r('diagnostic').PGID.nunique()==2381
assert len(r('sustainability'))==6600
assert len(r('salary').query('Overall>=60 and scenario=="central" and curve=="installed"'))==840
assert len(r('teams_model'))==32*len(e)
assert np.allclose(r('positions').groupby(['curve','scenario','year']).staggered_M.sum(),e.set_index(['curve','scenario','year']).sort_index().staggered_M,atol=.001)
Path('Study.md').write_text(s,encoding='utf8')
print('verified',len(s))
