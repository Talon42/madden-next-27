"""Opening INJ-only calibration, with read-only native roster verification."""
import argparse
import csv
from collections import Counter, defaultdict
import hashlib
import json
from math import log2
from pathlib import Path
import re
import unicodedata
from statistics import mean, pstdev
import sys

from derived import POSITIONS
from current_roster import read_pair, verify_pair, hashes

HERE = Path(__file__).resolve().parent
DATA = HERE.parent/'Database'/'Research'/'Rosters'/'Durability'
sys.path.insert(0, str(DATA))
from nfl_availability import team, position, n

WEIGHTS={2022:.65,2023:.8,2024:1.}
CENTER=79.5
POOLS={k:v for v,ks in {
 'RB':'HB FB RB','OL':'OL OT OG C LT LG RG RT','DL':'DL DE DT LE RE NT',
 'LB':'LB LOLB MLB ROLB ILB OLB','DB':'DB CB S FS SS','SPEC':'K P LS'
}.items() for k in ks.split()}
REGIONS={k:v for v,ks in {
 'head':'head concussion eye face nose jaw mouth teeth tooth','neck':'neck cervical stinger',
 'shoulder':'shoulder collarbone clavicle','torso':'abdomen abdominal rib ribs chest pectoral pec oblique sternum kidney hernia appendix appendicitis stomach',
 'back':'back spine lumbar','arm':'arm forearm biceps triceps elbow',
 'hand':'wrist hand finger thumb','hip':'hip hips groin pelvis glute','thigh':'hamstring quadricep quadriceps quad thigh',
 'knee':'knee acl mcl patella','lower_leg':'calf shin fibula tibia achilles leg','ankle':'ankle','foot':'foot feet heel toe'
}.items() for k in ks.split()}
IDS=('PGID','POID','TGID','PPOS','PFNA','PLNA')


def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def normalized_name(raw):
    return ''.join(c for c in unicodedata.normalize('NFKD',raw).casefold() if c.isalnum())


def physical_regions(raw):
    # Split a colleague's distinct body-region listings, but not words
    # mentioned in unstructured prose or explicitly nonmedical details.
    if not raw:
        return set()
    result=set()
    for segment in re.split(r'[,/;]',raw.lower()):
        text=re.sub(r'\[[^]]*\]|\([^)]*\)','',segment).strip()
        text=re.sub(r'^(third injury:\s*|left\s+|right\s+)','',text)
        text=re.sub(r'\s*-\s*(out|questionable)$','',text)
        if text in {'concussion protocol','gameday concussion protocol evaluation'}:
            text='concussion'
        words=[w for w in text.split() if w not in {'left','right'}]
        if words and all(w in REGIONS for w in words):
            result.update(REGIONS[w] for w in words)
    return result


def observed_onsets(stint):
    for i,(pos,regions,_) in sorted(stint.items()):
        prior=stint.get(i-1)
        if not prior or prior[2]<=0:
            yield pos,None,regions
        else:
            s=prior[2]
            yield pos,0 if s<16 else 1 if s<46 else 2,regions-prior[1]


