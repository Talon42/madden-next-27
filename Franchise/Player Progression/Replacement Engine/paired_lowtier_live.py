"""Read-only targeted Trial70/65 matched-state live comparison.
Uses the existing paired simulator plan, checkpoint hashes, progression ledger
binding and exact composite career identity. No game or save changes.
"""
import argparse,collections as C,hashlib,json,re,sys
from pathlib import Path
from statistics import mean
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Simulator/Tools'))
import paired_experiment as P
G=P.GROUPS
FIELDS='PGID POID PFNA PLNA PHGT PCOL PAGE PYRP TGID PPOS POVR'.split()
BANDS=(0,40,50,60,65,70,75,80,85,90,95,99,100)
def identity(z,y):
    return tuple(z[k] for k in ('PGID','POID','PFNA','PLNA','PHGT','PCOL'))+(y-z['PAGE'],y-z['PYRP'])
def players(raw):
    phase=P.full.phase(raw);y=phase['SEYR']
    ents={k:(a,b) for k,a,b in P.sim.directory(raw)[1]}
    table=P.sim.read_table(raw,*ents['PLAY']);out={}
    for z in P.sim.active_records(raw,table,FIELDS,'PLAY'):
        k=identity(z,y)
        if k in out:raise ValueError('Duplicate exact composite career identity')
        out[k]=z
    return out,y
def club(z):return 0<=z['TGID']<32
def field_players(z):return club(z) and 0<=z['PPOS']<19 and z['PPOS']!=2
def eligible(z):return field_players(z) and z['PAGE']<=25 and 0<=z['PYRP']<=3 and 60<=z['POVR']<=64
def group(z):return G[z['PPOS']]
def outcome(z,v):
    if v is None:return 'unobserved_identity'
    if v['TGID']==1009:return 'signable_FA'
    if v['TGID']==1014:return 'inactive'
    if not club(v):return 'other_nonclub'
    if group(v)!=group(z):return 'club_other_group'
    r=v['POVR']
    if r<60:return 'club_same_below60'
    if r<=64:return 'club_same60_64'
    if r<=69:return 'club_same65_69'
    if r<=74:return 'club_same70_74'
    return 'club_same75plus'
def classify(cohort,after):
    out={}
    for key,z in cohort.items():
        v=after.get(key);o=outcome(z,v)
        same=o.startswith('club_same')
        out[key]={'category':o,'exact65_69':o=='club_same65_69','ge65':same and v['POVR']>=65,
                  'ge75':same and v['POVR']>=75,'ge85':same and v['POVR']>=85,'ge90':same and v['POVR']>=90,
                  'club_any':v is not None and club(v),
                  'matched_ovr_delta':v['POVR']-z['POVR'] if v is not None else None}
    return out
def flow_summary(cohort,out):
    result={}
    groups={'ALL':set(cohort),'QB':{k for k,z in cohort.items() if group(z)=='QB'},'non_QB':{k for k,z in cohort.items() if group(z)!='QB'}}
    for pos in sorted(set(group(z) for z in cohort.values())):
        groups[pos]={k for k,z in cohort.items() if group(z)==pos}
    categories=('unobserved_identity','signable_FA','inactive','other_nonclub','club_other_group','club_same_below60','club_same60_64','club_same65_69','club_same70_74','club_same75plus')
    for name,keys in groups.items():
        total=len(keys);vals=[out[k] for k in keys]
        counts=C.Counter(q['category'] for q in vals)
        d={k:int(counts[k]) for k in categories}
        for k in ('exact65_69','ge65','ge75','ge85','ge90','club_any'):d[k]=sum(q[k] for q in vals)
        assert sum(d[k] for k in categories)==total
        result[name]={'starting_n':total,'counts':d,'pct_all_starting':{k:100*v/total if total else None for k,v in d.items()},
                      'matched_mean_ovr_delta':mean([q['matched_ovr_delta'] for q in vals if q['matched_ovr_delta'] is not None]) if any(q['matched_ovr_delta'] is not None for q in vals) else None}
    return result
