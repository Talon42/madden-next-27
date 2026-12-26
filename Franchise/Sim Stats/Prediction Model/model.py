"""First-stage conditional season predictor. No native game or progression writes."""
import argparse,json,collections as C
from pathlib import Path
import numpy as np
from extract import extract,opening,load,OUT,MILES,RUNS
MILE=[m[0] for m in MILES]
# Ratios in percentage points, except yards/attempt, counts or plays/game.
METRICS=['plays','pass_share','cmp','ypa','ypc','ppg','int','sack','third','fourth','fourth_try','fg','puntgross','puntnet','te_share','third_attempts','fg_attempts','punt_attempts']+MILE
REPORT=['plays','pass_plays','rush','pass_share','cmp','ypa','ypc','ppg','int','sack','third','fourth','fourth_try','fg','puntgross','puntnet','te_share']+MILE
AUDIT={'plays':[60.51,64.25],'pass_plays':[34.33,36.45],'rush':[26.17,27.79],'pass_share':[54.73,58.73],'cmp':[62.58,66.58],'ypa':[6.84,7.26],'ypc':[4.23,4.49],'ppg':[21.27,23.51],'int':[2.03,2.48],'sack':[6.56,7.25],'third':[37.33,41.33],'fourth':[50.62,56.62],'fourth_try':[1.32,1.62],'fg':[82.15,88.15],'puntgross':[44.93,49.65],'puntnet':[39.57,43.73],'qb4k':[5.81,9.69],'qb30':[2.75,5.75],'rb1k':[11.25,18.75],'wr100':[5.81,9.69],'wr1k':[16.5,27.5],'wr1500':[1,4],'te1k':[0,3],'tackles100':[31.5,52.5],'sack10':[14.44,24.06],'int5':[6,10],'pd15':[7.31,12.19]}
# Mechanistic grouping: only opening offense, defense matchup, coach, and pre-existing injuries.
FAMILIES={
 'pace':('COTR','COTA','COFF','qb_','hb_','ol_','opp_dl_','opp_db_','durability','injured'),
 'pass':('COTR','COTA','COFF','qb_','wr_','te_','ol_','opp_dl_','opp_lb_','opp_db_','durability','injured'),
 'rush':('COTR','COTA','CRBT','COFF','hb_','qb_SPD','qb_PSPD','ol_','opp_dl_','opp_lb_','opp_db_','durability','injured'),
 'def':('CDEF','CDTR','CDTA','dl_','lb_','db_','opp_qb_','opp_wr_','opp_hb_','opp_ol_','opp_COTR','opp_COTA','durability','injured'),
 'kick':('COTA','k_','p_','qb_','ol_','opp_dl_','opp_db_','durability','injured')}
FAM={'plays':'pace','pass_share':'pass','cmp':'pass','ypa':'pass','ypc':'rush','ppg':'pass','int':'pass','sack':'pass','third':'pass','fourth':'pass','fourth_try':'pass','fg':'kick','puntgross':'kick','puntnet':'kick','te_share':'pass','third_attempts':'pace','fg_attempts':'kick','punt_attempts':'kick','qb4k':'pass','qb30':'pass','rb1k':'rush','wr100':'pass','wr1k':'pass','wr1500':'pass','te1k':'pass','tackles100':'def','sack10':'def','int5':'def','pd15':'def'}
def cols(keys,metric):
 prefixes=FAMILIES[FAM[metric]]
 return [j for j,k in enumerate(keys) if any(k.startswith(p) or (k.startswith('league_') and k[7:].startswith(p)) for p in prefixes)]
def grouped(rows):
 g=C.defaultdict(list)
 for i,r in enumerate(rows):g[r['run'],r['season']].append(i)
 assert all(len(v)==32 for v in g.values())
 return list(g),np.array(list(g.values()))
def arrays(rows):
 keys=list(rows[0]['x']);return keys,np.array([[r['x'][k] for k in keys] for r in rows]),np.array([[r['y'][k] for k in METRICS] for r in rows])
def ridge(x,y,q,shrink=.08):
 # Scale from training only; drop constant x columns.
 mu=x.mean(0);sd=x.std(0);ok=sd>1e-7
 z=(x[:,ok]-mu[ok])/sd[ok];w=(q[:,ok]-mu[ok])/sd[ok]
 center=y.mean(0);coef=np.linalg.solve(z.T@z+len(z)*shrink*np.eye(z.shape[1]),z.T@(y-center))
 return center+w@coef
def fit_predict(train,test,kind='structured',shrink=.08):
 keys,x,y=arrays(train)
 q=np.array([[r['x'][k] for k in keys] for r in test]);out=np.empty((len(test),len(METRICS)))
 for j,m in enumerate(METRICS):
  c=cols(keys,m) if kind=='structured' else list(range(len(keys)))
  out[:,j]=ridge(x[:,c],y[:,j],q[:,c],shrink)
 return bounds(out)
