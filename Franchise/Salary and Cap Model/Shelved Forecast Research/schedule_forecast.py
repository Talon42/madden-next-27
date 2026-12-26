"""Schedule-first commitment accounting and out-of-sample validation."""
from collections import Counter, defaultdict
from dataclasses import replace
from statistics import mean, median
import copy
import json

from data import ROOT, MODS, RUNS, club, raw_schedule, read_run, read_save
from model import UNIT, ROOM, observed_deal, player, describe, synthetic, Empirical
from backtest import (captured, captured_rules, current_rules, baseline_rows,
                      team_errors, summarize, reconcile, actual_components, phase_pair)


def commitments(origin,horizon=1):
    """Exact visible schedule slots; origin only, no guessed future transactions."""
    result={}
    for k,p in origin.players.items():
        if not club(p) or p['PCYL']<=horizon:
            continue
        deal=observed_deal(p,0,'opening')
        index=horizon-deal.start
        result[k]={'team_id':p['TGID'],'base_usd':deal.base[index]*UNIT,
                   'bonus_usd':deal.bonus[index]*UNIT,'hit_usd':deal.hit(horizon)*UNIT}
    return result


def commitment_forecast(origin,rules,horizon=1):
    """Deterministic commitments-only benchmark, plus known next-year dead money."""
    committed=commitments(origin,horizon); people={}
    for k in committed:
        p=origin.players[k]
        q=player(k,p,observed_deal(p,0,'opening'))
        q.age+=horizon; q.exp+=horizon; q.eligibility='available'; q.previous=q.team
        people[k]=q
    dead={i:t['TCP1'] for i,t in origin.teams.items()} if horizon==1 else {}
    return describe(horizon,rules,people,dead,{i:t['TSNA'] for i,t in origin.teams.items()})


def actual_route(old,new):
    """Observed endpoint categories, without claiming the specific transaction."""
    if new is None: return 'absent_identity'
    if not club(new): return 'free_agent'
    same_team=old['TGID']==new['TGID']
    same_slot=new['PCYL']==old['PCYL']-1 and new['PCON']==old['PCON']
    if same_slot and raw_schedule(old)==raw_schedule(new):
        return 'exact_same_team' if same_team else 'exact_other_team'
    if same_team and same_slot and raw_schedule(old)[0]==raw_schedule(new)[0]:
        return 'same_team_bonus_change'
    if same_team and new['PCYL']==new['PCON']:
        return 'same_team_term_reset'
    return 'same_team_other_change' if same_team else 'other_team_changed'


def route_diagnostic(origin,target,run,period):
    rows=[]; committed=commitments(origin)
    for k,visible in committed.items():
        new=target.players.get(k); old=origin.players[k]
        route=actual_route(old,new); still_club=new is not None and club(new)
        actual=new['PCSA']*UNIT if still_club else 0
        actual_base=actual_bonus=None
        if still_club:
            i=new['PCON']-new['PCYL']; actual_base=new[f'PSA{i}']*UNIT; actual_bonus=new[f'PSB{i}']*UNIT
        rows.append(dict(run=run,period=period,origin_season=origin.year,season=target.year,
            player=str(k),origin_team_id=visible['team_id'],origin_team=origin.teams[visible['team_id']]['TSNA'],
            actual_team_id=new['TGID'] if still_club else None,route=route,**{f'committed_{f}':v for f,v in visible.items() if f!='team_id'},
            actual_base_usd=actual_base,actual_bonus_usd=actual_bonus,actual_hit_usd=actual,
            exact_base_error_usd=visible['base_usd']-actual_base if route.startswith('exact_') else None,
            exact_bonus_error_usd=visible['bonus_usd']-actual_bonus if route.startswith('exact_') else None,
            exact_slot_error_usd=visible['hit_usd']-actual if route.startswith('exact_') else None,
            manual_intervention=run=='latest' and visible['team_id']==1 and origin.year in (2028,2029,2032)))
    return rows


