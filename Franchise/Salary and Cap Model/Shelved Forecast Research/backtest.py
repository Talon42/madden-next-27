"""Chronological one-offseason evaluation, with explicit ledger error components."""
from collections import defaultdict
from dataclasses import replace
from statistics import mean, median
from itertools import combinations
import copy

from data import club, raw_schedule, read_run, read_save
from model import Rules, Empirical, replay, synthetic, UNIT, grown

COMPONENTS=('returning','renewal','outside_veteran','rookie_udfa','unknown')
MANUAL={2028:3,2029:1,2032:2}


def captured_rules(snap,cfg):
    from franchise import original_rules
    return original_rules(snap,cfg)


def current_rules(origin,cfg,candidate,profiles):
    # Price a different archive profile at this actual year's salary level.
    # Use ratios to avoid confusing a 2026 anchor with a 2031 anchor.
    spec=copy.deepcopy(candidate); local=copy.deepcopy(cfg)
    local['starting_cap']=origin.cap
    if origin.year>2026:
        # Reset forecasts inherit contracts from that actual save. The original
        # 2026 correction belongs to a continuous opener-to-horizon experiment.
        spec.pop('opening_base_multiplier',None); spec.pop('opening_bonus_multiplier',None)
    name=spec.get('salary_profile','observed')
    snap=origin
    if name in profiles:
        target=profiles[name]; base=profiles['installed']; bands={}
        for k,row in origin.bands.items():
            bands[k]=dict(row)
            for f in ('SIDO','SBID','SMID','SMAD'):
                a,b=base.bands[k][f],target.bands[k][f]
                bands[k][f]=round(row[f]*b/a) if a else row[f]+grown(b,local['salary_growth'],origin.year-2026)
        snap=replace(origin,bands=bands,profile=name)
    if 'starting_cap' in spec:
        spec['starting_cap']=grown(spec['starting_cap'],spec.get('cap_growth',local['cap_growth']),origin.year-2026)
    local['emit_ledger']=True
    return Rules(snap,local,spec)


def captured(snap,cfg):
    rules=captured_rules(snap,cfg)
    return replay([snap],rules,rules)[0]


def phase_pair(origin):
    folder=origin.path.parent
    phases={}
    for phase,year in [('Post',origin.year),('Camp',origin.year+1)]:
        path=folder/f'{phase}{year}.fra'
        if path.exists(): phases[phase]=read_save(path)
    return phases


def observed_category(p,old,post):
    """Classify only identifiable changes at saved endpoints; no cut inference."""
    if p['PYRP']==0 and p['PCYL']==p['PCON']:
        return 'rookie_udfa'
    # Prefer Post to classify offseason events; Reg establishes earlier obligations.
    prior=post if post is not None else old
    if prior is None:
        return 'unknown'
    same_team=club(prior) and p['TGID']==prior['TGID']
    if same_team and prior['PCYL']>1 and p['PCYL']==prior['PCYL']-1 and raw_schedule(p)==raw_schedule(prior):
        # A Reg-to-Post change remains an in-season event of uncertain route.
        if old is None or not club(old) or old['TGID']!=prior['TGID'] or raw_schedule(old)!=raw_schedule(prior):
            return 'unknown'
        return 'returning'
    new=p['PCYL']==p['PCON'] and p['PCON']>0
    if new and same_team and prior['PCYL']==1 and old is not None and old['TGID']==p['TGID']:
        return 'renewal'
    if new and p['PYRP']>0 and (not club(prior) or (prior['TGID']!=p['TGID'] and prior['PCYL']==1)):
        return 'outside_veteran'
    return 'unknown'


def actual_components(origin,target,phases):
    grouped=defaultdict(lambda:defaultdict(lambda:[0,0])); post=phases.get('Post')
    for k,p in target.players.items():
        if club(p):
            category=observed_category(p,origin.players.get(k),post.players.get(k) if post else None)
            row=grouped[p['TGID']][category]
            row[0]+=1; row[1]+=p['PCSA']*UNIT
    return grouped


