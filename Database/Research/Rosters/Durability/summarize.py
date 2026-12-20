"""Read-only roster replay and checkpoint summaries, with local diagnostic CSVs."""
from collections import defaultdict, Counter
from pathlib import Path
import csv
import gzip
import hashlib
import itertools
import math
import statistics as st
import sys
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract import HERE, PROJECT, ROOT, GROUP, WEIGHT, importance
from db_reader import directory, read_table, active_records, archive_layout
from derived import POSITIONS, importance as legacy_importance

RATINGS = ('PIMP','PSTA','PINJ','PTGH')
CLUB = lambda r: 0 <= r['TGID'] <= 32
LOCAL = HERE / 'Research Data'


def csv_rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def out(path, rows):
    rows = list(rows)
    if not rows:
        raise ValueError(f'Empty {path}')
    with path.open('w', encoding='utf8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def numeric(row):
    return {k: (int(v) if v.lstrip('-').isdigit() else None if v == '' else v) for k,v in row.items()}


def gate(inj, sta):
    """Conditional pass fraction of the sim's second draw (VA 40475D)."""
    i, s = 255*inj//99, 255*sta//99
    return (256 - (3*i+s)//6) / 256


def metrics(values):
    v = np.asarray(values)
    return dict(n=len(v), mean=round(float(v.mean()),5), sd=round(float(v.std()),5),
                min=int(v.min()), p10=float(np.quantile(v,.1)), median=float(np.median(v)),
                p90=float(np.quantile(v,.9)), max=int(v.max()), n90=int(sum(v>=90)))


def roster_archive(path):
    b = path.read_bytes(); _,start,length = archive_layout(b)[1][5]; db=b[start:start+length]
    def rows(k, fields):
        _,s,e=next(x for x in directory(db)[1] if x[0]==k)
        return list(active_records(db,read_table(db,s,e),fields,k))
    fields='PGID POID PFNA PLNA TGID PPOS POVR PIMP PSTA PINJ PTGH PAGE PYRP'.split()
    p=[x for x in rows('PLAY',fields) if x['TGID'] in set(range(1,33))|{1009}]
    d={(r['TGID'],r['PGID'],r['PPOS']):r['ddep'] for r in sorted(rows('DCHT',['TGID','PGID','PPOS','ddep']),key=lambda r:-r['ddep'])}
    for r in p: r['depth']=d.get((r['TGID'],r['PGID'],r['PPOS']))
    return p, hashlib.sha256(b).hexdigest()


def roster():
    stock, sh = roster_archive(PROJECT/'Borderless Window/Game/data0/DB_TEMPLATES.dat')
    current, ch = roster_archive(ROOT/'MaddenNext27/data0/DB_TEMPLATES.dat')
    assert len(stock)==2009 and len(current)==2381
    modern={int(r['PGID']):numeric(r) for r in csv_rows(HERE.parent/'Calibration/Refined/players.csv')}
    modern_imp={int(r['PGID']):int(r['source_PIMP']) for r in csv_rows(HERE.parent/'Calibration/importance_reference.csv')}
    assert set(modern)=={r['PGID'] for r in current}
    distributions=[]; dry=[]; accuracy=[]; stock_replay=[]; alternatives=[]
    for label,rows in [('stock',stock),('current',current)]:
        teams=defaultdict(list)
        for r in rows: teams[r['TGID']].append(r)
        pred={k:v for team in teams.values() for k,v in importance(team).items()}
        for r in rows:
            r['native']=pred[r['PGID']]
            r['population']='club' if CLUB(r) else 'FA'
            if label=='stock':
                depth=r['depth']
                stock_replay.append({**r,'legacy_if_depth_known':legacy_importance(r['PPOS'],r['POVR'],depth) if depth is not None else None,
                                     'error':r['native']-r['PIMP']})
        for pop in ('club','FA','all'):
            cohort=[r for r in rows if pop=='all' or r['population']==pop]
            err=[r['native']-r['PIMP'] for r in cohort]
            accuracy.append(dict(snapshot=label,population=pop,n=len(err),exact=sum(e==0 for e in err),mae=st.mean(map(abs,err)),max_error=max(map(abs,err))))
    stock_groups={p:[r for r in stock if r['PPOS']==p and CLUB(r)] for p in range(21)}
    current_groups={p:[r for r in current if r['PPOS']==p and CLUB(r)] for p in range(21)}
    for r in current:
        m=modern[r['PGID']]; props={k:int(m['raw_'+k]) for k in RATINGS[1:]}
        assert all(props[k]==r[k] for k in props), (r['PGID'],props,r)
        props['PIMP']=r['native'] if CLUB(r) else r['PIMP']
        row={k:r[k] for k in ['PGID','POID','PFNA','PLNA','TGID','PPOS','PAGE','PYRP','POVR','depth','population']}
        row.update({'source_PIMP':modern_imp[r['PGID']],'source_PGID':m['SourcePGID'],'IMP_status':'native club' if CLUB(r) else 'hold existing FA pending evidence',
                    'native_if_FA_cursor':r['native'] if not CLUB(r) else None})
        for k in RATINGS: row.update({f'old_{k}':r[k],f'proposed_{k}':props[k],f'delta_{k}':props[k]-r[k]})
        row['gate_old']=gate(r['PINJ'],r['PSTA']); row['gate_proposed']=gate(props['PINJ'],props['PSTA']); dry.append(row)
        for k,v in props.items(): r['proposed_'+k]=v
        for k in RATINGS[1:]:
            pos=r['PPOS']; sm=st.median(x[k] for x in stock_groups[pos]); cm=st.median(x[k] for x in current_groups[pos]); x=r[k]
            shift=max(0, min(99, round(x+sm-cm)))
            soft=max(0, min(99, round(x+(sm-cm)*math.exp(-.5*((x-cm)/16)**2))))
            r['shift_'+k],r['soft_'+k]=shift,soft
    for label,rows in [('stock',stock),('current',current),('proposed',current),('median_shift_diagnostic',current),('soft_shift_diagnostic',current)]:
        for pop in ('club','FA','all'):
            for pos in [-1,*range(21)]:
                rr=[r for r in rows if (pop=='all' or r['population']==pop) and (pos==-1 or r['PPOS']==pos)]
                if not rr: continue
                prefix={'proposed':'proposed_','median_shift_diagnostic':'shift_','soft_shift_diagnostic':'soft_'}.get(label,'')
                for k in RATINGS:
                    if prefix+k not in rr[0]: continue
                    distributions.append(dict(snapshot=label,population=pop,position='All' if pos==-1 else POSITIONS[pos],rating=k,**metrics([r[prefix+k] for r in rr])))
                alternatives.append(dict(snapshot=label,population=pop,position='All' if pos==-1 else POSITIONS[pos],n=len(rr),mean_second_gate=st.mean(gate(r[prefix+'PINJ'],r[prefix+'PSTA']) for r in rr)))
    out(HERE/'distribution.csv',distributions); out(HERE/'importance_validation.csv',accuracy); out(HERE/'gate_comparison.csv',alternatives)
    out(LOCAL/'stock_replay.csv',stock_replay); out(LOCAL/'conversion_dry_run.csv',dry)
    print('archive hashes',sh,ch); print('importance',accuracy); print('club gate',[r for r in alternatives if r['population']=='club' and r['position']=='All'])
    print('biggest',sorted(dry,key=lambda r:abs(r['delta_PIMP']),reverse=True)[:5])


def identity(r):
    return tuple(r[k] for k in ('PGID','POID','PFNA','PLNA','PHGT','PCOL'))


def phase(r):
    return r['checkpoint'][:-4]


def compatible(a,b,annual=False):
    return (a is not None and b is not None and identity(a)==identity(b) and
            b['PYRP']-a['PYRP']==int(annual) and b['PAGE']-a['PAGE']==int(annual))


def transition(a,b):
    return dict(matched=1, team_change=int(a['TGID']!=b['TGID']), status_change=int((a['TGID']<32)!=(b['TGID']<32)),
                position_change=int(a['PPOS']!=b['PPOS']), ovr_change=int(a['POVR']!=b['POVR']),
                depth_change=int(a['depth']!=b['depth']) if a['depth'] is not None and b['depth'] is not None else None,
                salary_change=int(a['PCSA']!=b['PCSA']), contract_change=int(a['PCON']!=b['PCON'] or a['PCYL']!=b['PCYL']),
                morale_change=int(a['PMOR']!=b['PMOR']), **{k+'_delta':b[k]-a[k] for k in RATINGS})


def analyze():
    aggregates=[]; transitions=[]; season_pairs=[]; rates=[]
    with gzip.open(LOCAL/'checkpoints.csv.gz','rt',encoding='utf8',newline='') as f:
        stream=csv.DictReader(f)
        for run,run_rows in itertools.groupby(stream,key=lambda r:r['run']):
            cache={}
            for checkpoint, cp_rows in itertools.groupby(run_rows, key=lambda r:r['checkpoint']):
                rr=[numeric(r) for r in cp_rows]
                for population,pool in [('club',[r for r in rr if r['TGID']<32]),('FA',[r for r in rr if r['TGID']==1009])]:
                    if not pool: continue
                    for p in [-1,*range(21)]:
                        q=[r for r in pool if p==-1 or r['PPOS']==p]
                        if not q: continue
                        errors=[r['calculated_PIMP']-r['PIMP'] for r in q if r['calculated_PIMP'] is not None]
                        aggregates.append(dict(run=run,checkpoint=checkpoint,position=p,population=population,n=len(q),
                            **{k+'_mean':st.mean(r[k] for r in q) for k in RATINGS},
                            exact=sum(e==0 for e in errors),mae=st.mean(map(abs,errors)) if errors else None,
                            injury_rows=sum(r['injury_rows']>0 for r in q),gate=st.mean(gate(r['PINJ'],r['PSTA']) for r in q)))
                # Retired archival rows retained in raw CSV. Only eligible active populations and retirements
                # from the preceding stage are relevant to matching.
                if checkpoint[:-4] in ('Pre','Reg','Post','Camp'):
                    cache[checkpoint]={identity(r):r for r in rr if r['TGID'] in set(range(32))|{1009,1010,1011} or (r['TGID']==1014 and checkpoint.startswith('Camp'))}
            opening=set(cache['Reg2026'])
            for year in range(2026,2056):
                for a_stage,b_stage,annual in [('Pre','Reg',False),('Reg','Post',False),('Post','Camp',True),('Camp','Pre',False)]:
                    akey=f'{a_stage}{year}'; bkey=f'{b_stage}{year+int(annual)}'
                    if akey not in cache or bkey not in cache: continue
                    totals=Counter(); b_rows=cache[bkey]
                    for ident,a in cache[akey].items():
                        if a['TGID'] not in set(range(32))|{1009}: continue
                        b=b_rows.get(ident); totals['open']+=1
                        if b is None: totals['missing']+=1; continue
                        if b['TGID']==1014: totals['retired']+=1
                        if not compatible(a,b,annual): totals['age_or_experience_mismatch']+=1; continue
                        tr=transition(a,b); totals['matched']+=1
                        for k in ('team_change','status_change','position_change','ovr_change','depth_change','salary_change','contract_change','morale_change'):
                            if tr[k] is not None: totals[k]+=tr[k]
                        for k in RATINGS:
                            totals[k+'_changed']+=int(tr[k+'_delta']!=0); totals[k+'_sum_delta']+=tr[k+'_delta']
                        if all(tr[x]==0 for x in ('team_change','position_change','ovr_change')) and tr['depth_change']==1:
                            totals['depth_only_ovr_team_position_fixed']+=1; totals['depth_only_IMP_changed']+=int(tr['PIMP_delta']!=0)
                        if a_stage=='Reg' and a['TGID']<32:
                            item={**{k:a[k] for k in ('run','checkpoint','PGID','POID','PFNA','PLNA','PHGT','PCOL','PAGE','PYRP','PCPH','PPOS','TGID','POVR','PIMP','PSTA','PINJ','PTGH','PMOR','PCSA','PCON','PCYL','PAWR','PSPD','PSTR','PACC','PAGI','depth','injury_rows','INJL','INIR','INJT')},
                                  'opening_identity':int(ident in opening),'post_TGID':b['TGID'],'post_PPOS':b['PPOS'],'post_depth':b['depth'],'post_injury_rows':b['injury_rows'],'post_INJL':b['INJL'],'post_INIR':b['INIR'],'post_INJT':b['INJT'],
                                  'post_sgmp':b['sgmp'],'post_sgms':b['sgms'],'post_sgdp':b['sgdp'],'post_saat':b['saat'],'post_scca':b['scca'],'post_sdtl':b['sdtl'],
                                  'post_PCSA':b['PCSA'],'post_PCON':b['PCON'],'post_PCYL':b['PCYL'],'gate':gate(a['PINJ'],a['PSTA']),**tr}
                            season_pairs.append(item)
                    keys=['open','matched','missing','retired','age_or_experience_mismatch','team_change','status_change','position_change','ovr_change','depth_change','salary_change','contract_change','morale_change','depth_only_ovr_team_position_fixed','depth_only_IMP_changed']+[k+s for k in RATINGS for s in ('_changed','_sum_delta')]
                    transitions.append(dict(run=run,from_checkpoint=akey,to_checkpoint=bkey,**{k:totals[k] for k in keys}))
            del cache
            print('completed',run,flush=True)
    out(HERE/'checkpoint_summary.csv',aggregates); out(HERE/'transitions.csv',transitions); out(LOCAL/'player_seasons.csv',season_pairs)
    # Conditional endpoint prevalence; no inference of injury-free season from absent record.
    # Use fixed position/year effects by demeaning within each run/season/position and include
    # opening covariates only. Additional starter and >=1-game subsets test opportunity selection.
    model=[]
    for run in sorted({r['run'] for r in season_pairs}):
        for subset in ('all_matched','healthy_open','healthy_first','healthy_games_observed'):
            pool=[r for r in season_pairs if r['run']==run and r['TGID']==r['post_TGID'] and r['PPOS']==r['post_PPOS'] and
                  (subset=='all_matched' or not r['injury_rows']) and (subset!='healthy_first' or r['depth']==0) and
                  (subset!='healthy_games_observed' or (r['post_sgmp'] is not None and r['post_sgmp']>0))]
            for pos in [-1,*range(21)]:
                pp=[r for r in pool if pos==-1 or r['PPOS']==pos]
                for field in ('PINJ','PSTA','PTGH','PIMP'):
                    for lo,hi in [(0,59),(60,69),(70,79),(80,89),(90,99),(100,127)]:
                        q=[r for r in pp if lo<=r[field]<=hi]
                        if not q:continue
                        injured=[r for r in q if r['post_injury_rows']>0]; games=[r['post_sgmp'] for r in q if r['post_sgmp'] is not None]
                        durations=[r['post_INJL'] for r in injured if r['post_INJL'] is not None and 24<=r['post_INJL']<=253]
                        rates.append(dict(run=run,subset=subset,position=pos,rating=field,lo=lo,hi=hi,n=len(q),injury_at_post=len(injured),prevalence=len(injured)/len(q),ordinary_long_n=len(durations),mean_remaining_code=st.mean(durations) if durations else None,games_observed=len(games),mean_games=st.mean(games) if games else None))
            for pos in [-1,*range(21)]:
                pp=[r for r in pool if (pos==-1 or r['PPOS']==pos) and r['depth'] is not None]
                for outcome in ('post_injury','post_sgmp','PSTA_delta','PINJ_delta','PIMP_delta'):
                    q=[r for r in pp if outcome!='post_sgmp' or r[outcome] is not None]
                    if len(q)<100: continue
                    predictors=['PINJ','PSTA','PTGH','PIMP','POVR','PAGE','PYRP','depth','PAWR','PSPD','PSTR','PACC','PAGI','injury_rows']
                    a=np.asarray([[float(r['post_injury_rows']>0) if outcome=='post_injury' else r[outcome],*[r[k] for k in predictors]] for r in q],float)
                    ix=defaultdict(list)
                    for i,r in enumerate(q): ix[(r['checkpoint'],r['PPOS'],r['TGID'])].append(i)
                    for idx in ix.values(): a[idx]-=a[idx].mean(axis=0)
                    x=a[:,1:]; y=a[:,0]; sd=np.std(x,axis=0); valid=sd>1e-10
                    coef=np.zeros(len(predictors)); coef[valid]=np.linalg.lstsq(x[:,valid],y,rcond=None)[0]
                    rr=y-x@coef; denom=float(y@y); r2=1-float(rr@rr)/denom if denom else None
                    for j,k in enumerate(predictors):
                        model.append(dict(run=run,subset=subset,position=pos,outcome=outcome,predictor=k,n=len(q),cells=len(ix),coefficient_per_point=coef[j] if valid[j] else None,r2=r2))
    out(HERE/'injury_bins.csv',rates); out(HERE/'association_models.csv',model)
    print('player seasons',len(season_pairs))


if __name__=='__main__':
    if 'roster' in sys.argv: roster()
    if 'career' in sys.argv: analyze()