def route_summary(rows):
    grouped=defaultdict(list)
    for r in rows: grouped[r['run'],r['period'],r['route']].append(r)
    return [dict(run=k[0],period=k[1],route=k[2],players=len(rs),
        committed_base_usd=sum(r['committed_base_usd'] for r in rs),committed_bonus_usd=sum(r['committed_bonus_usd'] for r in rs),
        committed_hit_usd=sum(r['committed_hit_usd'] for r in rs),actual_hit_usd=sum(r['actual_hit_usd'] for r in rs),
        exact_matched_players=len(rs) if k[2].startswith('exact_') else 0,
        exact_slot_absolute_error_usd=sum(abs(r['exact_slot_error_usd']) for r in rs) if k[2].startswith('exact_') else None,
        exact_base_absolute_error_usd=sum(abs(r['exact_base_error_usd']) for r in rs) if k[2].startswith('exact_') else None,
        exact_bonus_absolute_error_usd=sum(abs(r['exact_bonus_error_usd']) for r in rs) if k[2].startswith('exact_') else None) for k,rs in grouped.items()]


def survival_errors(origin,diagnostic,pred,run,period,method,seed):
    """Origin-team exact continuation error from identity survival vs slot arithmetic."""
    visible={str(k):v for k,v in commitments(origin).items()}
    retained={r['player']:r for r in pred[4] if r['source']=='opening' and r['player'] in visible}
    groups=defaultdict(Counter)
    for r in diagnostic:
        k=r['player']; team=r['origin_team_id']; g=groups[team]
        p=retained.get(k); expected=r['committed_hit_usd']; actual_exact=r['route']=='exact_same_team'
        predicted_exact=p is not None and p['team_id']==team
        if predicted_exact:
            arithmetic=p['cap_hit_usd']-expected
            g['forecast_exact_slot_error_usd']+=arithmetic
            g['forecast_exact_slot_absolute_error_usd']+=abs(arithmetic)
            g['forecast_exact_base_absolute_error_usd']+=abs(p['base_usd']-r['committed_base_usd'])
            g['forecast_exact_bonus_absolute_error_usd']+=abs(p['bonus_allocation_usd']-r['committed_bonus_usd'])
            g['predicted_return_usd']+=p['cap_hit_usd']; g['predicted_return_count']+=1
        if actual_exact:
            g['actual_return_usd']+=r['actual_hit_usd']; g['actual_return_count']+=1
            g['actual_slot_error_usd']+=expected-r['actual_hit_usd']
        if predicted_exact and not actual_exact:
            g['false_retained_usd']+=expected; g['false_retained_count']+=1
            g['false_retained_'+r['route']+'_usd']+=expected
        elif actual_exact and not predicted_exact:
            g['false_departed_usd']+=expected; g['false_departed_count']+=1
    fields=('predicted_return_usd','actual_return_usd','predicted_return_count','actual_return_count',
        'forecast_exact_slot_error_usd','forecast_exact_slot_absolute_error_usd','forecast_exact_base_absolute_error_usd',
        'forecast_exact_bonus_absolute_error_usd','actual_slot_error_usd',
        'false_retained_usd','false_retained_count','false_departed_usd','false_departed_count')
    rows=[]
    for team in range(32):
        g=groups[team]; error=g['predicted_return_usd']-g['actual_return_usd']
        explained=g['false_retained_usd']-g['false_departed_usd']+g['forecast_exact_slot_error_usd']+g['actual_slot_error_usd']
        rows.append(dict(run=run,period=period,method=method,seed=seed,season=origin.year+1,team_id=team,
            **{f:g[f] for f in fields},**{f:v for f,v in g.items() if f.startswith('false_retained_') and f not in fields},
            returning_error_usd=error,unmatched_usd=error-explained))
    return rows