def load_evidence(data=DATA/'Research Data',snap_cache=HERE/'Working Data'/'CareerStats'):
    """Return (GSIS keyed history, diagnostics, input hashes)."""
    sources={}
    def rows(path):
        sources[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
        return read(path)
    schedule=defaultdict(dict)
    for r in rows(data/'games.csv'):
        y,w=n(r['season']),n(r['week'])
        if r['game_type']=='REG' and y in WEIGHTS and r['home_score'] and r['away_score']:
            for t in (team(r['home_team']),team(r['away_team'])):
                schedule[y,t][w]=r['game_id']
    assert {y:sum(len(w) for (sy,_),w in schedule.items() if sy==y) for y in WEIGHTS}=={2022:542,2023:544,2024:544}
    history=defaultdict(Counter)
    diagnostics={}
    for y,weight in WEIGHTS.items():
        d=diagnostics[y]=Counter()
        games={t:w for (sy,t),w in schedule.items() if sy==y}
        index={(t,w):i for t,ws in games.items() for i,w in enumerate(sorted(ws))}
        snap_path=data/f'snap_counts_{y}.csv'
        sr=[r for r in rows(snap_path if snap_path.exists() else snap_cache/snap_path.name) if r['game_type']=='REG']
        assert {g for ws in games.values() for g in ws.values()}<={r['game_id'] for r in sr}
        snaps={(r['game_id'],r['pfr_player_id']):sum(n(r[k]) for k in ('offense_snaps','defense_snaps','st_snaps')) for r in sr}
        versions={}
        for r in rows(data/f'injuries_{y}.csv'):
            t,w,p=team(r['team']),n(r['week']),r['gsis_id']
            key=t,w,p
            if r['game_type']=='REG' and p and (t,w) in index:
                if key not in versions or r['date_modified']>versions[key]['date_modified']:
                    versions[key]=r
        reports={}
        for key,r in versions.items():
            labels=[r[f'{a}_{b}_injury'] for a in ('report','practice') for b in ('primary','secondary')]
            reports[key]=set().union(*(physical_regions(label) for label in labels))
            d['nonempty_fields_without_supported_region']+=sum(bool(label.strip()) and not physical_regions(label) for label in labels)
        eligible=defaultdict(set)
        for r in rows(data/f'roster_weekly_{y}.csv'):
            t,w,p=team(r['team']),n(r['week']),r['gsis_id']
            pfr=r['pfr_id']
            if r['game_type']!='REG' or not p or not pfr or (t,w) not in index: continue
            st,sub=r['status'],r['status_description_abbr']
            ir=st=='RES' and sub in {'R01','R48'}
            if not (ir or st in {'ACT','INA'} and sub in {'A01','I01','I02'}): continue
            s=snaps.get((games[t][w],pfr),0)
            if ir and s:
                d['ir_conflicting_snap']+=1
                continue
            pos=position(r)
            eligible[w,p].add((t,POOLS.get(pos,pos),s))
        stints=defaultdict(dict)
        for (w,p),opts in eligible.items():
            if len(opts)!=1:
                d['ambiguous_week_club']+=1
                continue
            t,pos,s=next(iter(opts))
            stints[p,t][index[t,w]]=pos,reports.get((t,w,p),set()),s
        cells=defaultdict(Counter)
        all_cells=defaultdict(Counter)
        exposure=defaultdict(Counter)
        for (p,_),stint in stints.items():
            h=history[p]
            for pos,bucket,regions in observed_onsets(stint):
                if bucket is None:
                    h['censored_listed_regions']+=len(regions)
                    continue
                count=len(regions)
                cell=pos,bucket
                cells[cell].update(games=1,episodes=count)
                all_cells[bucket].update(games=1,episodes=count)
                exposure[p][cell]+=1
                h.update(chances=1,episodes=count,weighted_episodes=weight*count)
                h['years_mask']|=1<<(y-2022)
                d.update(chances=1,episodes=count)
        d['players_measurable']=len(exposure)
        for p,counts in exposure.items():
            for (pos,bucket),g in counts.items():
                c,a=cells[pos,bucket],all_cells[bucket]
                rate=(c['episodes']+250*a['episodes']/a['games'])/(c['games']+250)
                history[p]['weighted_expected']+=weight*g*rate
    return history,diagnostics,sources


def evidence_delta(expected,observed):
    if not expected: return 0.
    return max(-4.,min(4.,-3.*log2((observed+2.)/(expected+2.))))


def calibrate(players,evidence):
    """players require PGID, PPOS, source_PINJ, GSIS_ID, starter. Preserves input keys."""
    assert len(players)==len({p['PGID'] for p in players})
    ids=[p['GSIS_ID'] for p in players if p['GSIS_ID']]
    assert len(ids)==len(set(ids)), 'Duplicate NFL identity'
    assert all(0<=p['source_PINJ']<=99 for p in players)
    st=defaultdict(list)
    for p in players:
        if p['starter']:
            pos=POSITIONS[p['PPOS']]
            st[POOLS.get(pos,pos)].append(p['source_PINJ'])
    league=mean(x for vs in st.values() for x in vs)
    work=[]
    for p in players:
        pos=POSITIONS[p['PPOS']]
        pool=POOLS.get(pos,pos)
        vals=st[pool]
        base=(sum(vals)+16*league)/(len(vals)+16)
        h=evidence.get(p['GSIS_ID'],{})
        exp,obs=h.get('weighted_expected',0.),h.get('weighted_episodes',0.)
        d=evidence_delta(exp,obs)
        work.append((p,pool,CENTER+.90*(p['source_PINJ']-base),d,h,exp,obs))
    offset=CENTER-mean(x+d for p,_,x,d,*_ in work if p['starter'])
    def r(x): return max(0,min(99,int(x+.5)))
    output=[]
    for p,pool,x,d,h,exp,obs in work:
        opp=h.get('chances',0)
        years=h.get('years_mask',0).bit_count()
        output.append(dict(p,proposed_PINJ=r(x+d+offset),prior_only_PINJ=r(x+offset),
            measured_games=opp,observed_seasons=years,observed_episodes=h.get('episodes',0),
            weighted_episodes=round(obs,3),weighted_expected=round(exp,3),
            censored_listed_regions=h.get('censored_listed_regions',0),
            evidence_adjustment=round(d,3),source_pool=pool,
            confidence='established_proxy' if opp>=24 and years>=2 else 'limited_proxy' if opp else 'prior_only',
            fallback='' if opp else 'no_comparable_exposure' if p['GSIS_ID'] else 'no_verified_identity'))
    return output


def opening(install,identity,source,refined):
    pair=read_pair(install/'data0')
    _,clubs,charts=verify_pair(pair)
    ids={int(r['PGID']):r for r in read(identity)}
    links={int(r['PGID']):r for r in read(refined)}
    sources={r['PGID']:r for r in read(source)}
    first={(c['TGID'],c['PPOS'],c['PGID']) for rows in charts.values() for c in rows if c['ddep']==0}
    out=[]
    for p in sorted((p for k, rows in clubs.items() if k in range(1,33) or k==1009 for p in rows),key=lambda p:p['PGID']):
        pgid=p['PGID']
        i=ids[pgid]
        assert all(str(p[k])==i[k] for k in ('PGID','POID','PFNA','PLNA'))
        link=links.get(pgid,{})
        src=sources.get(link.get('SourcePGID'),{})
        live=normalized_name(p['PFNA']+' '+p['PLNA'])
        name=normalized_name(link.get('Name',''))
        srcname=normalized_name(src.get('PFNA','')+' '+src.get('PLNA',''))
        assert (src and name and srcname==name
                and all(normalized_name(src[k]).startswith(normalized_name(p[k])) for k in ('PFNA','PLNA'))), (pgid,live,srcname)
        assert int(src['PINJ'])==int(link['raw_PINJ'])
        out.append(dict({k:p[k] for k in IDS},roster_name=p['PFNA']+' '+p['PLNA'],
            position=POSITIONS[p['PPOS']],old_PINJ=p['PINJ'],
            source_PINJ=int(src['PINJ']), prior_source='original_madden27',
            GSIS_ID=i['GSIS_ID'],starter=p['TGID'] in range(1,33) and (p['TGID'],p['PPOS'],pgid) in first))
    return out,hashes(pair)


def summary(rows):
    old,new,src=([r[f] for r in rows] for f in ('old_PINJ','proposed_PINJ','source_PINJ'))
    def band(x): return '<60' if x<60 else '60-69' if x<70 else '70-79' if x<80 else '80-89' if x<90 else '90+'
    def dist(x): return dict(mean=round(mean(x),3),sd=round(pstdev(x),3),min=min(x),max=max(x),bands=Counter(map(band,x)))
    return dict(rows=len(rows),changed=sum(a!=b for a,b in zip(old,new)),old=dist(old),new=dist(new),source=dist(src),
                confidence=Counter(r['confidence'] for r in rows),prior=Counter(r['prior_source'] for r in rows))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--install',type=Path,default=HERE.parent.parent/'MaddenNext27')
    p.add_argument('--out',type=Path,default=HERE/'Working Data'/'Durability')
    p.add_argument('--identity',type=Path,default=HERE/'Working Data'/'CareerStats'/'opening_identity_crosswalk.csv')
    p.add_argument('--source',type=Path,default=HERE/'Working Data'/'M27'/'PLAY.csv')
    p.add_argument('--refined',type=Path,default=DATA.parent/'Calibration'/'Refined'/'players.csv')
    a=p.parse_args()
    players, baseline=opening(a.install,a.identity,a.source,a.refined)
    h,d,inputs=load_evidence()
    result=calibrate(players,h)
    cohort=dict(all=summary(result),starter=summary([r for r in result if r['starter']]))
    report=dict(archive_baseline=baseline,source_diagnostics=d,source_sha256=inputs,cohort=cohort,
        position={pos:summary([r for r in result if r['position']==pos]) for pos in POSITIONS})
    assert 79<=cohort['starter']['new']['mean']<=80
    a.out.mkdir(parents=True,exist_ok=True)
    with (a.out/'injury_rating_dry_run.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,list(result[0]))
        w.writeheader()
        w.writerows(result)
    (a.out/'injury_rating_dry_run.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps(cohort,indent=2))


if __name__=='__main__':
    main()
