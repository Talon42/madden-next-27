"""Saved-contract accounting and fixed-roster pricing sensitivities (Python 3.10+)."""
import argparse
import copy
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

from data import HERE, ROOT, RUNS, club, read_save, native_rookie_anchors, pricing_profiles, raw_schedule
from model import Rules, replay, UNIT, observed_deal

OUTPUT = HERE/'Model Outputs'/'Local'


def load_config(path):
    cfg=json.loads(path.read_text(encoding='utf-8-sig'))
    if not 0<=cfg['cap_growth']<=.15 or not 0<=cfg['salary_growth']<=.15 or cfg['starting_cap']<=0:
        raise ValueError('Growth must be a fraction in 0..0.15; starting cap must be positive')
    if not 1<=cfg['minimum_roster']<=cfg['maximum_roster']<=60:
        raise ValueError('Invalid roster range')
    anchors=cfg['rookie_anchors']
    if anchors[0][0]!=1 or anchors[-1][0]!=224 or any(a[0]>=b[0] for a,b in zip(anchors,anchors[1:])):
        raise ValueError('Rookie anchors must be increasing picks 1..224')
    return cfg


def original_rules(snap,cfg):
    # The captured rule set is independent of a pricing scenario.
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


def write_csv(folder,name,rows):
    if not rows: return
    fields=list(dict.fromkeys(k for row in rows for k in row))
    target=folder/(name+'.csv')
    if target.resolve().parent!=folder.resolve(): raise ValueError('CSV path is redirected')
    with target.open('w',newline='',encoding='utf-8-sig') as file:
        writer=csv.DictWriter(file,fieldnames=fields)
        writer.writeheader(); writer.writerows(rows)


def selected_snapshots(run,season,history):
    paths=sorted((ROOT/'FranchiseSim'/RUNS[run]).glob('Reg*.fra'))
    years={int(p.stem[3:]):p for p in paths}
    if not years:
        raise ValueError(f'No archived Week 1 checkpoints for {run}')
    season=max(years) if season is None else season
    if season not in years:
        raise ValueError(f'Season {season} is not archived for {run} (available {min(years)}..{max(years)})')
    first=min(years) if history else max(min(years),season-2)
    if any(y not in years for y in range(first,season+1)):
        raise ValueError('Selected history has a missing Week 1 checkpoint')
    return [read_save(years[y]) for y in range(first,season+1)]


def observed_accounting(snap,result):
    """Absolute saved PCSA + TCP0 accounting, separate schedule and cache checks."""
    _,clubs,_,_,ledger=result
    raw={str(k):p for k,p in snap.players.items() if club(p)}
    grouped=defaultdict(list); contracts=[]
    if set(raw)!={p['player'] for p in ledger}:
        raise ValueError('Contract ledger does not match the saved roster')
    for line in ledger:
        p=raw[line['player']]; deal=observed_deal(p,0); slot=p['PCON']-p['PCYL']
        next_slot=slot+1; base,bonus=raw_schedule(p)
        row=dict(season=snap.year,team_id=line['team_id'],team=line['team'],player=line['player'],
            name=f"{p['PFNA']} {p['PLNA']}",position=line['position'],ovr=line['ovr'],experience=line['experience'],
            eligibility=line['eligibility'],term=p['PCON'],years_remaining=p['PCYL'],current_slot=slot,
            saved_base_usd=line['base_usd'],saved_bonus_allocation_usd=line['bonus_allocation_usd'],
            saved_pcsa_usd=p['PCSA']*UNIT,scheduled_current_hit_usd=line['cap_hit_usd'],
            slot_residual_usd=p['PCSA']*UNIT-line['cap_hit_usd'],saved_headline_total_usd=p['PTSA']*UNIT,
            saved_headline_bonus_usd=p['PSBO']*UNIT,scheduled_total_usd=sum(base+bonus)*UNIT,
            next_base_usd=base[next_slot]*UNIT if next_slot<len(base) else 0,
            next_bonus_usd=bonus[next_slot]*UNIT if next_slot<len(bonus) else 0,
            next_scheduled_hit_usd=deal.hit(1)*UNIT,remaining_bonus_after_current_usd=deal.remaining_bonus(1)*UNIT,
            base_schedule_usd='|'.join(str(v*UNIT) for v in base),bonus_schedule_usd='|'.join(str(v*UNIT) for v in bonus))
        grouped[line['team_id']].append(row); contracts.append(row)
    teams=[]
    for prior in clubs:
        tid=prior['team_id']; t=snap.teams[tid]; players=grouped[tid]
        hit=sum(p['saved_pcsa_usd'] for p in players); dead=t['TCP0']*UNIT
        room=snap.cap-hit-dead; schedule=sum(p['scheduled_current_hit_usd'] for p in players)
        teams.append(dict(season=snap.year,team_id=tid,team=t['TSNA'],players=len(players),observed_cap_usd=snap.cap,
            observed_player_cap_usd=hit,observed_current_dead_usd=dead,observed_total_charge_usd=hit+dead,
            observed_room_usd=room,observed_usage=(hit+dead)/snap.cap,observed_next_dead_usd=t['TCP1']*UNIT,
            stored_tmsa_usd=t['TMSA']*UNIT,cache_residual_usd=t['TMSA']*UNIT-hit-dead,
            schedule_player_cap_usd=schedule,slot_residual_usd=hit-schedule,
            slot_errors=sum(p['slot_residual_usd']!=0 for p in players),
            eligible_min=prior['eligible_min'],eligible_max=prior['eligible_max'],
            blocked_slots=prior['blocked_slots'],blocked_slots_possible=prior['blocked_slots_possible'],
            observed_under_5m=room<5_000_000,observed_near_cap=room<.02*snap.cap,observed_over_cap=room<0))
    return teams,contracts