def unknown_events(origin,target,phases,run):
    post=phases.get('Post'); groups=defaultdict(lambda:[0,0])
    for k,p in target.players.items():
        if not club(p): continue
        old=origin.players.get(k); end=post.players.get(k) if post else None
        if observed_category(p,old,end)!='unknown': continue
        prior=end if end is not None else old
        if prior is None:
            reason='missing_prior_identity'
        elif prior['TGID']==p['TGID'] and p['PCYL']==p['PCON'] and prior['PCYL']>1:
            reason='same_team_new_term_before_expiry'
        elif prior['TGID']==p['TGID'] and p['PCYL']==prior['PCYL']-1 and raw_schedule(p)[0]==raw_schedule(prior)[0]:
            reason='continuing_term_bonus_or_midyear_change'
        elif prior['TGID']!=p['TGID'] and raw_schedule(p)==raw_schedule(prior):
            reason='changed_team_same_schedule'
        else:
            reason='other_unresolved_transition'
        item=groups[p['TGID'],reason]; item[0]+=1; item[1]+=p['PCSA']*UNIT
    return [dict(run=run,origin_season=origin.year,season=target.year,team_id=i,team=target.teams[i]['TSNA'],
                 reason=reason,players=values[0],cap_hit_usd=values[1]) for (i,reason),values in groups.items()]


def predicted_components(result):
    annual,clubs,shares,free,contracts=result
    grouped=defaultdict(lambda:defaultdict(lambda:[0,0]))
    for p in contracts:
        if p['signing_season']<p['season']:
            category='returning'
        elif p['source']=='unknown_recontract':
            category='unknown'
        elif p['experience']==0 or p['source'].startswith('rookie') or p['source']=='undrafted':
            category='rookie_udfa'
        elif p['previous_team_id']==p['team_id']:
            category='renewal'
        else:
            category='outside_veteran'
        row=grouped[p['team_id']][category]; row[0]+=1; row[1]+=p['cap_hit_usd']
    return grouped


def quantity_price(pn,pc,an,ac):
    # Symmetric split. If one side has no contracts, its price is unobservable;
    # assign the difference entirely to quantity using the observed side price.
    p=pc/pn if pn else ac/max(1,an); a=ac/an if an else pc/max(1,pn)
    quantity=(pn-an)*(p+a)/2; price=(p-a)*(pn+an)/2
    return quantity,price


def reconcile(pred,actual,actual_group,run,period,method,seed,target):
    pg=predicted_components(pred); result=[]
    pc={r['team_id']:r for r in pred[1]}; ac={r['team_id']:r for r in actual[1]}
    for team in sorted(ac):
        tracked=0
        for cat in COMPONENTS:
            pn,pay=pg[team][cat]; an,actual_pay=actual_group[team][cat]
            quantity,price=quantity_price(pn,pay,an,actual_pay)
            error=pay-actual_pay; tracked+=error
            result.append(dict(run=run,period=period,method=method,seed=seed,season=target.year,team=ac[team]['team'],team_id=team,
                component=cat,predicted_count=pn,actual_count=an,count_error=pn-an,predicted_usd=pay,actual_usd=actual_pay,
                error_usd=error,quantity_error_usd=round(quantity,2),price_error_usd=round(price,2)))
        dead=pc[team]['dead_usd']-ac[team]['dead_usd']; tracked+=dead
        result.append(dict(run=run,period=period,method=method,seed=seed,season=target.year,team=ac[team]['team'],team_id=team,component='dead_money',
            predicted_usd=pc[team]['dead_usd'],actual_usd=ac[team]['dead_usd'],error_usd=dead))
        ledger_error=(pc[team]['player_cap_usd']+pc[team]['dead_usd'])-(ac[team]['player_cap_usd']+ac[team]['dead_usd'])
        result.append(dict(run=run,period=period,method=method,seed=seed,season=target.year,team=ac[team]['team'],team_id=team,component='unmatched',
            error_usd=ledger_error-tracked,actual_cache_residual_usd=ac[team]['cache_residual_usd'],
            actual_manual_intervention=run=='latest' and team==1 and target.year-1 in MANUAL))
    return result