class HistoricalFlows:
    """Deterministic aggregate transaction expectation from earlier save pairs.

    All visible slots enter unchanged. Expected removals and additions are
    separate pooled flows. This deliberately has no assumed player identities
    for future transactions, so it is a one-offseason benchmark only.
    """
    def __init__(self,training):
        self.gross=0; self.loss=Counter(); self.gross_counts=Counter(); self.loss_counts=Counter()
        self.reset_new=0; self.add_share=Counter(); self.add_counts=Counter()
        self.expiration_counts=Counter(); self.renewed_counts=Counter(); self.renewal_share=0
        self.dead_share=0; self.club_years=0
        for origin,target in zip(training,training[1:]):
            excluded={1} if origin.profile=='observed_latest' and origin.year in (2028,2029,2032) else set()
            visible=commitments(origin); exact=set(); resets=set()
            for k,c in visible.items():
                team=c['team_id']; old=origin.players[k]; new=target.players.get(k)
                if team in excluded: continue
                room=ROOM[old['PPOS']]; self.gross+=c['hit_usd']; self.gross_counts[room]+=1
                route=actual_route(old,new)
                if route=='exact_same_team':
                    exact.add(k); continue
                self.loss[route]+=c['hit_usd']; self.loss_counts[route,room]+=1
                if route=='same_team_term_reset':
                    resets.add(k); self.reset_new+=new['PCSA']*UNIT
            for k,p in origin.players.items():
                if club(p) and p['TGID'] not in excluded and p['PCYL']==1:
                    self.expiration_counts[ROOM[p['PPOS']]]+=1
            for k,p in target.players.items():
                if not club(p) or p['TGID'] in excluded or k in exact or k in resets: continue
                old=origin.players.get(k); room=ROOM[p['PPOS']]
                if p['PYRP']==0 and p['PCYL']==p['PCON']:
                    category='rookie_udfa'
                elif old is not None and club(old) and old['TGID']==p['TGID'] and old['PCYL']==1 and p['PCYL']==p['PCON']:
                    category='renewal'; self.renewed_counts[ROOM[old['PPOS']]]+=1
                    self.renewal_share+=p['PCSA']*UNIT/target.cap
                    continue
                elif p['PCYL']==p['PCON'] and old is not None and (not club(old) or (old['TGID']!=p['TGID'] and old['PCYL']==1)):
                    category='outside_veteran'
                else:
                    category='unknown_or_moved'
                self.add_share[category]+=p['PCSA']*UNIT/target.cap
                self.add_counts[category,room]+=1
            for team,t in target.teams.items():
                if team not in excluded:
                    self.dead_share+=(t['TCP0']-origin.teams[team]['TCP1'])*UNIT/target.cap
                    self.club_years+=1

    def forecast(self,origin,rules):
        visible=commitments(origin); team_commitments=defaultdict(list); expired=defaultdict(Counter)
        for k,c in visible.items(): team_commitments[c['team_id']].append((k,c))
        for p in origin.players.values():
            if club(p) and p['PCYL']==1: expired[p['TGID']][ROOM[p['PPOS']]]+=1
        cap=round(rules.cap(1)*UNIT); floor=rules.minimum(0,1)*UNIT
        injury_floor=rules.minimum(rules.cfg['replacement_experience'],1)*UNIT
        rows=[]; layers=[]
        for team,t in origin.teams.items():
            gross=sum(c['hit_usd'] for _,c in team_commitments[team]); count=Counter(ROOM[origin.players[k]['PPOS']] for k,_ in team_commitments[team])
            lost={route:gross*value/max(1,self.gross) for route,value in self.loss.items()}
            expected_counts=Counter(count)
            for (route,room),n in self.loss_counts.items():
                if route!='same_team_term_reset': expected_counts[room]-=count[room]*n/max(1,self.gross_counts[room])
            replacement=lost.get('same_team_term_reset',0)*self.reset_new/max(1,self.loss['same_team_term_reset'])
            renewals=sum(expired[team].values())*cap*self.renewal_share/max(1,sum(self.expiration_counts.values()))
            for room,n in expired[team].items(): expected_counts[room]+=n*self.renewed_counts[room]/max(1,self.expiration_counts[room])
            additions={category:share*cap/self.club_years for category,share in self.add_share.items()}
            for (category,room),n in self.add_counts.items(): expected_counts[room]+=n/self.club_years
            known_dead=t['TCP1']*UNIT; dead=max(0,known_dead+self.dead_share*cap/self.club_years)
            hits=gross-sum(lost.values())+replacement+renewals+sum(additions.values())
            room=cap-hits-dead
            missing=max(sum(max(0,n-expected_counts[g]) for g,n in rules.cfg['minimum_positions'].items()),
                        rules.cfg['minimum_roster']-sum(expected_counts.values()),0)
            row=dict(team=t['TSNA'],team_id=team,usage=(hits+dead)/cap,room_usd=round(room),
                     blocked_slots=missing,blocked_slots_possible=missing,
                     no_3_replacements=room<missing*floor+3*injury_floor,no_3_replacements_possible=room<missing*floor+3*injury_floor,
                     no_2_replacements=room<missing*floor+2*injury_floor,no_2_replacements_possible=room<missing*floor+2*injury_floor)
            rows.append(row)
            layers.append(dict(team_id=team,team=t['TSNA'],gross_commitment_usd=gross,expiration_count=sum(expired[team].values()),
                removed_commitment_usd=sum(lost.values()),**{f'removed_{k}_usd':v for k,v in lost.items()},
                reset_new_usd=replacement,renewal_new_usd=renewals,**{f'new_{k}_usd':v for k,v in additions.items()},
                known_next_dead_usd=known_dead,estimated_dead_adjustment_usd=dead-known_dead,player_cap_usd=hits,
                dead_usd=dead,room_usd=room,expected_roster_count=sum(expected_counts.values()),expected_missing=missing))
        return rows,layers