def roster_summary(pl):
    field=[z for z in pl.values() if field_players(z)]
    qb=[z for z in field if z['PPOS']==0]
    def summarize(rows,normalize=False):
        n=len(rows);ov=[z['POVR'] for z in rows];age=[z['PAGE'] for z in rows]
        d={'n':n,'mean_age':mean(age) if n else None,'mean_ovr':mean(ov) if n else None}
        for lo,hi in zip(BANDS[:-1],BANDS[1:]):
            k=f'band_{lo}_{hi-1}';num=sum(lo<=v<hi for v in ov);d[k]=num;d[k+'_pct']=100*num/n if n else None
        for t in (65,75,80,85,90,95,99):
            cohort=[z for z in rows if z['POVR']>=t];num=len(cohort);d[f'ge{t}']=num;d[f'ge{t}_pct']=100*num/n if n else None
            d[f'ge{t}_age']=mean([z['PAGE'] for z in cohort]) if num else None
            d[f'ge{t}_under28']=sum(z['PAGE']<28 for z in cohort)
            if normalize:d[f'ge{t}_norm1695']=1695*num/n if n else None
        d['65_79']=sum(65<=v<=79 for v in ov)
        return d
    return {'position_players':summarize(field,True),'QB':summarize(qb),'non_QB':summarize([z for z in field if z['PPOS']!=0]),
            'K':summarize([z for z in pl.values() if club(z) and z['PPOS']==19]),
            'P':summarize([z for z in pl.values() if club(z) and z['PPOS']==20]),
            'signable_FA':summarize([z for z in pl.values() if z['TGID']==1009 and 0<=z['PPOS']<19 and z['PPOS']!=2])}
def number_delta(a,b):
    return {k:b[k]-v for k,v in a.items() if isinstance(v,(int,float)) and isinstance(b.get(k),(int,float))}
def delta_pair(cohort,p,c):
    pp=flow_summary(cohort,p);cc=flow_summary(cohort,c);out={}
    for name in pp:
        if name=='ALL':keys=cohort
        elif name=='non_QB':keys={k for k,z in cohort.items() if group(z)!='QB'}
        else:keys={k for k,z in cohort.items() if group(z)==name}
        out[name]={'count_challenger_minus_parent':number_delta(pp[name]['counts'],cc[name]['counts']),
                   'pp_challenger_minus_parent':number_delta(pp[name]['pct_all_starting'],cc[name]['pct_all_starting']),
                   'discordant_exact65_69':{'parent_only':sum(p[k]['exact65_69'] and not c[k]['exact65_69'] for k in keys),
                                            'challenger_only':sum(c[k]['exact65_69'] and not p[k]['exact65_69'] for k in keys)},
                   'discordant_ge65':{'parent_only':sum(p[k]['ge65'] and not c[k]['ge65'] for k in keys),
                                      'challenger_only':sum(c[k]['ge65'] and not p[k]['ge65'] for k in keys)}}
    return out