def team_errors(pred_rows,actual_rows,run,period,method,seed,year):
    actual={r['team_id']:r for r in actual_rows}; errors=[]
    for p in pred_rows:
        a=actual[p['team_id']]
        definite=bool(a['no_3_replacements']); possible=bool(a['no_3_replacements_possible'])
        predicted=bool(p['no_3_replacements'])
        predicted_possible=bool(p.get('no_3_replacements_possible',predicted))
        unknown=definite!=possible or predicted!=predicted_possible
        definite2=bool(a['no_2_replacements']); possible2=bool(a['no_2_replacements_possible'])
        predicted2=bool(p['no_2_replacements']); predicted_possible2=bool(p['no_2_replacements_possible'])
        errors.append(dict(run=run,period=period,method=method,seed=seed,season=year,team=a['team'],team_id=a['team_id'],
            usage_error_pp=(p['usage']-a['usage'])*100,room_error_usd=p['room_usd']-a['room_usd'],
            predicted_usage=p['usage'],actual_usage=a['usage'],predicted_room_usd=p['room_usd'],actual_room_usd=a['room_usd'],
            actual_blocked=a['blocked_slots'],actual_blocked_possible=a['blocked_slots_possible'],
            predicted_unfunded=predicted,predicted_possible_unfunded=predicted_possible,actual_unfunded=definite,
            actual_possible_unfunded=possible,eligibility_uncertain=unknown,
            false_alarm=predicted and not possible,miss=not predicted_possible and definite,
            false_alarm_2=predicted2 and not possible2,miss_2=not predicted_possible2 and definite2,
            uncertain_flags_2=definite2!=possible2 or predicted2!=predicted_possible2,
            true_positive=predicted and definite,true_negative=not predicted_possible and not possible,
            cache_residual_usd=a['cache_residual_usd'],manual_intervention=run=='latest' and a['team_id']==1 and year-1 in MANUAL))
    return errors


def baseline_rows(past,origin,cfg,average,horizon=1):
    books=[{r['team_id']:r for r in x[1]} for x in past]
    current=books[-1]; rules=captured_rules(origin,cfg); cap=round(rules.cap(horizon)*UNIT)
    floor=rules.minimum(0,horizon)*UNIT; replacement=rules.minimum(cfg['replacement_experience'],horizon)*UNIT
    output=[]
    for team,last in current.items():
        entries=[b[team] for b in books] if average else [last]
        usage=mean(r['usage'] for r in entries); room=round(cap*(1-usage))
        low=mean(r['blocked_slots'] for r in entries); high=mean(r['blocked_slots_possible'] for r in entries)
        output.append(dict(team=last['team'],team_id=team,usage=usage,room_usd=room,blocked_slots=low,blocked_slots_possible=high,
            no_3_replacements=room<low*floor+3*replacement,no_3_replacements_possible=room<high*floor+3*replacement,
            no_2_replacements=room<low*floor+2*replacement,no_2_replacements_possible=room<high*floor+2*replacement))
    return output


def summarize(errors):
    grouped=defaultdict(list)
    for r in errors: grouped[r['run'],r['period'],r['method'],r['seed']].append(r)
    output=[]
    for (run,period,method,seed),rows in grouped.items():
        annual=defaultdict(list)
        for r in rows: annual[r['season']].append(r['usage_error_pp'])
        league=[mean(v) for v in annual.values()]
        output.append(dict(run=run,period=period,method=method,seed=seed,seasons=len(annual),
            league_usage_mae_pp=mean(abs(v) for v in league),league_usage_bias_pp=mean(league),
            team_room_mae_usd=mean(abs(r['room_error_usd']) for r in rows),
            false_alarms=sum(r['false_alarm'] for r in rows),misses=sum(r['miss'] for r in rows),
            false_alarms_2=sum(r['false_alarm_2'] for r in rows),misses_2=sum(r['miss_2'] for r in rows),
            uncertain_flags_2=sum(r['uncertain_flags_2'] for r in rows),
            true_positives=sum(r['true_positive'] for r in rows),true_negatives=sum(r['true_negative'] for r in rows),
            uncertain_flags=sum(r['eligibility_uncertain'] for r in rows)))
    return output


def component_summary(rows):
    groups=defaultdict(list)
    for r in rows: groups[r['run'],r['period'],r['method'],r['component']].append(r)
    return [dict(run=k[0],period=k[1],method=k[2],component=k[3],records=len(rs),
        mean_error_usd=mean(r['error_usd'] for r in rs),mean_absolute_error_usd=mean(abs(r['error_usd']) for r in rs),
        mean_count_error=mean(r.get('count_error',0) for r in rs),
        mean_quantity_error_usd=mean(r.get('quantity_error_usd',0) for r in rs),
        mean_price_error_usd=mean(r.get('price_error_usd',0) for r in rs),
        mean_absolute_quantity_error_usd=mean(abs(r.get('quantity_error_usd',0)) for r in rs),
        mean_absolute_price_error_usd=mean(abs(r.get('price_error_usd',0)) for r in rs)) for k,rs in groups.items()]