def forecast_layers(origin,pred,run,period,method,seed,horizon=1):
    """Reconcile the forecast to the origin schedule exactly, including new deals."""
    gross=defaultdict(Counter); visible=commitments(origin,horizon)
    for k,c in visible.items():
        g=gross[c['team_id']]; g['commitment_base_usd']+=c['base_usd']; g['commitment_bonus_usd']+=c['bonus_usd']
        g['commitment_count']+=1
    for p in origin.players.values():
        if club(p) and p['PCYL']<=horizon: gross[p['TGID']]['expired_count']+=1
    known={str(k):v for k,v in visible.items()}
    by_identity={p['player']:p for p in pred[4]}
    for k,c in known.items():
        p=by_identity.get(k); g=gross[c['team_id']]
        if p and p['source']=='opening' and p['team_id']==c['team_id']: continue
        route='reset_removed' if p and p['source']=='unknown_recontract' and p['team_id']==c['team_id'] else 'other_departure_removed'
        g[route+'_usd']+=c['hit_usd']; g[route+'_count']+=1
    for p in pred[4]:
        g=gross[p['team_id']]; c=known.get(p['player'])
        if c is not None and p['source']=='opening' and p['team_id']==c['team_id']:
            g['retained_base_usd']+=p['base_usd']; g['retained_bonus_usd']+=p['bonus_allocation_usd']
            g['retained_count']+=1
            g['retained_arithmetic_error_usd']+=abs(p['cap_hit_usd']-c['hit_usd'])
        elif c is not None and p['source']=='opening': g['moved_existing_usd']+=p['cap_hit_usd']
        elif p['source']=='unknown_recontract': g['replacement_unknown_usd']+=p['cap_hit_usd']
        elif p['source'].startswith('rookie') or p['source']=='undrafted' or p['experience']==0:
            g['rookie_udfa_usd']+=p['cap_hit_usd']
        elif horizon==1 and p['previous_team_id']==p['team_id']: g['renewal_usd']+=p['cap_hit_usd']
        elif horizon==1: g['outside_veteran_usd']+=p['cap_hit_usd']
        else: g['post_origin_veteran_usd']+=p['cap_hit_usd']
    fields=('commitment_base_usd','commitment_bonus_usd','commitment_count','expired_count','retained_base_usd',
            'retained_bonus_usd','retained_count','retained_arithmetic_error_usd','replacement_unknown_usd',
            'rookie_udfa_usd','renewal_usd','outside_veteran_usd','post_origin_veteran_usd','moved_existing_usd')
    rows=[]
    for p in pred[1]:
        team=p['team_id']; g=gross[team]
        committed=g['commitment_base_usd']+g['commitment_bonus_usd']; retained=g['retained_base_usd']+g['retained_bonus_usd']
        additions=sum(g[f] for f in fields[8:]); known_dead=origin.teams[team]['TCP1']*UNIT if horizon==1 else 0
        rows.append(dict(run=run,period=period,method=method,seed=seed,origin_season=origin.year,season=origin.year+horizon,team_id=team,
            team=origin.teams[team]['TSNA'],**{f:g[f] for f in fields},removed_or_replaced_commitment_usd=committed-retained,
            reset_removed_usd=g['reset_removed_usd'],reset_removed_count=g['reset_removed_count'],
            other_departure_removed_usd=g['other_departure_removed_usd'],other_departure_removed_count=g['other_departure_removed_count'],
            player_cap_usd=p['player_cap_usd'],known_next_dead_usd=known_dead,estimated_dead_adjustment_usd=p['dead_usd']-known_dead,
            total_cap_usd=p['player_cap_usd']+p['dead_usd'],unmatched_usd=p['player_cap_usd']-retained-additions))
    return rows