def bounds(out):
 # Physical support, not audit targets. Ensure ratios and native conservation.
 out=out.copy()
 for i,k in enumerate(METRICS):
  if k in ('pass_share','cmp','int','sack','third','fourth','fg','te_share'):out[:,i]=np.clip(out[:,i],0,100)
  else:out[:,i]=np.maximum(out[:,i],0)
 # Mutual exclusions and subset identities. These are not tuning targets.
 at={k:i for i,k in enumerate(METRICS)}
 out[:,at['int']]=np.minimum(out[:,at['int']],100-out[:,at['cmp']])
 out[:,at['puntnet']]=np.minimum(out[:,at['puntnet']],out[:,at['puntgross']])
 out[:,at['wr1500']]=np.minimum(out[:,at['wr1500']],out[:,at['wr1k']])
 return out
def summarize(mat):
 d={k:mat[:,j] for j,k in enumerate(METRICS)}
 pb=d['plays']*d['pass_share']/100;ra=d['plays']-pb;att=pb*(1-d['sack']/100);comp=att*d['cmp']/100
 w={'pass_share':d['plays'],'cmp':att,'ypa':att,'ypc':ra,'int':att,'sack':pb,'third':d['third_attempts'],'fourth':d['fourth_try'],'fg':d['fg_attempts'],'puntgross':d['punt_attempts'],'puntnet':d['punt_attempts'],'te_share':comp}
 o={k:float(np.average(v,weights=w[k])) if k in w and w[k].sum()>0 else float(v.sum() if k in MILE else v.mean()) for k,v in d.items()}
 o.update(pass_plays=float(pb.mean()),rush=float(ra.mean()))
 return o
def scores(train,test,pred):
 _,_,y=arrays(test); _,_,ty=arrays(train)
 tids,T=grouped(test); _,tr=grouped(train)
 baseline=np.array([[summarize(ty[ix])[k] for k in REPORT] for ix in tr]).mean(0)
 actual=np.array([[summarize(y[ix])[k] for k in REPORT] for ix in T])
 forecast=np.array([[summarize(pred[ix])[k] for k in REPORT] for ix in T])
 return tids,actual,forecast,np.broadcast_to(baseline,actual.shape)
def select(train):
 # Nested whole-archive calibration: select team ridge strength and whether to use model
 # or simple season-mean, independently for each primitive outcome. No hold-out leakage.
 candidates=[('structured',.03),('structured',.15),('all',.2)]
 runs=list(dict.fromkeys(r['run'] for r in train)); err=np.zeros((len(candidates)+1,len(METRICS)))
 if len(runs)<3:return [('structured',.15)]*len(METRICS)
 for hid in runs:
  a=[r for r in train if r['run']!=hid];b=[r for r in train if r['run']==hid];_,_,ay=arrays(a);_,_,by=arrays(b); _,groups=grouped(b)
  for k,(kind,s) in enumerate(candidates):
   p=fit_predict(a,b,kind,s)
   # Choose by team-season error rather than overly optimistic single-league seasonal noise.
   # Balanced objective: league aggregate mean error plus standardized team absolute error.
   err[k]+=np.mean(np.abs(p-by),0)*.25+np.mean(np.abs(p[groups].mean(1)-by[groups].mean(1)),0)
  bm=np.broadcast_to(ay.mean(0),by.shape)
  err[-1]+=np.mean(np.abs(bm-by),0)*.25+np.mean(np.abs(bm[groups].mean(1)-by[groups].mean(1)),0)
 return [([*candidates,('baseline',0)][k]) for k in np.argmin(err,axis=0)]
def predict(train,test,choices=None):
 if choices is None:choices=select(train)
 _,_,y=arrays(train);out=np.broadcast_to(y.mean(0),(len(test),len(METRICS))).copy()
 for kind,s in set(choices):
  if kind=='baseline':continue
  v=fit_predict(train,test,kind,s)
  ix=[j for j,c in enumerate(choices) if c==(kind,s)]
  out[:,ix]=v[:,ix]
 return bounds(out),choices