def phase_diagnostics(origin,target,phases,run):
    rows=[]
    prior=origin
    for phase,snap in [('Reg',origin),('Post',phases.get('Post')),('Camp',phases.get('Camp')),('Reg_next',target)]:
        if snap is None: continue
        for i,t in snap.teams.items():
            members={k:p for k,p in snap.players.items() if p['TGID']==i}
            old_members={k:p for k,p in prior.players.items() if p['TGID']==i}
            current=sum(p['PCSA'] for p in members.values())*UNIT
            rows.append(dict(run=run,origin_season=origin.year,phase=phase,checkpoint_season=snap.year,team=t['TSNA'],team_id=i,
                players=len(members),added=len(members.keys()-old_members.keys()),departed=len(old_members.keys()-members.keys()),
                player_cap_usd=current,dead_usd=t['TCP0']*UNIT,next_dead_usd=t['TCP1']*UNIT,
                cache_residual_usd=t['TMSA']*UNIT-current-t['TCP0']*UNIT,
                manual_intervention=run=='latest' and i==1 and origin.year in MANUAL))
        prior=snap
    return rows


def experiment(run,ss,cfg,profiles,seeds,methods,development,outputs):
    cutoff=cfg['training_seasons']; books=[captured(s,cfg) for s in ss]
    indices=range(3,cutoff) if development else range(cutoff,len(ss))
    phase_name='development' if development else 'holdout'
    for i in indices:
        origin,target=ss[i-1],ss[i]
        phases=phase_pair(origin)
        if not development or 'before' in methods:
            outputs['phase_diagnostics'].extend(phase_diagnostics(origin,target,phases,run))
            outputs['unknown_events'].extend(unknown_events(origin,target,phases,run))
        train=ss[:i] if development else ss[:cutoff]
        actual=books[i]; actual_group=actual_components(origin,target,phases)
        if not development:
            for label,avg in [('last_observed',False),('training_average',True)]:
                # Last observed is the latest known actual; training average stays frozen at cutoff.
                prior_books=books[:cutoff] if avg else [books[i-1]]
                base=baseline_rows(prior_books,origin,cfg,avg)
                outputs['team_errors'].extend(team_errors(base,actual[1],run,phase_name,label,0,target.year))
        empirical=Empirical(train,captured_rules(train[0],cfg))
        for method,override in methods.items():
            settings=copy.deepcopy(cfg); settings['cpu'].update(override)
            for seed in seeds:
                pred=synthetic(origin,current_rules(origin,settings,{},profiles),empirical,seed,'drift',2)[1]
                outputs['team_errors'].extend(team_errors(pred[1],actual[1],run,phase_name,method,seed,target.year))
                outputs['components'].extend(reconcile(pred,actual,actual_group,run,phase_name,method,seed,target))
    return books


def compound(run,ss,books,cfg,profiles,seeds,methods,outputs):
    cutoff=cfg['training_seasons']; start=ss[cutoff-1]
    fit=Empirical(ss[:cutoff],captured_rules(ss[0],cfg))
    for i in range(cutoff,len(ss)):
        for label,avg in [('last_observed_compound',False),('training_average_compound',True)]:
            past=books[:cutoff] if avg else [books[cutoff-1]]
            pred=baseline_rows(past,start,cfg,avg,i-cutoff+1)
            outputs['team_errors'].extend(team_errors(pred,books[i][1],run,'compound',label,0,ss[i].year))
    for method,override in methods.items():
        settings=copy.deepcopy(cfg); settings['cpu'].update(override)
        for seed in seeds:
            forecast=synthetic(start,current_rules(start,settings,{},profiles),fit,seed,'drift',len(ss)-cutoff+1)
            for offset,pred in enumerate(forecast[1:],start=1):
                i=cutoff-1+offset; target=ss[i]
                label=method+'_compound'
                outputs['team_errors'].extend(team_errors(pred[1],books[i][1],run,'compound',label,seed,target.year))