def hindsight_layers(origin,target,diagnostic,run,period):
    """Identity-matched retrospective ledger; never a player-selection input."""
    route={r['player']:r for r in diagnostic}; ledger=defaultdict(Counter)
    for k,p in origin.players.items():
        if club(p) and p['PCYL']==1: ledger[p['TGID']]['expiration_count']+=1
    for row in diagnostic:
        g=ledger[row['origin_team_id']]; hit=row['committed_hit_usd']; g['origin_commitment_usd']+=hit
        if row['route']!='exact_same_team':
            g['removed_commitment_usd']+=hit
            g['removed_'+row['route']+'_usd']+=hit
        else: g['exact_same_team_usd']+=row['actual_hit_usd']
    for k,p in target.players.items():
        if not club(p): continue
        d=route.get(str(k)); g=ledger[p['TGID']]; hit=p['PCSA']*UNIT
        if d and d['route']=='exact_same_team': continue
        if d and d['route']=='exact_other_team': category='incoming_unchanged_slot'
        elif d and d['route']=='same_team_term_reset': category='same_team_reset_unknown'
        elif p['PYRP']==0 and p['PCON']==p['PCYL']: category='rookie_udfa'
        else:
            old=origin.players.get(k)
            if old and old['TGID']==p['TGID'] and old['PCYL']==1 and p['PCON']==p['PCYL']: category='expired_same_team_new_deal'
            elif old and (not club(old) or (old['TGID']!=p['TGID'] and old['PCYL']==1)) and p['PCON']==p['PCYL']: category='outside_new_deal'
            else: category='unknown_or_schedule_change'
        g[category+'_usd']+=hit
    fields=('incoming_unchanged_slot_usd','same_team_reset_unknown_usd','rookie_udfa_usd','expired_same_team_new_deal_usd',
            'outside_new_deal_usd','unknown_or_schedule_change_usd')
    rows=[]
    for team,t in target.teams.items():
        g=ledger[team]; actual=sum(p['PCSA']*UNIT for p in target.players.values() if p['TGID']==team)
        rows.append(dict(run=run,period=period,origin_season=origin.year,season=target.year,team_id=team,team=t['TSNA'],
            origin_commitment_usd=g['origin_commitment_usd'],removed_commitment_usd=g['removed_commitment_usd'],
            exact_same_team_usd=g['exact_same_team_usd'],expiration_count=g['expiration_count'],
            **{k:v for k,v in g.items() if k.startswith('removed_') and k!='removed_commitment_usd'},
            **{f:g[f] for f in fields},actual_player_cap_usd=actual,known_next_dead_usd=origin.teams[team]['TCP1']*UNIT,
            actual_dead_usd=t['TCP0']*UNIT,cache_residual_usd=t['TMSA']*UNIT-actual-t['TCP0']*UNIT,
            unmatched_usd=actual-g['exact_same_team_usd']-sum(g[f] for f in fields)))
    return rows


def compatibility_inventory():
    """Search existing run journals and rookie term evidence for independent build matches."""
    journals=MODS/'Franchise/Simulator/Run Data/Runs'
    reference=json.loads((journals/RUNS['latest']/'run.json').read_text())
    fields=('data0/DB_TEAMS.dat','data0/DB_TEMPLATES.dat','data0/StreamedData.db')
    rows=[]; matches=[]
    for path in sorted((ROOT/'FranchiseSim').glob('Run-*')):
        saves=sorted(path.glob('Reg*.fra')); journal=journals/path.name/'run.json'
        if len(saves)<2: continue
        info=json.loads(journal.read_text()) if journal.exists() else {}
        pins=info.get('pins',{}); match=all(pins.get(k)==reference['pins'][k] for k in fields)
        first_generated=read_save(saves[1]); drafted=[p for p in first_generated.players.values()
            if club(p) and p['PYRP']==0 and 1<=p['PDRO']<=7 and 1<=p['PDPI']<=32]
        four=sum(p['PCON']==4 for p in drafted); slot4=bool(drafted) and four/len(drafted)>.9
        independent=info.get('seed_sha256') is not None and info.get('seed_sha256')!=reference.get('seed_sha256')
        usable=path.name!=RUNS['latest'] and match and slot4 and independent
        rows.append(dict(run_id=path.name,reg_saves=len(saves),template_pin=pins.get(fields[1],''),
            team_pin=pins.get(fields[0],''),progression_pin=pins.get(fields[2],''),all_archive_pins_match=match,
            first_generated_drafted=len(drafted),four_year_terms=four,slot4_evidence=slot4,
            different_initial_save=independent,independent_compatible_holdout=usable))
        if usable: matches.append((path.name,[replace(read_save(p),profile='observed_compatible',rookie_mode='slot4') for p in saves]))
    return rows,matches


