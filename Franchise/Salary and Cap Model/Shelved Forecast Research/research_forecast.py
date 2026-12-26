"""Shelved offline forecast experiment. Historical reproduction only."""
import argparse
import copy
import csv
import json
from pathlib import Path
from statistics import mean, median
from collections import defaultdict
import sys

sys.path.insert(1,str(Path(__file__).resolve().parents[1]))

from data import HERE, ROOT, RUNS, read_run, run_metadata, opener_check, native_rookie_anchors, phase_reconciliation, pricing_profiles
from model import Rules, Empirical, replay, synthetic, UNIT

OUTPUT=HERE/'Model Outputs'/'Local'


def load_config(path):
    cfg=json.loads(path.read_text(encoding='utf-8-sig'))
    if not 0<=cfg['cap_growth']<=.15 or not 0<=cfg['salary_growth']<=.15 or cfg['starting_cap']<=0:
        raise ValueError('Growth is a fraction in 0..0.15; starting cap must be positive')
    if not 2<=cfg['training_seasons']<11:
        raise ValueError('training_seasons must be 2..10, leaving a complete held-out period')
    if not 1<=cfg['minimum_roster']<=cfg['maximum_roster']<=60:
        raise ValueError('Invalid roster range')
    if len(cfg['target_mean_ovr'])!=21 or len(cfg['target_elite_counts'])!=21 or len(cfg['target_position_counts'])!=21:
        raise ValueError('Target vectors must have 21 entries in native position order')
    if cfg['rookie_anchors'][0][0]!=1 or cfg['rookie_anchors'][-1][0]!=224 or any(a[0]>=b[0] for a,b in zip(cfg['rookie_anchors'],cfg['rookie_anchors'][1:])):
        raise ValueError('Rookie anchors must be increasing picks 1..224')
    return cfg


def write_csv(folder,name,rows):
    if not rows: return
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with (folder/(name+'.csv')).open('w',newline='',encoding='utf-8-sig') as file:
        writer=csv.DictWriter(file,fieldnames=fields)
        writer.writeheader(); writer.writerows(rows)


def original_rules(snap,cfg):
    # Reference fixed to the captured rule set. Candidate-independent calibration.
    base=copy.deepcopy(cfg)
    base.update(starting_cap=snap.cap,cap_growth=.06,salary_growth=.06,veteran_anchors={},apply_band_limits=False)
    base.pop('minimum_salaries',None); base.pop('offer_ceiling',None)
    base['rookie_anchors']=native_rookie_anchors()
    return Rules(snap,base,{})


def profile_differences(profiles):
    a,b=profiles['installed'],profiles['staged']
    return [dict(PDRP=g,SRRI=t,field=f,installed_usd=row[f],staged_usd=b.bands[g,t][f],
        delta_usd=b.bands[g,t][f]-row[f]) for (g,t),row in sorted(a.bands.items())
        for f in ('SIDO','SBID','SMID','SMAD') if row[f]!=b.bands[g,t][f]]


def append_result(outputs,result,mode,assumption,candidate,seed,run,pricing_profile='captured'):
    recent=[]
    for row,clubs,shares,free,ledger in result:
        tags=dict(mode=mode,roster_assumption=assumption,candidate=candidate,seed=seed,source_run=run,
                  observed_profile='observed_'+run,pricing_profile=pricing_profile)
        recent.append(row['usage'])
        row['rolling3_usage']=mean(recent[-3:]) if len(recent)>=3 else None
        row['CAP05_rolling_pass']=.85<=row['rolling3_usage']<=.95 if len(recent)>=3 else None
        row['CAP05_target_gap']=row['usage']-.9
        for name,rows in [('annual',[row]),('clubs',clubs),('shares',shares),('unsigned',free),('contracts',ledger)]:
            outputs[name].extend(tags|item for item in rows)


def fit_errors(pred,actual,start,run,mode,seed):
    errors=[]
    for p,a in zip(pred[start:],actual[start:]):
        pr,pc,*_=p; ar,ac,*_=a
        # Compare the ledger and independently record native cache divergence.
        errors.append({'run':run,'mode':mode,'seed':seed,'season':ar['season'],
          'usage_error_pp':100*(pr['usage']-ar['usage']),
          'player_cap_error_usd':pr['player_cap_usd']-ar['player_cap_usd'],
          'club_room_mae_usd':mean(abs(x['room_usd']-z['room_usd']) for x,z in zip(pc,ac)),
          'top5_share_error_pp':100*(pr['top5_share']-ar['top5_share']),
          'near_cap_error_clubs':pr['clubs_near_cap']-ar['clubs_near_cap'],
          'actual_usage':ar['usage'],'model_usage':pr['usage'],
          'actual_cache_residual_clubs':ar['cache_residual_clubs']})
    return errors