def read_arm(plan,path,arm):
    branch=plan['arms'][arm];run=P.RUNS/branch['run'];cfgp=run/'run.json';statep=run/'state.json'
    if not cfgp.exists():return {},{'status':'not started','pause_files':[]}
    cfg,state=P.stable_json(cfgp),P.stable_json(statep);P.guard_cfg(cfg,plan,path,arm,resume=True)
    folder=P.sim.archive_directory(run,cfg);out={}
    for name,digest in state.get('checkpoint_hashes',{}).items():
        m=re.fullmatch(r'(Camp|Pre|Reg|Post|RFA|ReSign|BeforeFA|AfterFA)(\d{4})',name)
        if not m:raise ValueError('Unexpected checkpoint '+name)
        tag,display=m.groups();y=int(display)-plan['display_base']
        if not plan['seed']['year']<=y<plan['seed']['year']+2:raise ValueError('Unexpected checkpoint year '+name)
        save=P.regular_file(folder/(name+'.fra'));raw=P.sim.stable_read(save)
        if P.sim.sha(raw)!=digest:raise ValueError('Save hash mismatch '+name)
        comp=P.sim.stable_read(P.regular_file(P.full.progression_path(save)))
        if not P.full._valid_progression_ledger(comp,P.full._progression_save_hash(raw),plan['seed']['ledger_version'].encode('ascii')+b'\0'):
            raise ValueError('Checkpoint ledger mismatch '+name)
        if tag not in ('Camp','Reg','Post'):continue
        pl,year=players(raw)
        if year!=y:raise ValueError('Save year does not match '+name)
        out[name]={'players':pl,'save_sha256':digest,'ledger_sha256':P.sim.sha(comp),'stock':roster_summary(pl)}
    return out,{'status':state['step'],'cursor':state.get('cursor'),'flagged':state.get('flagged'),'pause_files':sorted(p.name for p in run.glob('pause-*.json')),
                'verified_checkpoints':sorted(out),'journal_sha256':P.hash_file(statep)}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--plan',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    out=args.output.resolve()
    if not out.is_relative_to(P.ROOT) or out.exists() or not out.parent.exists():raise ValueError('New report path under Madden project required')
    plan,path=P.load_plan(args.plan);seed=P.regular_file(Path(plan['seed_path']));raw=P.sim.stable_read(seed)
    if P.sim.sha(raw)!=plan['seed']['sha256']:raise ValueError('Shared seed hash mismatch')
    initial,y=players(raw)
    if y!=plan['seed']['year']:raise ValueError('Unexpected initial season year')
    cohort={k:z for k,z in initial.items() if eligible(z)}
    # Exact cohort is the shared pretreatment seed, not a treatment-affected
    # regular-season save. No omission of unsigned/disappeared careers.
    arms={};status={}
    for arm in P.ARM_NAMES:arms[arm],status[arm]=read_arm(plan,path,arm)
    paired={};single={};common=sorted(set(arms['parent'])&set(arms['challenger']),key=lambda v:(int(v[-4:]),{'Camp':0,'Reg':1,'Post':2}[v[:-4]]))
    for label in common:
        a,b=[arms[arm][label] for arm in P.ARM_NAMES]
        pa,ca=classify(cohort,a['players']),classify(cohort,b['players'])
        paired[label]={'initial_cohort_parent':flow_summary(cohort,pa),'initial_cohort_challenger':flow_summary(cohort,ca),'paired_delta':delta_pair(cohort,pa,ca),
                       'stock_parent':a['stock'],'stock_challenger':b['stock'],
                       'stock_delta':{k:number_delta(a['stock'][k],b['stock'][k]) for k in a['stock']},
                       'save_sha256':{'parent':a['save_sha256'],'challenger':b['save_sha256']},'ledger_sha256':{'parent':a['ledger_sha256'],'challenger':b['ledger_sha256']}}
    for arm in P.ARM_NAMES:
        single[arm]={label:{'initial_cohort':flow_summary(cohort,classify(cohort,z['players'])),'stock':z['stock'],'save_sha256':z['save_sha256'],'ledger_sha256':z['ledger_sha256']}
                     for label,z in arms[arm].items() if label not in common}
    syear=plan['display_base']+y;primary=f'Reg{syear+1}'
    result={'plan':str(path),'plan_sha256':P.hash_file(path),'mode':plan['mode'],'seed_year':syear,'seed_sha256':plan['seed']['sha256'],
       'cohort_definition':'Pretreatment shared Camp initial club OVR60-64, age<=25 pro0-3, natural non-specialist positions. Exact PGID/POID/name/height/college + birth/entry game-season identity. Same merged position on next club.',
       'primary_checkpoint':primary,'primary_transition':'YOUNG60-64_club_to65-69_ageLE25_proLE3','primary_target_effect_pp':3.0,
       'primary_matched_available':primary in paired,'annual_rollover_checkpoint':f'Camp{syear+1}','annual_rollover_matched_available':f'Camp{syear+1}' in paired,'complete_pair':all(status[x]['status']=='complete' for x in P.ARM_NAMES),
       'interpretation':'One matched-state research pair, native RNG is not proven common. This is not a full long-run audit or promotion test. Primary next Week1 only; Post final is supplemental, not another year-end rollover. Disappearance is not proven retirement. Missing endpoint cannot be inferred as zero or compared to a different phase. No salary/cap assessment. Report club ages, not full season participant ages.',
       'status':status,'arms':{k:{'calibration':v['calibration'],'offline_sha256':v['offline_sha256'],'runtime_sha256':v['runtime_pins']['MaddenMods.dll']} for k,v in plan['arms'].items()},'starting_cohort':flow_summary(cohort,classify(cohort,initial)),'seed_stock':roster_summary(initial),
       'paired_checkpoints':paired,'unpaired_available_checkpoints':single}
    out.write_text(json.dumps(result,indent=2,allow_nan=False))
    print('Initial cohort',len(cohort),'paired',common,'primary',primary,primary in paired,'status',status,flush=True)
if __name__=='__main__':main()
