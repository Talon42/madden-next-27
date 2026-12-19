from calibrate import *
from motion import MOVE,FIELDS
from itertools import combinations
def report(y,states):
 def save(rows,cols,name):
  df=pd.DataFrame(rows,columns=cols.split());out(df,name);return df
 out(ath_params,'movement_coefficients')
 out(pd.DataFrame([[r.position,r.field,v,int(motion.transform(v,r))] for r in ath_params.itertuples() for v in range(100)],columns=['position','field','source','mapped']),'movement_lookup')
 measures=motion.match(src,a,w,read)
 av=estimate(ath)
 assert (orig[[f for f in BASE if f not in MOVE]]==ath[[f for f in BASE if f not in MOVE]]).all().all()
 assert ath[fixed].equals(y[fixed])
 role=modern_pool.set_index('PGID').role
 roles=src.SourcePGID.map(role).fillna('unknown')
 z=pd.concat([w.assign(population=np.where(active,'active','FA'),position=a.PPOS.map(dict(enumerate(P))),source_role=roles,
  M27=states['M27'],Direct=states['Direct'],Athletic=av,Current=states['Current'],Final=states['Proposed'],
  movement_OVR=av-states['Direct'],technical_OVR=states['Proposed']-av),
  measures.drop(columns='PGID'),orig[FIELDS].add_prefix('source_'),ath[FIELDS].add_prefix('athletic_'),
  a[FIELDS].add_prefix('current_'),(ath-orig)[FIELDS].add_prefix('change_')],axis=1)
 qrows=[];stats=[];impact=[];exc=[];check=[];links=[];drillrows=[]
 quant=[0,10,25,50,75,90,95,99,100]
 tnames='min p10 p25 median p75 p90 p95 p99 max'
 colors=['#384f69','#ba5b37','#735097','#ae8427','#008277']
 html=['''<!doctype html><meta charset="utf-8"><title>Athletic scale comparison</title>
<style>body{font:15px Segoe UI,Arial;background:#edf1f4;color:#203851;max-width:1160px;margin:auto}header{padding:14px;background:#17304a;color:white;position:sticky;top:0}select{padding:7px;width:100px}section{background:white;padding:5px 24px 24px}table{width:100%;border-collapse:collapse;text-align:right;font-variant-numeric:tabular-nums}td,th{padding:6px;border-bottom:1px solid #e0e7ec}th{color:#5b7286}td:first-child,th:first-child{text-align:left}svg{width:100%}h3{margin-top:26px}article{display:none}article.on{display:block}</style>
<header><b>NEXT 27 &nbsp; / &nbsp; Movement and physical ratings</b> &nbsp; <select onchange="document.querySelector('.on').classList.remove('on');document.getElementById(this.value).classList.add('on')">''']
 html.extend(f'<option>{p}</option>' for p in ['ALL']+P)
 html.append('</select></header><section><p>Club players · each line shows the cumulative share at or below a rating. Stock and RL5 use their own rosters. Direct, experimental and athletic use the same retained identities. Strength and jump are controls.</p>')
 for pos in ['ALL']+P:
  i=P.index(pos) if pos!='ALL' else -1
  mask=(a.PPOS==i) if pos!='ALL' else pd.Series(True,index=a.index)
  ix=active&mask
  stock=old[old.PPOS==i] if i>=0 else old
  modern=modern_pool[modern_pool.PPOS==i] if i>=0 else modern_pool
  samples={'Stock05':stock,'RL5':modern,'Direct':orig[ix].assign(role=roles[ix]),'Experimental':a.loc[ix,FIELDS].assign(role=roles[ix]),'Athletic':ath[ix].assign(role=roles[ix])}
  html.append(f'<article id="{pos}" class="{"on" if i<0 else ""}"><h2>{pos} · {ix.sum()} retained</h2>')
  for f in FIELDS:
   title=dict(PSPD='Speed',PACC='Acceleration',PAGI='Agility',PSTR='Strength',PJMP='Jump')[f]
   html.append(f'<h3>{title}</h3>')
   lines=[];body=[]
   gap=modern[f].median()-stock[f].median()
   stats.append([pos,f,gap,modern[f].mean()-stock[f].mean(),modern[f].quantile(.9)-stock[f].quantile(.9),ath[f][ix].median()-stock[f].median(),(ath[f]-orig[f])[ix].mean(),sum(ath[f][ix]>stock[f].max())])
   for j,(name,df) in enumerate(samples.items()):
    for role0 in ['all','first','reserve','unknown']:
     x=df[f] if role0=='all' else df.loc[df.role==role0,f]
     vals=np.percentile(x,quant) if len(x) else [np.nan]*9
     qrows.append([pos,f,name,role0,len(x),*vals])
     if role0!='all':continue
     body.append(f'<tr><td style="color:{colors[j]}"><b>{name}</b></td><td>{len(x)}</td>'+''.join(f'<td>{v:.1f}</td>' for v in vals)+'</tr>')
     yy=np.bincount(x,minlength=100).cumsum()/len(x)
     points=' '.join(f'{45+10*k},{166-150*b:.2f}' for k,b in enumerate(yy))
     lines.append(f'<polyline fill="none" stroke="{colors[j]}" stroke-width="{3 if j==4 else 2}" stroke-dasharray="{["none","9 3","4 3","2 3","none"][j]}" points="{points}"/>')
   html.append('<svg viewBox="0 0 1080 194">'+''.join(f'<path d="M45 {166-1.5*j}h990" stroke="#dce5ed"/><text x="0" y="{170-1.5*j}" font-size="12">{j}%</text>' for j in [0,50,100])+''.join(f'<text x="{45+10*k}" y="185" text-anchor="middle" font-size="12">{k}</text>' for k in [0,10,20,30,40,50,60,70,80,90,99])+''.join(lines)+'</svg><table><tr>'+''.join('<th>'+k+'</th>' for k in ('Sample N '+tnames).split())+'</tr>'+''.join(body)+'</table>')
  html.append('</article>')
  for name,df in samples.items():
   for f,g in combinations(MOVE,2):
    diff=df[f]-df[g]
    links.append([pos,name,f,g,df[f].rank().corr(df[g].rank()),diff.mean(),diff.std(ddof=0),diff.abs().max()])
  for pop,idx in [('active',ix),('FA',~active&mask)]:
   for name,s in {**states,'Athletic':av,'Corrected':estimate(pre)}.items():
    r=s[idx];target=targets(pos,pop)
    impact.append([pop,pos,name,len(r),r.mean(),*(sum(r>=k) for k in [80,85,90,95,99]),abs(np.sort(r)-target).mean(),(r-states['Direct'][idx]).mean()])
  for f,col in [('PSPD','forty'),('PACC','split10'),('PAGI','shuttle'),('PAGI','cone'),('PSTR','bench'),('PJMP','vertical')]:
   valid=ix&measures[col].notna()
   m=measures.loc[valid,col]*(1 if col in ['bench','vertical'] else -1)
   def rho(vals):
    return m.rank().corr(vals[valid].rank()) if len(m)>=8 and m.nunique()>1 and vals[valid].nunique()>1 else np.nan
   check.append([pos,f,col,len(m),rho(orig[f]),rho(a[f]),rho(ath[f])])
  if i<0:continue
  for f,cols in [('PSPD',['forty']),('PACC',['split10']),('PAGI',['cone','shuttle']),('PJMP',['vertical']),('PSTR',['bench'])]:
   maximum=stock[f].max()
   for j in a.index[mask&(ath[f]>maximum)]:
    support=[]
    for col in cols:
     val=measures.at[j,col];cohort=measures.loc[ix,col].dropna()
     if pd.isna(val):continue
     pct=(np.sum(cohort<val)+.5*np.sum(cohort==val))/len(cohort) if len(cohort)>=8 else np.nan
     if col in ['forty','cone','shuttle']:pct=1-pct
     support.append((col,val,pct,len(cohort)))
    pp=[k[2] for k in support if np.isfinite(k[2])]
    status=('no time or test' if not support else 'thin sample' if not pp else 'upper quartile' if np.mean(pp)>=.75 else 'review measurement')
    exc.append([z.at[j,'PGID'],z.at[j,'Name'],z.at[j,'population'],pos,f,orig.at[j,f],ath.at[j,f],maximum,ath.at[j,f]-maximum,status,' | '.join(f'{k} {v:g} (p={p:.2f}, n={n})' for k,v,p,n in support),measures.at[j,'split_source'] if f=='PACC' else '', 'retained control' if f not in MOVE else 'specialist scale gap' if pos in ['K','P'] else 'partial scale adjustment'])
 for f,g in combinations(MOVE,2):
  z[f+'_'+g+'_gap_change']=(ath[f]-ath[g])-(orig[f]-orig[g])
 z['profile_flag']=z.filter(like='_gap_change').abs().max(axis=1)>=10
 profiles=[]
 for blend in [0,.25,.4,.6]:
  ap=ath_params.copy()
  ap['shift']=(1-blend)*ap.independent+blend*ap.groupby('position').independent.transform('mean')
  az=motion.apply(orig,a.PPOS,P,ap)
  change=az[MOVE]-orig[MOVE]
  risk=(change.max(axis=1)-change.min(axis=1))>=10
  for i,pos in enumerate(P+['ALL']):
   ix=active if pos=='ALL' else active&(a.PPOS==i)
   st=old if pos=='ALL' else old[old.PPOS==i]
   vals=[]
   for f,column in [('PSPD','forty'),('PACC','split10'),('PAGI','cone'),('PAGI','shuttle')]:
    ok=ix&measures[column].notna()
    vals.append(az[f][ok].rank().corr((-measures[column][ok]).rank()) if ok.sum()>=8 and az[f][ok].nunique()>1 else np.nan)
   profiles.append([blend,pos,risk[ix].sum(),(az.PACC-az.PSPD)[ix].median(),(st.PACC-st.PSPD).median(),*vals])
 save(profiles,'blend position gap_flags median_ACC_minus_SPD stock_gap forty_rho split_rho cone_rho shuttle_rho','profile_test')
 out(z,'movement_players')
 save(qrows,'position field snapshot role n '+tnames,'movement_quantiles')
 save(stats,'position field median_gap mean_gap p90_gap final_median_gap mean_change above_stock_max','inflation')
 save(links,'position snapshot first second rho gap_mean gap_sd max_abs_gap','profiles')
 im=save(impact,'population position state n mean n80 n85 n90 n95 n99 sorted_MAE change_from_direct','impact')
 ex=save(exc,'PGID Name population position field original athletic stock_max excess evidence details split_source reason','exceptions')
 cc=save(check,'position field drill n rho_direct rho_experimental rho_athletic','measurements')
 Path('Athletics.html').write_text(''.join(html)+'</section>',encoding='utf8')
 print(im.query('position=="ALL"').round(3).to_string(index=False))
 print(cc.query('position=="ALL"').round(3))
 print(ex.query('population=="active" and field in ["PSPD","PACC","PAGI"]').groupby('evidence').size())
 print('profile flags',z[active].profile_flag.sum())