def periods(rows):
    buckets=[(1,5),(6,10),(11,15),(16,24),(25,30)]
    groups=defaultdict(list)
    for r in rows:
        for lo,hi in buckets:
            if lo<=r['year']<=hi:
                key=(r['mode'],r['roster_assumption'],r['candidate'],r['seed'],r['source_run'],lo,hi)
                groups[key].append(r)
    result=[]
    for (mode,assumption,candidate,seed,run,lo,hi),rs in groups.items():
        result.append(dict(mode=mode,roster_assumption=assumption,candidate=candidate,seed=seed,source_run=run,
            year_start=lo,year_end=hi,observed_years=len(rs),mean_usage=mean(r['usage'] for r in rs),
            peak_usage=max(r['usage'] for r in rs),worst_room_usd=min(r['min_room_usd'] for r in rs),
            maximum_near_cap=max(r['clubs_near_cap'] for r in rs),maximum_blocked=max(r['blocked_clubs'] for r in rs),
            maximum_no_3_replacements=max(r['no_3_replacements'] for r in rs),
            mean_top5=mean(r['top5_share'] for r in rs), mean_unsigned85=mean(r['unsigned85'] for r in rs),
            rolling_pass_years=sum(r['CAP05_rolling_pass'] is True for r in rs)))
    return result