METHODS={
    'before':{'allow_early_recontract':False,'schedule_linked_recontract':False},
    'revised':{'allow_early_recontract':True,'schedule_linked_recontract':False},
    'schedule_linked':{'allow_early_recontract':True,'schedule_linked_recontract':True},
}


def evaluate_origins(run,ss,indices,period,cfg,profiles,seeds,outputs,development=False,external_fit=None):
    cutoff=cfg['training_seasons']; books=[captured(s,cfg) for s in ss]
    frozen=external_fit if external_fit is not None else ss[:cutoff]
    for i in indices:
        origin,target=ss[i-1],ss[i]; actual=books[i]; training=ss[:i] if development else frozen
        prior_books=[captured(s,cfg) for s in training]
        for label,avg in [('last_observed',False),('training_average',True)]:
            past=prior_books if avg else [books[i-1]]
            predictions=baseline_rows(past,origin,cfg,avg)
            outputs['team_errors'].extend(team_errors(predictions,actual[1],run,period,label,0,target.year))
        rules=current_rules(origin,cfg,{},profiles)
        committed=commitment_forecast(origin,rules)
        outputs['team_errors'].extend(team_errors(committed[1],actual[1],run,period,'commitments_only',0,target.year))
        outputs['layers'].extend(forecast_layers(origin,committed,run,period,'commitments_only',0))
        flows=HistoricalFlows(training); expected,flow_layers=flows.forecast(origin,rules)
        outputs['team_errors'].extend(team_errors(expected,actual[1],run,period,'schedule_plus_flows',0,target.year))
        outputs['expected_flows'].extend(dict(run=run,period=period,origin_season=origin.year,season=target.year,**r) for r in flow_layers)
        # All target/phase data below are diagnostic, never provided to the fit or forecasts.
        diag=route_diagnostic(origin,target,run,period); outputs['hindsight_routes'].extend(diag)
        outputs['hindsight_team_layers'].extend(hindsight_layers(origin,target,diag,run,period))
        phases=phase_pair(origin); actual_group=actual_components(origin,target,phases)
        fit=Empirical(training,captured_rules(training[0],cfg))
        for method,override in METHODS.items():
            settings=copy.deepcopy(cfg); settings['cpu'].update(override)
            for seed in seeds:
                pred=synthetic(origin,current_rules(origin,settings,{},profiles),fit,seed,'drift',2)[1]
                outputs['team_errors'].extend(team_errors(pred[1],actual[1],run,period,method,seed,target.year))
                outputs['survival_errors'].extend(survival_errors(origin,diag,pred,run,period,method,seed))
                outputs['layers'].extend(forecast_layers(origin,pred,run,period,method,seed))
                outputs['components'].extend(reconcile(pred,actual,actual_group,run,period,method,seed,target))
    return books


