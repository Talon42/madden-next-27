"""Read-only Trial71 fixed non-QB and free-agent evidence supplement.
No native trace: missing identities are not proven cleanup or retirements.
"""
import argparse, collections as C, json, re
from pathlib import Path
from statistics import mean
import paired_lowtier_live as L
P=L.P
ORDER={'Camp':0,'Pre':1,'Reg':2,'Post':3,'BeforeMarket':4,'RFA':5,'ReSign':6,'BeforeFA':7,'AfterFA':8}
def order(label):return (int(label[-4:]),ORDER[label[:-4]])
def fa(z):return z['TGID']==1009
def pos(z):return L.G.get(z['PPOS'],str(z['PPOS'])) if isinstance(L.G,dict) else L.G[z['PPOS']]
def groups(z):
    p=pos(z)
    return ['ALL',p]+(['POSITION_PLAYERS','QB' if p=='QB' else 'NON_QB'] if z['PPOS']<19 and z['PPOS']!=2 and p!='QB' else ['POSITION_PLAYERS'] if p=='QB' else [])
def basic(rows):
    n=len(rows);o=[z['POVR'] for z in rows];a=[z['PAGE'] for z in rows]
    d={'n':n,'mean_age':mean(a) if a else None,'mean_ovr':mean(o) if o else None,'age_le25':sum(v<=25 for v in a),'age_ge30':sum(v>=30 for v in a)}
    for t in (65,75,80,85,90,95):d['ge'+str(t)]=sum(x>=t for x in o)
    for lo,hi in zip(L.BANDS[:-1],L.BANDS[1:]):d[f'band_{lo}_{hi-1}']=sum(lo<=v<hi for v in o)
    return d
def grouped(rows):
    allowed=['ALL','POSITION_PLAYERS','NON_QB']+sorted(set(L.G.values() if isinstance(L.G,dict) else L.G))
    b={g:[] for g in allowed}
    for z in rows:
        for g in groups(z):b.setdefault(g,[]).append(z)
    return {g:basic(v) for g,v in b.items()}
def fa_stock(rows):
    return grouped(z for z in rows.values() if fa(z))
def endpoint(v):
    if v is None:return 'missing_exact_identity'
    if fa(v):return 'signable_FA'
    if L.club(v):return 'club'
    if v['TGID']==1014:return 'inactive'
    return 'other_nonclub'
def effective_year(label):
    # Native annual age/service rolls before the calendar SEYR increment.
    return int(label[-4:]) + int(label[:-4] in ('BeforeMarket','RFA','ReSign','BeforeFA','AfterFA'))
def matched(before,after,start,end):
    """Exact six static fields, unique in both snapshots, plus plausible clocks.
    Do not use a weaker key. An inactive career may freeze age/service.
    """
    x=C.defaultdict(list);y=C.defaultdict(list)
    for k,z in before.items():x[k[:6]].append((k,z))
    for k,z in after.items():y[k[:6]].append((k,z))
    delta=effective_year(end)-effective_year(start)
    if delta not in (0,1):raise ValueError('Unexpected interval calendar delta')
    pairs={};reasons=C.Counter()
    for k,z in before.items():
        a,b=x[k[:6]],y.get(k[:6],[])
        if not b:reasons['no_static_identity']+=1;continue
        if len(a)!=1 or len(b)!=1:reasons['ambiguous_static_identity']+=1;continue
        kk,v=b[0];age=v['PAGE']-z['PAGE'];service=v['PYRP']-z['PYRP']
        if (age,service)!=(delta,delta) and not (delta==1 and (age,service)==(0,0) and z['TGID']==v['TGID']==1014):
            reasons['implausible_age_service']+=1;continue
        pairs[k]=kk
        reasons['matched_same_clock' if k==kk else 'matched_phase_clock_shift']+=1
    assert len(set(pairs.values()))==len(pairs)
    return pairs,dict(reasons)
def align(before,after,start,end):
    pairs,diag=matched(before,after,start,end)
    return {k:after[v] for k,v in pairs.items()},diag