def eval_mode(rows,mode):
 ids=list(dict.fromkeys(r['run'] for r in rows));records=[];teamerr=[];teambase=[];choices_all=[]
 for h,id in enumerate(ids):
  if mode=='chronological' and h<3:continue
  learn=set(ids[:h]) if mode=='chronological' else set(ids)-{id}
  train=[r for r in rows if r['run'] in learn];test=[r for r in rows if r['run']==id]
  pred,ch=predict(train,test);choices_all.append(dict(run=id,choices=dict(zip(METRICS,ch))))
  tids,actual,forecast,base=scores(train,test,pred)
  _,_,y=arrays(test);_,_,yt=arrays(train)
  teamerr.extend(np.abs(pred-y));teambase.extend(np.abs(yt.mean(0)-y))
  records += [dict(run=k[0],season=k[1],actual=dict(zip(REPORT,a)),model=dict(zip(REPORT,p)),baseline=dict(zip(REPORT,b))) for k,a,p,b in zip(tids,actual,forecast,base)]
  print(mode,id,'held-out seasons',len(tids),'train archive count',len(learn),flush=True)
 aa=np.array([[r['actual'][k] for k in REPORT] for r in records]);pp=np.array([[r['model'][k] for k in REPORT] for r in records]);bb=np.array([[r['baseline'][k] for k in REPORT] for r in records])
 mae=np.mean(np.abs(aa-pp),0);baseline=np.mean(np.abs(aa-bb),0)
 metrics={k:dict(model_mae=float(m),baseline_mae=float(b),skill_pct=float(100*(1-m/b)) if b else None,bias=float(np.mean(pp[:,j]-aa[:,j])),p90_abs_error=float(np.percentile(np.abs(pp[:,j]-aa[:,j]),90)),audit=AUDIT.get(k)) for j,(k,m,b) in enumerate(zip(REPORT,mae,baseline))}
 team={k:dict(model_mae=float(m),baseline_mae=float(b),skill_pct=float(100*(1-m/b)) if b else None) for k,m,b in zip(METRICS,np.mean(teamerr,0),np.mean(teambase,0))}
 return dict(mode=mode,seasons=len(records),metrics=metrics,team_metrics=team,records=records,choices=choices_all)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--backtest',action='store_true');ap.add_argument('--predict',type=Path);ap.add_argument('--profile',choices=['mature'],default='mature');ap.add_argument('--coach-pass-delta',type=float,default=0.);ap.add_argument('--coach-aggression-delta',type=float,default=0.);ap.add_argument('--rb-share-delta',type=float,default=0.);args=ap.parse_args()
 rows=extract(); current=[r for r in rows if r['profile']=='mature'];assert len(current)==480*sum(z[4]=='mature' for z in RUNS)
 if args.backtest or args.predict is None:
  results={mode:eval_mode(current,mode) for mode in ('group-heldout','chronological')}
  (OUT/'Backtests.json').write_text(json.dumps(results,indent=2))
  for mode,v in results.items():
   print(mode,v['seasons'],'seasons')
   for k,r in v['metrics'].items():print(f"{k:18s} {r['model_mae']:7.3f} {r['baseline_mae']:7.3f} {r['skill_pct']:6.1f}%")
 if args.predict:
  yr,x=opening(args.predict)
  test=[dict(run='prospective',season=yr+2026,team=t,x=f) for t,f in x.items()]
  # Same exact opening roster and schedule for the control and every requested scenario.
  choices=select(current);control,_=predict(current,test,choices)
  deltas={'COTR':args.coach_pass_delta,'COTA':args.coach_aggression_delta,'CRBT':args.rb_share_delta}
  changes={}
  opp=C.defaultdict(list)
  for game in load(args.predict,{'SCHD':'GATG GHTG SEWT'})['SCHD']:
   if game['SEWT']==25:
    opp[game['GATG']].append(game['GHTG']);opp[game['GHTG']].append(game['GATG'])
  for key,delta in deltas.items():
   if not delta:continue
   low=min(r['x'][key] for r in current);high=max(r['x'][key] for r in current)
   before=np.array([row['x'][key] for row in test]);after=np.clip(before+delta,low,high)
   for t,row in enumerate(test):
    row['x'][key]=float(after[t])
    for prefix,value in [('league_',after.mean()),('opp_',after[opp[t]].mean())]:
     if prefix+key in row['x']:row['x'][prefix+key]=float(value)
   changes[key]=dict(requested=delta,actual_mean_change=float((after-before).mean()),support=[low,high],clipped=int(np.sum(before+delta!=after)))
  p,ch=predict(current,test,choices);base=summarize(control);scenario=summarize(p)
  result=dict(profile='mature',season=yr+2026,coach_sensitivity=changes,control=base,league=scenario,delta={k:scenario[k]-base[k] for k in scenario},teams=[dict(team=t,**dict(zip(METRICS,v))) for t,v in enumerate(p)],choices=dict(zip(METRICS,ch)))
  if (OUT/'Backtests.json').is_file():
   evidence=json.loads((OUT/'Backtests.json').read_text())['chronological']['metrics']
   result['historical_p90_absolute_error']={k:v['p90_abs_error'] for k,v in evidence.items()}
  (OUT/'Prediction.json').write_text(json.dumps(result,indent=2));print(json.dumps({'league':result['league'],'coach_sensitivity':changes,'delta':result['delta']},indent=2))
if __name__=='__main__':main()