def evaluate_compound(run,ss,books,indices,period,cfg,profiles,seeds,outputs):
    cutoff=cfg['training_seasons']; origin=ss[cutoff-1]
    fit=Empirical(ss[:cutoff],captured_rules(ss[0],cfg)); rules=current_rules(origin,cfg,{},profiles)
    for i in indices:
        h=i-cutoff+1; target=ss[i]; actual=books[i]
        for label,avg in [('last_observed',False),('training_average',True)]:
            past=books[:cutoff] if avg else [books[cutoff-1]]
            prediction=baseline_rows(past,origin,cfg,avg,h)
            outputs['team_errors'].extend(team_errors(prediction,actual[1],run,period,label,0,target.year))
        committed=commitment_forecast(origin,rules,h)
        outputs['team_errors'].extend(team_errors(committed[1],actual[1],run,period,'commitments_only',0,target.year))
        outputs['layers'].extend(forecast_layers(origin,committed,run,period,'commitments_only',0,h))
    for method,override in METHODS.items():
        settings=copy.deepcopy(cfg); settings['cpu'].update(override)
        for seed in seeds:
            forecast=synthetic(origin,current_rules(origin,settings,{},profiles),fit,seed,'drift',max(indices)-cutoff+2)
            for i in indices:
                h=i-cutoff+1; pred=forecast[h]; actual=books[i]
                outputs['team_errors'].extend(team_errors(pred[1],actual[1],run,period,method,seed,ss[i].year))
                outputs['layers'].extend(forecast_layers(origin,pred,run,period,method,seed,h))


def run_schedule_backtest(cfg,latest,profiles,seeds):
    outputs=defaultdict(list); cutoff=cfg['training_seasons']
    outputs['compatibility'],matches=compatibility_inventory()
    # Development behavior is specified before looking at held-out results.
    evaluate_origins('latest',latest,range(3,cutoff),'development',cfg,profiles,seeds,outputs,True)
    dev=[r for r in summarize(outputs['team_errors']) if r['period']=='development']
    for method in dict.fromkeys(r['method'] for r in dev):
        rs=[r for r in dev if r['method']==method]
        print(f'Development {method}: usage MAE {median(r["league_usage_mae_pp"] for r in rs):.2f} pp, room MAE ${median(r["team_room_mae_usd"] for r in rs)/1e6:.1f}M',flush=True)
    held=range(cutoff,len(latest)); books=evaluate_origins('latest',latest,held,'reused_holdout',cfg,profiles,seeds,outputs)
    evaluate_compound('latest',latest,books,held,'reused_holdout_compound',cfg,profiles,seeds,outputs)
    for name,ss in matches:
        evaluate_origins(name,ss,range(1,len(ss)),'independent_compatible',cfg,profiles,seeds,outputs,external_fit=latest[:cutoff])
    # These previously unscored later periods are stress cases only, never
    # calibration or independent validation of the current build.
    for name in ('prior','modern30','joint30'):
        ss=read_run(name,15); indices=range(cutoff+5,len(ss))
        if not indices: continue
        books=evaluate_origins(name,ss,indices,'later_incompatible_stress',cfg,profiles,seeds,outputs)
        evaluate_compound(name,ss,books,indices,'later_incompatible_compound',cfg,profiles,seeds,outputs)
        print(f'Later stress {name} complete',flush=True)
    outputs['scores']=summarize(outputs['team_errors'])
    by_method=defaultdict(list)
    for row in outputs['scores']: by_method[row['run'],row['period'],row['method']].append(row)
    metrics=('league_usage_mae_pp','league_usage_bias_pp','team_room_mae_usd','false_alarms','misses','uncertain_flags')
    outputs['score_medians']=[dict(run=k[0],period=k[1],method=k[2],seeds=len(rs),**{f:median(r[f] for r in rs) for f in metrics}) for k,rs in by_method.items()]
    outputs['hindsight_summary']=route_summary(outputs['hindsight_routes'])
    groups=defaultdict(list)
    for row in outputs['survival_errors']: groups[row['run'],row['period'],row['method']].append(row)
    outputs['survival_summary']=[dict(run=k[0],period=k[1],method=k[2],team_origin_seed_count=len(rs),
        mean_returning_error_usd=mean(r['returning_error_usd'] for r in rs),mean_absolute_returning_error_usd=mean(abs(r['returning_error_usd']) for r in rs),
        **{f:mean(r.get(f,0) for r in rs) for f in ('false_retained_usd','false_departed_usd','false_retained_same_team_term_reset_usd',
            'false_retained_other_team_changed_usd','false_retained_free_agent_usd','false_retained_absent_identity_usd',
            'forecast_exact_slot_absolute_error_usd','forecast_exact_base_absolute_error_usd','forecast_exact_bonus_absolute_error_usd',
            'unmatched_usd')}) for k,rs in groups.items()]
    return outputs