def fa_flow(before,after,start,end):
    out=C.defaultdict(lambda:C.defaultdict(list))
    pairs,diagnostics=matched(before,after,start,end); reverse={v:k for k,v in pairs.items()}; later_static={k[:6] for k in after}
    for k,z in before.items():
        if not fa(z):continue
        v=after.get(pairs.get(k));category=endpoint(v)
        for g in groups(z):
            out[g]['START'].append(z);out[g][category].append(z)
            if v is None and k[:6] in later_static:out[g]['missing_but_static_identity_exists'].append(z)
    result={}
    for g,c in out.items():
        n=len(c['START'])
        d={k:basic(c[k]) for k in ('START','signable_FA','club','inactive','other_nonclub','missing_exact_identity','missing_but_static_identity_exists')}
        assert sum(d[k]['n'] for k in ('signable_FA','club','inactive','other_nonclub','missing_exact_identity'))==n
        result[g]=d
    # Composition of endpoint FA stock by where each current player was before.
    in_flow=C.defaultdict(lambda:C.defaultdict(list))
    for k,z in after.items():
        if not fa(z):continue
        old=endpoint(before.get(reverse.get(k)))
        for g in groups(z):in_flow[g][old].append(z)
    return {'identity_match_diagnostics':diagnostics,'starting_FA_outcomes_start_rating_age':result,'endpoint_FA_sources_end_rating_age':{g:{k:basic(c[k]) for k in ('signable_FA','club','inactive','other_nonclub','missing_exact_identity')} for g,c in in_flow.items()}}
def read_all(plan,path,arm):
    core={};branch=plan['arms'][arm];run=P.RUNS/branch['run'];statep=run/'state.json'
    if not statep.exists():return core,{'status':'not started','verified_checkpoints':[]}
    cfg,state=P.stable_json(run/'run.json'),P.stable_json(statep)
    P.guard_cfg(cfg,plan,path,arm,resume=True)
    meta={'status':state['step'],'cursor':state.get('cursor'),'flagged':state.get('flagged'),'pause_files':sorted(p.name for p in run.glob('pause-*.json')),'journal_sha256':P.hash_file(statep)}
    if cfg.get('paired_parity') and state['step']=='complete':
        expected={k:v for k,v in state.get('checkpoint_hashes',{}).items() if not k.startswith('BeforeMarket')}
        if state.get('verified_paired_parity')!=expected:raise ValueError('Completed arm missing parity receipts')
    folder=P.sim.archive_directory(run,cfg)
    for label,digest in state.get('checkpoint_hashes',{}).items():
        if label in core:continue
        tag=label[:-4];y=int(label[-4:])-plan['display_base']
        if tag not in ORDER or not plan['seed']['year']<=y<plan['seed']['year']+2:raise ValueError('Unknown checkpoint/year')
        save=P.regular_file(folder/(label+'.fra'));raw=P.sim.stable_read(save)
        comp=P.sim.stable_read(P.regular_file(P.full.progression_path(save)))
        if P.sim.sha(raw)!=digest or not P.full._valid_progression_ledger(comp,P.full._progression_save_hash(raw),plan['seed']['ledger_version'].encode('ascii')+b'\0'):raise ValueError('Checkpoint changed: '+label)
        ph=P.full.phase(raw);pl,year=L.players(raw)
        if year!=y:raise ValueError('Checkpoint year changed')
        if tag=='BeforeMarket' and ph['MCSA']!=14:raise ValueError('BeforeMarket stage changed')
        if tag in P.full.DETAIL_PHASES and ((ph['SEST'],ph['SEWT'],ph['SEWN'])!=(0,175,22) or ph['MCSA'] not in P.full.DETAIL_PHASES[tag][1]):raise ValueError('Detailed phase changed')
        core[label]={'players':pl,'save_sha256':digest,'ledger_sha256':P.sim.sha(comp),'stock':L.roster_summary(pl)}
    if P.hash_file(statep)!=meta['journal_sha256']:raise ValueError('Run journal changed during analysis; rerun after checkpoint stable')
    meta['verified_checkpoints']=sorted(core,key=order)
    return core,meta