def replacement_flags(row,rules,y,room,prefix):
    """Current floor stress with the saved roster availability range."""
    floor=rules.minimum(0,y)*UNIT; replacement=rules.minimum(rules.cfg['replacement_experience'],y)*UNIT
    return {f'{prefix}_replacement_floor_usd':replacement,
            f'{prefix}_no_2_replacements':room<row['blocked_slots']*floor+2*replacement,
            f'{prefix}_no_2_replacements_possible':room<row['blocked_slots_possible']*floor+2*replacement,
            f'{prefix}_no_3_replacements':room<row['blocked_slots']*floor+3*replacement,
            f'{prefix}_no_3_replacements_possible':room<row['blocked_slots_possible']*floor+3*replacement}


def absolute_league(teams):
    cap=sum(t['observed_cap_usd'] for t in teams); hit=sum(t['observed_player_cap_usd'] for t in teams)
    dead=sum(t['observed_current_dead_usd'] for t in teams)
    return dict(season=teams[0]['season'],clubs=len(teams),observed_cap_per_club_usd=teams[0]['observed_cap_usd'],
        observed_player_cap_usd=hit,observed_current_dead_usd=dead,observed_total_charge_usd=hit+dead,
        observed_usage=(hit+dead)/cap,observed_min_room_usd=min(t['observed_room_usd'] for t in teams),
        observed_clubs_under_5m=sum(t['observed_under_5m'] for t in teams),
        observed_clubs_near_cap=sum(t['observed_near_cap'] for t in teams),
        observed_clubs_over_cap=sum(t['observed_over_cap'] for t in teams),
        observed_clubs_no_3_replacements=sum(t['observed_no_3_replacements'] for t in teams),
        observed_clubs_no_3_replacements_possible=sum(t['observed_no_3_replacements_possible'] for t in teams),
        cache_residual_clubs=sum(t['cache_residual_usd']!=0 for t in teams),
        slot_errors=sum(t['slot_errors'] for t in teams))


def calculate(snapshots,cfg):
    """Use observed cap usage for the selected checkpoint and available rolling history."""
    cfg=cfg|{'emit_ledger':True}; usages=[]
    for snap in snapshots:
        rules=original_rules(snap,cfg); result=replay([snap],rules,rules)[0]
        teams,contracts=observed_accounting(snap,result)
        for row in teams: row.update(replacement_flags(row,rules,0,row['observed_room_usd'],'observed'))
        league=absolute_league(teams); usages.append(league['observed_usage'])
    league.update(observed_rolling3_usage=mean(usages[-3:]) if len(usages)>=3 else None,
                  cap05_target=.90,cap05_rolling_low=.85,cap05_rolling_high=.95,
                  observed_profile=snapshots[-1].profile,checkpoint=str(snapshots[-1].path))
    return {'league':[league],'clubs':teams,'contracts':contracts}


