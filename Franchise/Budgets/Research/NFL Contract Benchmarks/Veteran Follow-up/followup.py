import argparse, csv, collections, statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description='Regenerate veteran research from refreshed or pinned benchmark inputs.')
parser.add_argument('--history',type=Path,required=True,help='Raw NFL contract-history parquet')
parser.add_argument('--benchmark',type=Path,required=True,help='Base benchmark result directory')
parser.add_argument('--evidence',type=Path,default=HERE,help='Frozen reviewed override/terms/storage CSV directory')
parser.add_argument('--out',type=Path,required=True,help='New project-local output directory')
args=parser.parse_args()
out=args.out.resolve()
base=args.benchmark.resolve()
root=Path(__file__).resolve().parents[6]
if not out.is_relative_to(root) or out.exists():
    parser.error('Output must be new and located under the Madden project root')
import pyarrow.parquet as pq

out.mkdir(parents=True,exist_ok=False)
positions={'QB','ED','WR','LT','RT','CB'}
hist_url='https://github.com/nflverse/nflverse-data/releases/download/contracts/historical_contracts.parquet'
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(path,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def usd(v):return round(v*1e6) if v is not None else None
def match(h,r):
    return h['year_signed']==int(r['signed_year']) and h['team']==r['team'] and h['contract_type']==r['event_type'] and h['yrs']==int(r['term']) and usd(h['total'])==int(r['value_usd'])

players={}
for r in pq.read_table(args.history,columns=['otc_id','contract_history','season_history','draft_team']).to_pylist():
    players.setdefault(int(r['otc_id']),r)
events=[]
for r in read(base/'ContractObservations.csv'):
    if r['position'] not in positions or r['event_type'] not in {'Extension','UFA','SFA'}:continue
    player=players.get(int(r['otc_id']),{})
    history=player.get('contract_history') or []
    indices=[i for i,h in enumerate(history) if match(h,r)]
    y=int(r['signed_year']);term=int(r['term']);v=int(r['value_usd']);cap=int(r['cap_usd'])
    role=r['independent_usage_role']
    career='unknown';route='unknown';prior_type='';prior_team='';prior_year='';prior_evidence='';quality='history unmatched or duplicated'
    if len(indices)==1:
        idx=indices[0]; previous=[h for h in history[:idx] if h['year_signed'] is not None and h['year_signed']<=y]
        entry=[h for h in previous if h['contract_type'] in ('Drafted','UDFA')]
        prev=[h for h in previous if h['contract_type'] in ('Drafted','UDFA','Extension','UFA','SFA','Franchise','Transition','RFA','ERFA','Other') and h['team'] and h['yrs'] and h['total']]
        vet=[h for h in prev if h['contract_type'] in ('Extension','UFA','SFA') or (h['contract_type']=='Franchise' and h['yrs']>1)]
        uncertain=[h for h in prev if h['contract_type']=='Other' and h['yrs']>1]
        if entry:
            if vet: career='later_veteran'
            elif uncertain: career='unknown_prior_other'
            else: career='first_veteran'
        elif vet: career='later_veteran'
        if prev:
            prior=prev[-1];prior_type=prior['contract_type'];prior_team=prior['team'];prior_year=prior['year_signed']
            prior_evidence=f"{prior_type} {prior_year} {prior_team} {prior['yrs']}y {usd(prior['total'])} dollars; earlier veteran events={len(vet)}; entry events={len(entry)}"
            if r['event_type']=='Extension':
                route='same_club_extension' if prior_team==r['team'] else 'extension_after_team_change'
            else:
                route='same_club_resign' if prior_team==r['team'] else 'external_FA'
            quality='matched chronological contract history'
        else:quality='matched current deal; prior team unavailable'
    cohort='unknown'
    if career=='first_veteran' and route in ('same_club_extension','same_club_resign'):cohort='first_same_club'
    elif career=='first_veteran' and route=='external_FA':cohort='first_external_FA'
    elif career=='later_veteran' and route in ('same_club_extension','same_club_resign'):cohort='later_same_club'
    elif career=='later_veteran' and route=='external_FA':cohort='later_external_FA'
    reason='comparable'
    if r['event_type']=='SFA':reason='street_FA_separate'
    elif r['event_type']=='UFA' and term==1:reason='one_year_UFA_separate'
    elif cohort=='unknown':reason='unknown_stage_or_route'
    if r['event_type']=='Extension' and r['player']=='Josh Allen' and y==2025:reason='replacement_agreement_separate'
    if r['event_type']=='Extension' and r['player']=='Matt Stafford' and y==2026:reason='comparable' if cohort!='unknown' else reason
    if r['event_type']=='Extension' and r['player'] in ['D.K. Metcalf','DK Metcalf','Micah Parsons'] and route=='extension_after_team_change':reason='trade_and_extend_separate'
    e={k:r[k] for k in ('player','otc_id','position','team','signed_year','signed_date','event_type','event_status','term','value_usd','apy_usd','cap_usd','apy_cap_pct','prior_usage_pct','prior_games','source_url','verification_url','flags')}
    e.update(career_stage=career,signing_route=route,cohort=cohort,usage_role=role,pay_rank_premium=(r['role']=='premium_extension_pay_rank'),comparison_status=reason,history_quality=quality,prior_contract_type=prior_type,prior_contract_team=prior_team,prior_contract_year=prior_year,prior_evidence=prior_evidence,history_source=hist_url,actual_signing_bonus_usd=r['actual_signing_bonus_usd'])
    events.append(e)
write(out/'ClassifiedEvents.csv',events)
for pos in sorted(positions):
    print(pos,collections.Counter((e['cohort'],e['usage_role']) for e in events if e['position']==pos and e['comparison_status']=='comparable'))
    print('PREMIUM',[(e['player'],e['signed_year'],e['term'],e['value_usd'],e['cohort'],e['comparison_status']) for e in events if e['position']==pos and e['pay_rank_premium']])
    print('EST FIRST',[(e['player'],e['signed_year'],e['term'],e['value_usd']) for e in events if e['position']==pos and e['comparison_status']=='comparable' and e['cohort']=='first_same_club' and e['usage_role']=='established_usage'])

# Apply separately documented transaction/position corrections and precise terms.
overrides={(r['player'],r['year']):r for r in read(args.evidence/'ClassificationOverrides.csv')}
verified={(r['player'],r['year']):r for r in read(args.evidence/'VerifiedTermsInput.csv')}
replacements={r['player']:r for r in read(args.evidence/'ReplacementEvidence.csv')}
for e in events:
    e['original_position']=e['position']
    e['classification_source']=''
    e['classification_note']=''
    key=(e['player'],e['signed_year'])
    if key in overrides:
        fix=overrides[key]
        if fix['corrected_position']:e['position']=fix['corrected_position']
        if fix['comparison_status']:e['comparison_status']=fix['comparison_status']
        if fix['signing_route']:
            e['signing_route']=fix['signing_route']
            e['cohort']=(('first_trade_and_extend' if e['career_stage']=='first_veteran' else 'later_trade_and_extend' if e['career_stage']=='later_veteran' else 'unknown_trade_and_extend') if fix['signing_route']=='trade_and_extend' else 'later_restructure')
        e['classification_source']=fix['source_url'];e['classification_note']=fix['notes']
    e['verified_terms_url']=''
    e['verified_terms_notes']=''
    e['verified_new_years']=''
    e['verified_new_money_usd']=''
    e['bonus_verified']=''
    e['bonus_cap_pct']=''
    e['bonus_new_money_pct']=''
    e['term_conflict']=''
    if key in verified:
        row=verified[key]
        e['verified_terms_url']=row['source_url'];e['verified_terms_notes']=row['notes'];e['verified_new_years']=row['term'];e['verified_new_money_usd']=row['total_usd']
        exact=int(row['term'])==int(e['term']) and int(row['total_usd'])==int(e['value_usd'])
        e['term_conflict']='terms differ from original ledger' if not exact else ''
        if e['player']=='Deommodore Lenoir':e['term_conflict']='contemporary 88.8M vs ledger 89.8M; exclude bonus from calibrated targets'
        e['actual_signing_bonus_usd']=row['actual_bonus_usd']
        if row['actual_bonus_usd']:
            e['bonus_verified']='yes' if exact and not e['term_conflict'] else 'example only'
            e['bonus_cap_pct']=100*int(row['actual_bonus_usd'])/int(e['cap_usd'])
            e['bonus_new_money_pct']=100*int(row['actual_bonus_usd'])/int(row['total_usd'])
    else:e['actual_signing_bonus_usd']=''
    if e['player']=='Josh Allen' and e['position']=='QB' and e['signed_year']=='2025':
        row=replacements['Josh Allen'];e['signing_route']='same_club_replacement';e['verified_terms_url']=row['source_url'];e['verified_terms_notes']=row['notes'];e['verified_new_years']=row['new_years'];e['verified_new_money_usd']=row['new_money_usd'];e['actual_signing_bonus_usd']=row['actual_signing_bonus_usd'];e['bonus_verified']='example only';e['bonus_cap_pct']=100*int(row['actual_signing_bonus_usd'])/int(e['cap_usd']);e['bonus_new_money_pct']=100*int(row['actual_signing_bonus_usd'])/int(row['new_money_usd']);e['term_conflict']='replacement total vs added years/new cash'
# Add the 2026 Mahomes rework missing from the original comparable observations as evidence only.
m={k:'' for k in events[0]}
row=replacements['Patrick Mahomes']
m.update(player='Patrick Mahomes',otc_id='5594',position='QB',original_position='QB',team='Chiefs',signed_year='2026',signed_date='2026-06-11',event_type='Other',event_status='Active',term='7',value_usd='448000000',apy_usd='64000000',cap_usd='301200000',apy_cap_pct=str(64000000/301200000*100),career_stage='later_veteran',signing_route='same_club_replacement',cohort='later_same_club',usage_role='unknown_usage',pay_rank_premium=False,comparison_status='replacement_agreement_separate',history_quality='OTC history and NFL report',source_url=row['bonus_source_url'],history_source=hist_url,verified_terms_url=row['source_url'],verified_terms_notes=row['notes'],verified_new_years=row['new_years'],verified_new_money_usd=row['new_money_usd'],term_conflict='replacement cash vs incremental extension',classification_source=row['source_url'])
events.append(m)
write(out/'ClassifiedEvents.csv',events)

# Evidence rows include missing bonus amounts where the record was reviewed; denominator
# is all cohort events and is calculated in VeteranCohorts.
evidence=[]
for e in events:
    if e['verified_terms_url']:
        evidence.append(dict(player=e['player'],position=e['position'],team=e['team'],year=e['signed_year'],cohort=e['cohort'],route=e['signing_route'],usage_role=e['usage_role'],comparison_status=e['comparison_status'],ledger_total_usd=e['value_usd'],ledger_term=e['term'],verified_new_money_usd=e['verified_new_money_usd'],verified_new_years=e['verified_new_years'],signing_bonus_usd=e['actual_signing_bonus_usd'],bonus_cap_pct=e['bonus_cap_pct'],bonus_new_money_pct=e['bonus_new_money_pct'],included_in_bonus_calibration=e['bonus_verified']=='yes' and e['comparison_status']=='comparable',term_discrepancy=e['term_conflict'],source_url=e['verified_terms_url'],supplemental_source=e['source_url'],retrieval_date='2026-12-18',notes=e['verified_terms_notes']))
write(out/'BonusEvidence.csv',evidence)

def q(vals,p):
    if not vals:return None
    s=sorted(vals);loc=(len(s)-1)*p;i=int(loc);return s[i]+(s[min(i+1,len(s)-1)]-s[i])*(loc-i)
def med(vals):return statistics.median(vals) if vals else None
def group_summary(pos,cohort,role,scope,rows):
    n=len(rows)
    apy=[float(e['apy_cap_pct']) for e in rows]; terms=[int(e['term']) for e in rows]
    recent=[float(e['apy_cap_pct']) for e in rows if int(e['signed_year'])>=2025]
    current=[float(e['apy_cap_pct']) for e in rows if int(e['signed_year'])==2026]
    bon=[e for e in rows if e['bonus_verified']=='yes' and e['actual_signing_bonus_usd']!='']
    supported=len(bon)>=5 and len(bon)/n>=.7 if n else False
    modal=sorted(collections.Counter(terms).items(),key=lambda item:(-item[1],abs(item[0]-med(terms)),item[0]))[0][0] if n else None
    return dict(position=pos,cohort=cohort,role=role,scope=scope,n=n,source_years=';'.join(f'{y}:{c}' for y,c in sorted(collections.Counter(e['signed_year'] for e in rows).items())),route_mix=';'.join(f'{t}:{c}' for t,c in sorted(collections.Counter(e['signing_route'] for e in rows).items())),median_apy_cap_pct=med(apy),p25_apy_cap_pct=q(apy,.25) if n>=8 else None,p75_apy_cap_pct=q(apy,.75) if n>=8 else None,observed_min_apy_cap_pct=min(apy) if n else None,observed_max_apy_cap_pct=max(apy) if n else None,median_term=med(terms),mode_integer_term=modal,recent_2025_26_n=len(recent),recent_2025_26_median_cap_pct=med(recent) if len(recent)>=5 else None,latest_2026_n=len(current),latest_2026_median_cap_pct=med(current) if len(current)>=5 else None,bonus_verified_n=len(bon),bonus_denominator=n,bonus_coverage_pct=100*len(bon)/n if n else None,observed_verified_bonus_median_usd=med([int(e['actual_signing_bonus_usd']) for e in bon]),observed_verified_bonus_median_cap_pct=med([float(e['bonus_cap_pct']) for e in bon]),observed_verified_bonus_median_new_money_pct=med([float(e['bonus_new_money_pct']) for e in bon]),bonus_target_cap_pct=med([float(e['bonus_cap_pct']) for e in bon]) if supported else None,bonus_target_status='provisional; targeted verification; possible selection bias' if supported else 'examples only; insufficient coverage',confidence='moderate' if n>=12 else 'limited' if n>=8 else 'sparse; descriptive only' if n else 'no sample',source_urls=';'.join(sorted({e['source_url'] for e in rows}|{e['verified_terms_url'] for e in bon})),history_data_url=hist_url)

cohorts=['first_same_club','first_external_FA','later_same_club','later_external_FA']
roles=['established_usage','rotation_usage','depth_usage','unknown_usage']
groups=[]
core=[e for e in events if e['comparison_status']=='comparable' and e['position'] in positions]
assert len({(e['otc_id'],e['signed_year'],e['team'],e['event_type'],e['term'],e['value_usd']) for e in core})==len(core)
for pos in sorted(positions):
    for cohort in cohorts:
        for role in roles:
            groups.append(group_summary(pos,cohort,role,'disjoint_usage_core',[e for e in core if e['position']==pos and e['cohort']==cohort and e['usage_role']==role]))
        groups.append(group_summary(pos,cohort,'premium_pay_rank','overlapping_premium_view',[e for e in core if e['position']==pos and e['cohort']==cohort and e['pay_rank_premium'] is True]))
    groups.append(group_summary(pos,'all_comparable','premium_pay_rank','overlapping_premium_view',[e for e in core if e['position']==pos and e['pay_rank_premium'] is True]))
# Pooled tackles for decision support, rows overlap disjoint primary position cohorts.
for cohort in cohorts:
    for role in roles:
        groups.append(group_summary('OT',cohort,role,'overlapping_tackle_pool',[e for e in core if e['position'] in ('LT','RT') and e['cohort']==cohort and e['usage_role']==role]))
# Non-core markets explicitly counted by cohort and usage, descriptive only.
for (pos,status,cohort,role),rows in sorted(collections.defaultdict(list, {key:[e for e in events if (e['position'],e['comparison_status'],e['cohort'],e['usage_role'])==key] for key in set((e['position'],e['comparison_status'],e['cohort'],e['usage_role']) for e in events if e['comparison_status']!='comparable' and e['position'] in positions)}).items()):
    groups.append(group_summary(pos,cohort,role,status,rows))
write(out/'VeteranCohorts.csv',groups)

caps={int(r['year']):int(r['audited_cap_usd']) for r in read(base/'CapProjection.csv')}
assert len(caps)==30 and caps[2026]==301200000 and caps[2055]==2806354432
targets=[]
def project(g,year,term=None,scenario='median cohort example'):
    c=caps[year];t=term or g['mode_integer_term'];apy=round(c*g['median_apy_cap_pct']/100);total=apy*t
    bonus=round(c*g['bonus_target_cap_pct']/100) if g['bonus_target_cap_pct'] is not None else None
    base_charge=round((total-bonus)/t) if bonus is not None else None
    bonus_charge=round(bonus/min(t,5)) if bonus is not None else None
    charge=base_charge+bonus_charge if bonus is not None else None
    return dict(year=year,cap_usd=c,position=g['position'],cohort=g['cohort'],role=g['role'],scope=g['scope'],scenario=scenario,n=g['n'],median_apy_cap_pct=g['median_apy_cap_pct'],apy_usd=apy,central_low_apy_usd=round(c*g['p25_apy_cap_pct']/100) if g['p25_apy_cap_pct'] is not None else None,central_high_apy_usd=round(c*g['p75_apy_cap_pct']/100) if g['p75_apy_cap_pct'] is not None else None,term=t,total_usd=total,signing_bonus_usd=bonus,flat_annual_base_usd=base_charge,flat_annual_bonus_proration_usd=bonus_charge,flat_annual_cap_charge_usd=charge,signed_32_total_exceeded=total>2147483647,packed_total_exceeded=total>2621430000,packed_bonus_exceeded=bonus>1310710000 if bonus is not None else None,packed_base_slot0_exceeded=base_charge>655350000 if base_charge is not None else None,packed_bonus_slot0_exceeded=bonus_charge>327670000 if bonus_charge is not None else None,packed_current_annual_charge_exceeded=charge>1310710000 if charge is not None else None,confidence=g['confidence'],bonus_coverage_pct=g['bonus_coverage_pct'])
for g in groups:
    if g['n']>=8 and g['scope'] in ('disjoint_usage_core','overlapping_tackle_pool','overlapping_premium_view') or (g['position']=='QB' and g['scope'] in ('disjoint_usage_core','overlapping_premium_view') and g['n']>0 and g['role'] in ('established_usage','premium_pay_rank','rotation_usage','depth_usage')) or (g['position']=='ED' and g['scope']=='overlapping_premium_view' and g['cohort']=='all_comparable' and g['n']>=5):
        for y in (2026,2040,2055):targets.append(project(g,y,scenario='median cohort example' if g['n']>=8 else 'sparse descriptive example'))
qb=next(g for g in groups if g['position']=='QB' and g['cohort']=='all_comparable' and g['role']=='premium_pay_rank')
for term in (4,5):targets.append(project(qb,2055,term,'premium QB storage stress'))
write(out/'MaddenTestTargets.csv',targets)
print('TOTAL',len(events),'CORE',len(core),'EVIDENCE',len(evidence),'TARGETS',len(targets))
print('EXCLUSIONS',collections.Counter(e['comparison_status'] for e in events))
for g in groups:
    if g['scope'] in ('disjoint_usage_core','overlapping_tackle_pool','overlapping_premium_view') and g['n'] and (g['role']=='established_usage' or g['role']=='premium_pay_rank' or g['n']>=8):
        print(g['position'],g['cohort'],g['role'],g['n'],round(g['median_apy_cap_pct'],3),g['p25_apy_cap_pct'],g['p75_apy_cap_pct'],g['mode_integer_term'],g['bonus_verified_n'],g['bonus_target_cap_pct'],g['recent_2025_26_n'],g['recent_2025_26_median_cap_pct'])


# Check each annual base and bonus slot against the audit instead of assuming slot 0
# applies to every year. Use exact 10k-unit schedules and independent boundary tests.
limits={(r['run'],r['field']):int(r['storage_max_usd']) for r in read(args.evidence/'AuditedStorageLimits.csv')}
def split_units(total,n,first=None):
    if first is not None:return [first]+split_units(total-first,n-1)
    units=round(total/10000);avg,rem=divmod(units,n)
    return [(avg+(i<rem))*10000 for i in range(n)]
slot_rows=[]
for term in (4,5):
    stress=next(r for r in targets if r['scenario']=='premium QB storage stress' and r['term']==term)
    total=round(stress['total_usd']/10000)*10000;bonus=round(stress['signing_bonus_usd']/10000)*10000
    scenarios=[('flat',None,None)]
    if term==4:
        scenarios.extend([('base_slot_at_max',limits['wide','PSA0'],None),
                          ('base_slot_one_unit_over',limits['wide','PSA0']+10000,None),
                          ('bonus_slot_at_max',None,limits['wide','PSB0']),
                          ('bonus_slot_one_unit_over',None,limits['wide','PSB0']+10000)])
    for label,first_base,first_bonus in scenarios:
        bases=split_units(total-bonus,term,first_base)
        bonuses=split_units(bonus,term,first_bonus)
        assert sum(bases)+sum(bonuses)==total
        for slot,(base_value,bonus_value) in enumerate(zip(bases,bonuses)):
            base_field=f'PSA{slot}';bonus_field=f'PSB{slot}'
            slot_rows.append(dict(year=2055,term=term,scenario=label,slot=slot,base_field=base_field,base_usd=base_value,base_wide_max_usd=limits['wide',base_field],base_wide_exceeded=base_value>limits['wide',base_field],base_old_exceeded=base_value>limits['baseline',base_field],bonus_field=bonus_field,bonus_charge_usd=bonus_value,bonus_wide_max_usd=limits['wide',bonus_field],bonus_wide_exceeded=bonus_value>limits['wide',bonus_field],bonus_old_exceeded=bonus_value>limits['baseline',bonus_field],annual_charge_usd=base_value+bonus_value,annual_charge_wide_exceeded=base_value+bonus_value>limits['wide','PCSA'],total_usd=total,total_wide_exceeded=total>limits['wide','PTSA'],total_signed32_exceeded=total>2147483647,signing_bonus_usd=bonus,signing_bonus_wide_exceeded=bonus>limits['wide','PSBO']))
write(out/'AnnualSlotTests.csv',slot_rows)
print('Annual schedule test rows',len(slot_rows))