def run(planfile):
    plan,path=P.load_plan(planfile);seed=P.regular_file(Path(plan['seed_path']));raw=P.sim.stable_read(seed)
    if P.sim.sha(raw)!=plan['seed']['sha256']:raise ValueError('Seed hash mismatch')
    initial,y=L.players(raw);syear=y+plan['display_base']
    if y!=plan['seed']['year']:raise ValueError('Seed year mismatch')
    cohort={k:z for k,z in initial.items() if L.eligible(z)}
    meta={};arms={}
    for arm in P.ARM_NAMES:arms[arm],meta[arm]=read_all(plan,path,arm)
    common=sorted(set(arms['parent'])&set(arms['challenger']),key=order)
    seedlabel=f'Camp{syear}'
    schedules=[seedlabel]+[f'{g}{yr}' for yr in (syear,syear+1) for g in ORDER if f'{g}{yr}' in common and f'{g}{yr}'!=seedlabel]
    endpoints={}
    for label in common:
        a,b=[arms[x][label] for x in P.ARM_NAMES]
        aligned_a,diag_a=align(initial,a['players'],seedlabel,label);aligned_b,diag_b=align(initial,b['players'],seedlabel,label)
        pa,ca=L.classify(cohort,aligned_a),L.classify(cohort,aligned_b)
        stock={x:fa_stock(v['players']) for x,v in [('parent',a),('challenger',b)]}
        endpoints[label]={'identity_match_diagnostics':{'parent':diag_a,'challenger':diag_b},'fixed_parent':L.flow_summary(cohort,pa),'fixed_challenger':L.flow_summary(cohort,ca),'fixed_paired_delta':L.delta_pair(cohort,pa,ca),'club_stock_parent':a['stock'],'club_stock_challenger':b['stock'],'FA_stock':stock,'FA_stock_delta':{g:L.number_delta(stock['parent'][g],stock['challenger'][g]) for g in stock['parent']},'save_sha256':{'parent':a['save_sha256'],'challenger':b['save_sha256']}}
    intervals={}
    for start,end in zip(schedules[:-1],schedules[1:]):
        if start==end:continue
        intervals[start+'→'+end]={arm:fa_flow(initial if start==seedlabel else arms[arm][start]['players'],arms[arm][end]['players'],start,end) for arm in P.ARM_NAMES}
    # Explicit broad offseason interval independent of available detailed checkpoints.
    post,camp=f'Post{syear}',f'Camp{syear+1}'
    if post in common and camp in common:
        intervals[post+'→'+camp]={arm:fa_flow(arms[arm][post]['players'],arms[arm][camp]['players'],post,camp) for arm in P.ARM_NAMES}
    primary=f'Reg{syear+1}'
    primary_effect=endpoints.get(primary,{}).get('fixed_paired_delta',{}).get('non_QB',{}).get('pp_challenger_minus_parent',{}).get('exact65_69')
    return {'plan':str(path),'plan_sha256':P.hash_file(path),'seed_sha256':plan['seed']['sha256'],'mode':plan['mode'],'seed_year':syear,'status':meta,'complete_pair':all(meta[x]['status']=='complete' for x in P.ARM_NAMES),'starting_cohort':L.flow_summary(cohort,L.classify(cohort,initial)),'seed_FA_stock':fa_stock(initial),'primary_checkpoint':primary,'primary_group':'non_QB','minimum_effect_pp':3.0,'primary_observed_pp':primary_effect,'primary_threshold_met':primary_effect>=3 if primary_effect is not None else None,'QB_guard':'QB not directly treated; outcomes are guard/context, not new successes.','common_checkpoints':common,'checkpoints':endpoints,'FA_intervals':intervals,
    'interpretation':'One matched initial-state native A/B (not common RNG). All fixed-cohort missing identities remain in denominators. FA interval flows are descriptive; initial FA class uses start group/rating/age; endpoint FA composition uses end group/rating/age. Missing exact identity is not proof of retirement or cleanup. Exact six static identity fields must be unique and both age/service clocks plausible for the observed stages; unmatched or ambiguous identities remain unresolved. Native annual rollover occurs at BeforeMarket before SEYR increments. The static-key exception column identifies unresolved rows, not silent matches. Post→Camp includes multiple offseason mechanisms and does not isolate native cleanup; even AfterFA→Camp cannot independently identify cleanup reason. No salary analysis, no promotion gate.'}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--plan',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    out=a.output.resolve()
    if not out.is_relative_to(P.ROOT) or out.exists() or not out.parent.exists():raise ValueError('New report path under Madden root required')
    result=run(a.plan);out.write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8')
    print('Primary',result['primary_checkpoint'],result['primary_observed_pp'],'complete',result['complete_pair'],'checkpoints',result['common_checkpoints'])
if __name__=='__main__':main()