def compare_year(snap,observed,modeled,reference,rules,y):
    """Hold saved roster and TCP0 fixed; show separately the old replay's penalty estimate."""
    teams,contracts=observed_accounting(snap,observed)
    baseline_by_team={r['team_id']:r for r in observed[1]}
    mode_by_team={r['team_id']:r for r in modeled[1]}
    base_by_player={r['player']:r for r in observed[4]}; mode_by_player={r['player']:r for r in modeled[4]}
    if set(base_by_player)!=set(mode_by_player) or any(base_by_player[k]['team_id']!=mode_by_player[k]['team_id'] for k in base_by_player):
        raise ValueError('Pricing comparison changed the saved roster')
    deltas=defaultdict(int)
    for row in contracts:
        k=row['player']; base=base_by_player[k]; variant=mode_by_player[k]
        delta=variant['cap_hit_usd']-base['cap_hit_usd']; deltas[row['team_id']]+=delta
        row.update(modeled_schedule_base_usd=variant['base_usd'],modeled_schedule_bonus_usd=variant['bonus_allocation_usd'],
            modeled_schedule_hit_usd=variant['cap_hit_usd'],modeled_player_charge_usd=row['saved_pcsa_usd']+delta,
            pricing_delta_usd=delta,modeled_contract_source=variant['source'],modeled_inferred_signing_season=variant['signing_season'])
    captured_year_rules=original_rules(snap,reference.cfg)
    for t in teams:
        tid=t['team_id']; a=baseline_by_team[tid]; b=mode_by_team[tid]
        delta=b['player_cap_usd']-a['player_cap_usd']
        if delta!=deltas[tid]: raise ValueError('Player deltas fail to reconcile with club')
        new_hit=t['observed_player_cap_usd']+delta; cap=b['cap_usd']; dead=t['observed_current_dead_usd']; room=cap-new_hit-dead
        estimated_dead_delta=b['dead_usd']-dead
        t.update(modeled_cap_usd=cap,modeled_player_cap_usd=new_hit,modeled_current_dead_usd=dead,
            modeled_total_charge_usd=new_hit+dead,modeled_usage=(new_hit+dead)/cap,modeled_room_usd=room,
            player_pricing_delta_usd=delta,cap_delta_usd=cap-t['observed_cap_usd'],
            room_delta_usd=room-t['observed_room_usd'],estimated_dead_delta_usd=estimated_dead_delta,
            modeled_room_with_dead_estimate_usd=room-estimated_dead_delta,
            modeled_under_5m=room<5_000_000,modeled_near_cap=room<.02*cap,modeled_over_cap=room<0)
        t.update(replacement_flags(t,captured_year_rules,0,t['observed_room_usd'],'observed'))
        t.update(replacement_flags(t,rules,y,room,'modeled'))
    league=absolute_league(teams); total_cap=sum(t['modeled_cap_usd'] for t in teams)
    total_hit=sum(t['modeled_player_cap_usd'] for t in teams); dead=league['observed_current_dead_usd']
    usage=(total_hit+dead)/total_cap
    league.update(modeled_cap_per_club_usd=teams[0]['modeled_cap_usd'],modeled_player_cap_usd=total_hit,
        modeled_current_dead_usd=dead,modeled_total_charge_usd=total_hit+dead,modeled_usage=usage,
        player_pricing_delta_usd=total_hit-league['observed_player_cap_usd'],
        usage_delta_pp=(usage-league['observed_usage'])*100,modeled_min_room_usd=min(t['modeled_room_usd'] for t in teams),
        modeled_clubs_under_5m=sum(t['modeled_under_5m'] for t in teams),modeled_clubs_near_cap=sum(t['modeled_near_cap'] for t in teams),
        modeled_clubs_over_cap=sum(t['modeled_over_cap'] for t in teams),
        modeled_clubs_no_3_replacements=sum(t['modeled_no_3_replacements'] for t in teams),
        modeled_clubs_no_3_replacements_possible=sum(t['modeled_no_3_replacements_possible'] for t in teams),
        estimated_dead_delta_usd=sum(t['estimated_dead_delta_usd'] for t in teams),
        modeled_usage_with_dead_estimate=(total_hit+dead+sum(t['estimated_dead_delta_usd'] for t in teams))/total_cap,
        ambiguous_signing_years=modeled[0].get('ambiguous_signing_year',0),rookie_policy=modeled[0]['rookie_policy'])
    return league,teams,contracts