def candidate_rankings(cfg,latest,profiles,seeds,methods):
    cutoff=cfg['training_seasons']; fit=Empirical(latest[:cutoff],captured_rules(latest[0],cfg))
    samples=[]
    for method,override in methods.items():
        settings=copy.deepcopy(cfg); settings['cpu'].update(override)
        for assumption in ('drift','target'):
            for name,candidate in cfg['candidates'].items():
                for seed in seeds:
                    for origin in latest[cutoff-1:-1]:
                        result=synthetic(origin,current_rules(origin,settings,candidate,profiles),fit,seed,assumption,2)[1][0]
                        samples.append(dict(method=method,assumption=assumption,candidate=name,seed=seed,
                            observed_profile=origin.profile,pricing_profile=candidate.get('salary_profile',origin.profile),
                            season=origin.year+1,usage=result['usage'],unfunded=result['no_3_replacements'],
                            min_room_usd=result['min_room_usd'],stars=result['stars']))
    groups=defaultdict(list)
    for row in samples: groups[row['method'],row['assumption'],row['candidate']].append(row)
    summary=[dict(method=k[0],assumption=k[1],candidate=k[2],mean_usage=mean(r['usage'] for r in rs),
        distance_from_target_pp=abs(mean(r['usage'] for r in rs)-.90)*100,
        mean_unfunded=mean(r['unfunded'] for r in rs),worst_room_usd=min(r['min_room_usd'] for r in rs),
        maximum_unfunded=max(r['unfunded'] for r in rs)) for k,rs in groups.items()]
    index={(r['method'],r['assumption'],r['candidate']):r for r in summary}
    flips=[]
    for a,b in combinations(cfg['candidates'],2):
        for metric in ('mean_usage','mean_unfunded','distance_from_target_pp'):
            differences={(m,s):index[m,s,a][metric]-index[m,s,b][metric] for m in methods for s in ('drift','target')}
            flips.append(dict(candidate_a=a,candidate_b=b,metric=metric,ranking_flip=min(differences.values())<0<max(differences.values()),
                **{m+'_'+s:diff for (m,s),diff in differences.items()}))
    return samples,summary,flips


def run_backtest(cfg,latest,profiles,seeds):
    outputs=defaultdict(list)
    # First measure earlier chronological development cases, prior to the held-out 2032-36 period.
    methods={'before':{'allow_early_recontract':False},'revised':{'allow_early_recontract':True}}
    experiment('latest',latest,cfg,profiles,seeds,{'before':methods['before']},True,outputs)
    diagnostic=component_summary(outputs['components'])
    for row in diagnostic:
        print('Development',row['component'],f"MAE ${row['mean_absolute_error_usd']/1e6:.1f}M",f"quantity ${row['mean_absolute_quantity_error_usd']/1e6:.1f}M",f"price ${row['mean_absolute_price_error_usd']/1e6:.1f}M",flush=True)
    experiment('latest',latest,cfg,profiles,seeds,{'revised':methods['revised']},True,outputs)
    books=experiment('latest',latest,cfg,profiles,seeds,methods,False,outputs)
    compound('latest',latest,books,cfg,profiles,seeds,methods,outputs)
    for name in ('prior','modern30','joint30'):
        stress=read_run(name,cfg['training_seasons']+5)
        books=experiment(name,stress,cfg,profiles,seeds,methods,False,outputs)
        compound(name,stress,books,cfg,profiles,seeds,methods,outputs)
        print(f'Separate stress case {name} finished',flush=True)
    outputs['scores']=summarize(outputs['team_errors'])
    outputs['component_summary']=component_summary(outputs['components'])
    grouped=defaultdict(list)
    for r in outputs['scores']: grouped[r['run'],r['period'],r['method']].append(r)
    metrics=('league_usage_mae_pp','league_usage_bias_pp','team_room_mae_usd','false_alarms','misses','false_alarms_2','misses_2','uncertain_flags')
    outputs['score_medians']=[dict(run=k[0],period=k[1],method=k[2],seeds=len(rs),
        **{f:median(r[f] for r in rs) for f in metrics}) for k,rs in grouped.items()]
    fitting=Empirical(latest[:cfg['training_seasons']],captured_rules(latest[0],cfg))
    outputs['recontract_cohorts']=[dict(position_group=k[0],ovr_band=k[1],experience_band=k[2],
        observations=len(v),changes=sum(v),pooled_observations=len(fitting.recontract_pooled[k[1]]),
        applied_probability=mean(v if len(v)>=20 else fitting.recontract_pooled[k[1]])) for k,v in sorted(fitting.recontract.items())]
    for row in outputs['scores']:
        if row['run']=='latest' and row['period']=='holdout':
            print(row['method'],row['seed'],f"usage MAE {row['league_usage_mae_pp']:.2f} pp, room MAE ${row['team_room_mae_usd']/1e6:.1f}M",flush=True)
    (outputs['candidate_predictions'],outputs['candidate_summary'],outputs['ranking_flips'])=candidate_rankings(cfg,latest,profiles,seeds,methods)
    return outputs