def downside(rows):
    groups=defaultdict(list)
    for r in rows:
        if r['mode']=='synthetic':
            groups[r['candidate'],r['roster_assumption'],r['year_start'],r['year_end']].append(r)
    return [dict(candidate=k[0],roster_assumption=k[1],year_start=k[2],year_end=k[3],seeds=len(rs),
        typical_usage=median(r['mean_usage'] for r in rs),low_usage=min(r['mean_usage'] for r in rs),
        high_usage=max(r['mean_usage'] for r in rs),worst_club_room_usd=min(r['worst_room_usd'] for r in rs),
        worst_near_cap=max(r['maximum_near_cap'] for r in rs),worst_blocked=max(r['maximum_blocked'] for r in rs),
        worst_no_3_replacements=max(r['maximum_no_3_replacements'] for r in rs),
        median_top5=median(r['mean_top5'] for r in rs)) for k,rs in groups.items()]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['single','sweep','validate','backtest','schedule-backtest'])
    parser.add_argument('--config',type=Path,default=Path(__file__).with_name('research_config.json'))
    parser.add_argument('--candidate',default='baseline')
    parser.add_argument('--seed',type=int,default=27)
    parser.add_argument('--seeds',type=int,nargs='+')
    parser.add_argument('--mode',choices=['both','synthetic','replay'],default='both')
    parser.add_argument('--roster',choices=['both','target','drift'],default='both')
    parser.add_argument('--replay-run',choices=list(RUNS),default='latest')
    parser.add_argument('--years',type=int,default=30,choices=range(1,31),metavar='1..30')
    parser.add_argument('--output',default=None,help='Subfolder under ignored Model Outputs/Local')
    parser.add_argument('--ledger',action='store_true',help='Include player contract schedules for a single run')
    parser.add_argument('--salary-profile',choices=['observed','installed','staged'],default='observed',help='Repricing profile, independent of source save')
    parser.add_argument('--modern-rookie-overlay',action='store_true',help='Estimate modern slot scale on historical first deals; preserve observed term')
    args=parser.parse_args(); cfg=load_config(args.config)
    if args.ledger and args.command=='sweep': parser.error('--ledger is intended for single or validate')
    cfg['emit_ledger']=args.ledger
    folder=OUTPUT/(args.output or args.command)
    if folder.resolve().parent!=OUTPUT.resolve(): parser.error('output must be a single folder name')
    folder.mkdir(parents=True,exist_ok=True)
    latest=read_run('latest'); opening=latest[0]
    profiles,profile_rows=pricing_profiles(opening)
    if args.command=='schedule-backtest':
        from schedule_forecast import run_schedule_backtest
        results=run_schedule_backtest(cfg,latest,profiles,args.seeds or cfg['seeds'])
        results['salary_profiles']=profile_rows
        results['salary_profile_differences']=profile_differences(profiles)
        for name,rows in results.items(): write_csv(folder,name,rows)
        print('Output:',folder,flush=True)
        return
    if args.command=='backtest':
        from backtest import run_backtest
        results=run_backtest(cfg,latest,profiles,args.seeds or cfg['seeds'])
        results['salary_profiles']=profile_rows
        results['salary_profile_differences']=profile_differences(profiles)
        for name,rows in results.items(): write_csv(folder,name,rows)
        print('Output:',folder,flush=True)
        return
    original=original_rules(opening,cfg)
    print('Opener:',opener_check(opening),flush=True)
    empirical=Empirical(latest[:cfg['training_seasons']],original)
    actual=replay(latest,original,original)
    outputs=defaultdict(list); outputs['salary_profiles']=profile_rows; outputs['salary_profile_differences']=profile_differences(profiles); errors=[]; provenance=[]
    compare=args.command in ('sweep','validate')
    runs={args.replay_run: latest if args.replay_run=='latest' else read_run(args.replay_run)}
    if compare:
        runs={'latest':latest}|{name:read_run(name) for name in RUNS if name!='latest'}
    for name,ss in runs.items():
        provenance.append(run_metadata(name,ss))
        reference=original_rules(ss[0],cfg)
        observed=replay(ss,reference,reference)
        append_result(outputs,observed,'observed','observed','captured',0,name,ss[0].profile)
        for (group,tier),band in sorted(ss[0].bands.items()):
            outputs['veteran_anchors'].append({'run':name,'PDRP':group,'SRRI':tier,**{k:band[k] for k in ('SIDO','SBID','SMID','SMAD')}})
    names=list(cfg['candidates']) if args.command=='sweep' else [args.candidate]
    seeds=(args.seeds or cfg['seeds']) if args.command=='sweep' else [args.seed]
    assumptions=['target','drift'] if args.roster=='both' else [args.roster]
    for name in names:
        if name not in cfg['candidates']: parser.error('unknown candidate '+name)
        candidate=dict(cfg['candidates'][name])
        if args.modern_rookie_overlay: candidate['rookie_overlay']='modern'
        if args.mode in ('both','replay'):
            ss=runs[args.replay_run][:args.years]; reference=original_rules(ss[0],cfg)
            pricing=profiles.get(candidate.get('salary_profile',args.salary_profile),ss[0])
            repriced=replay(ss,Rules(pricing,cfg,candidate),reference)
            append_result(outputs,repriced,'replay','observed',name,0,args.replay_run,pricing.profile)
        if args.mode in ('both','synthetic'):
            for assumption in assumptions:
                for seed in seeds:
                    pricing=profiles.get(candidate.get('salary_profile',args.salary_profile),opening)
                    simulated=synthetic(opening,Rules(pricing,cfg,candidate),empirical,seed,assumption,args.years)
                    append_result(outputs,simulated,'synthetic',assumption,name,seed,'latest',pricing.profile)
                    if name=='baseline': errors.extend(fit_errors(simulated,actual,cfg['training_seasons'],'latest',assumption,seed))
                    print(f'{name}: {assumption}, seed {seed}, {len(simulated)} years, final utilization {simulated[-1][0]["usage"]:.1%}',flush=True)
    summaries=periods(outputs['annual']); outputs['periods']=summaries; outputs['sweep_summary']=downside(summaries)
    outputs['validation']=errors; outputs['runs']=provenance; outputs['opening_check']=[opener_check(opening)]
    groups=defaultdict(list)
    for r in errors: groups[r['mode'],r['seed']].append(r)
    outputs['validation_summary']=[dict(roster_assumption=k[0],seed=k[1],holdout_seasons=len(rs),
        usage_mae_pp=mean(abs(r['usage_error_pp']) for r in rs),usage_bias_pp=mean(r['usage_error_pp'] for r in rs),
        player_payroll_mae_usd=mean(abs(r['player_cap_error_usd']) for r in rs),
        club_room_mae_usd=mean(r['club_room_mae_usd'] for r in rs),
        top5_share_mae_pp=mean(abs(r['top5_share_error_pp']) for r in rs),
        near_cap_club_mae=mean(abs(r['near_cap_error_clubs']) for r in rs)) for k,rs in groups.items()]
    outputs['manual_interventions']=[{'run':'latest','calendar_season':y,'team':'CIN','manual_cuts':n,
        'evidence':str(ROOT/'FranchiseSim'/RUNS['latest']/'Interventions.md')} for y,n in [(2028,3),(2029,1),(2032,2)]]
    if compare:
        outputs['phase_reconciliation'],outputs['rollover_checks']=phase_reconciliation(runs)
    for name,rows in outputs.items(): write_csv(folder,name,rows)
    print('Output:',folder,flush=True)


if __name__=='__main__': main()