def compare(snapshots,cfg,candidate_name,profile_name=None,modern_rookie_overlay=False):
    """Reprice at inferred signing on archived moves, report one saved season."""
    cfg=cfg|{'emit_ledger':True}; reference=original_rules(snapshots[0],cfg)
    profiles,profile_rows=pricing_profiles(snapshots[0]); candidate=dict(cfg['candidates'][candidate_name])
    if modern_rookie_overlay: candidate['rookie_overlay']='modern'
    chosen=profile_name or candidate.get('salary_profile','observed')
    if chosen not in ('observed','installed','staged'): raise ValueError(f'Unknown salary profile {chosen}')
    pricing=profiles.get(chosen,snapshots[0]); rules=Rules(pricing,cfg,candidate)
    baseline=replay(snapshots,reference,reference); scenario=replay(snapshots,rules,reference)
    prior_observed=[]; prior_modeled=[]
    # Compare the same last three checkpoints for CAP-05 rolling context.
    for y in range(max(0,len(snapshots)-3),len(snapshots)):
        league,teams,contracts=compare_year(snapshots[y],baseline[y],scenario[y],reference,rules,y)
        prior_observed.append(league['observed_usage']); prior_modeled.append(league['modeled_usage'])
    tags=dict(candidate=candidate_name,observed_profile=snapshots[0].profile,pricing_profile=pricing.profile,
              checkpoint=str(snapshots[-1].path),comparison_type='fixed_roster_pricing_sensitivity')
    league.update(tags,observed_rolling3_usage=mean(prior_observed) if len(prior_observed)==3 else None,
                  modeled_rolling3_usage=mean(prior_modeled) if len(prior_modeled)==3 else None,
                  cap05_target=.90,cap05_rolling_low=.85,cap05_rolling_high=.95,
                  scenario_cap_growth=rules.cap_rate,scenario_salary_growth=rules.salary_rate,
                  candidate_settings=json.dumps(candidate,sort_keys=True))
    return {'league':[league],'clubs':[tags|r for r in teams],'contracts':[tags|r for r in contracts],
            'salary_profiles':profile_rows,'salary_profile_differences':profile_differences(profiles)}


def print_summary(results,team_name=None):
    league=results['league'][0]; clubs=results['clubs']
    comparison='modeled_usage' in league
    print(f"Week 1 {league['season']} | observed usage {league['observed_usage']:.2%} | under $5M: {league['observed_clubs_under_5m']}/32")
    print(f"  Observed slot mismatches: {league['slot_errors']}; team-cache residuals: {league['cache_residual_clubs']}/32")
    if comparison:
        print(f"Pricing sensitivity ({league['pricing_profile']}): {league['modeled_usage']:.2%} ({league['usage_delta_pp']:+.2f} pp), under $5M: {league['modeled_clubs_under_5m']}/32")
    selected=[t for t in clubs if t['team'].upper()==team_name.upper()] if team_name else sorted(clubs,key=lambda t:t['observed_room_usd'])[:5]
    if team_name and not selected: raise ValueError(f'No team abbreviation {team_name} in this save')
    for t in selected:
        line=f"  {t['team']}: observed room ${t['observed_room_usd']/1e6:.2f}M"
        if comparison: line+=f", modeled ${t['modeled_room_usd']/1e6:.2f}M ({t['room_delta_usd']/1e6:+.2f}M)"
        print(line)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    audit=commands.add_parser('calculate',help='Reconcile saved Week 1 player contracts and club cap room')
    comparison=commands.add_parser('compare',help='Compare prices on the same saved roster and season')
    for sub in (audit,comparison):
        sub.add_argument('--run',choices=list(RUNS),default='latest')
        sub.add_argument('--season',type=int,help='Calendar year (default last archived Week 1)')
        sub.add_argument('--team',help='Print one saved team abbreviation instead of five tightest teams')
        sub.add_argument('--config',type=Path,default=HERE/'config.json')
        sub.add_argument('--output',help='Folder name under ignored Model Outputs/Local')
    comparison.add_argument('--candidate',default='staged_salary')
    comparison.add_argument('--salary-profile',choices=['observed','installed','staged'],help='Override the candidate pricing profile')
    comparison.add_argument('--modern-rookie-overlay',action='store_true',help='Estimate current four-year slot pricing on legacy drafted terms')
    args=parser.parse_args()
    try:
        cfg=load_config(args.config)
        snapshots=selected_snapshots(args.run,args.season,args.command=='compare')
        if args.command=='calculate':
            results=calculate(snapshots,cfg)
        else:
            if args.candidate not in cfg['candidates']: parser.error('unknown candidate '+args.candidate)
            results=compare(snapshots,cfg,args.candidate,args.salary_profile,args.modern_rookie_overlay)
        suffix=f'-{args.candidate}' if args.command=='compare' else ''
        folder=OUTPUT/(args.output or f'{args.command}-{args.run}-{snapshots[-1].year}{suffix}')
        if folder.resolve().parent!=OUTPUT.resolve(): parser.error('output must be a single folder name')
        print_summary(results,args.team)
        folder.mkdir(parents=True,exist_ok=True)
        for name,rows in results.items(): write_csv(folder,name,rows)
        print('CSV output:',folder)
    except (ValueError,KeyError) as error:
        parser.error(str(error))


if __name__=='__main__': main()
