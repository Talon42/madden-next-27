"""Build a fresh 2026 cap-audit franchise from the verified opening control."""
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'Rosters'))
from build_roster import records
from current_roster import CURRENT, CLUBS, FA, verify_pair, read_pair
from db_reader import need
from stage_salaries import patch_db
from stage_team_ratings import update_team

LOCAL=HERE/'Local'
AUDIT=LOCAL/'OpeningCapAudit-2026'
SR=ROOT/'Rosters'/'Local'/'SalaryResearch'
CONTROL='70487eb27d3a3533bd9035c11151af7d2dc8a470f100c9f77c03be713e5cfd17'
CAP,RESERVE=30120,400
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,data):
    with p.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
def units(number):return (int(number)+5000)//10000

def stage():
    out=LOCAL/'CapSweep-2026'
    need(not out.exists(),'Use an empty output directory')
    src=(AUDIT/'WaddleProbe'/'WaddleCtrl.fra').read_bytes()
    need(sha(src)==CONTROL,'Opening control differs')
    players={p['PGID']:p for p in records(src,'PLAY')}
    teams={t['TGID']:t for t in records(src,'TEAM') if t['TGID']<32}
    need(len(teams)==32 and all(t['TCP0']==0 for t in teams.values()),'Expected penalty-free control')
    need(records(src,'SEAI')[0]['SEYR']==0 and records(src,'SLRI')[0]['SCAD']==CAP*10000,'Wrong season or cap')
    edits={}; log=[]
    def club(x):return teams[x['TGID']]['TSNA']
    def name(x):return x['PFNA']+' '+x['PLNA']
    def bases(x,k='PSA'):return [x[k+str(i)] for i in range(x['PCON'])]
    def commit(x,bs,bonus,why,keep_headline=False):
        n,left=x['PCON'],x['PCYL']
        need(len(bs)==len(bonus)==n and 1<=left<=n<=7,'Invalid term')
        need(all(0<=b and 0<a and a+b<=16383 for a,b in zip(bs,bonus,strict=True)),'Invalid yearly pay')
        before={k:v for k,v in edits.get(x['PGID'],{}).items()}
        slot=n-left
        now=bs[slot]+bonus[slot]
        total=x['PTSA'] if keep_headline else sum(bs)+sum(bonus)
        delta={'PCSA':now,'PTSA':total,'PSBO':sum(bonus)}
        need(0<total<=65535 and delta['PSBO']<=8191,'Headline or bonus overflow')
        delta.update({f'PSA{i}':a for i,a in enumerate(bs)})
        delta.update({f'PSB{i}':b for i,b in enumerate(bonus)})
        need(not before or why=='opening injury reserve','Conflicting player corrections')
        edits[x['PGID']]=delta
        log.append(dict(team=club(x),pgid=x['PGID'],name=name(x),reason=why,
                        old_charge_usd=10000*(before.get('PCSA',x['PCSA'])),new_charge_usd=10000*now,
                        term=n,remaining=left,old_slots=' '.join(map(str,[a+b for a,b in zip(bases(x),bases(x,'PSB'))])),
                        new_slots=' '.join(map(str,[a+b for a,b in zip(bs,bonus)])),
                        headline_before_usd=x['PTSA']*10000,headline_after_usd=total*10000))
    for a in json.loads((AUDIT/'CandidateCurves.json').read_text()):
        x=players[a['native_pgid']]
        need(name(x)==a['name'] and club(x)==a['team'] and bases(x)==a['old_bases'] and
             bases(x,'PSB')==a['bonus_slots'] and x['PTSA']*10000==a['total_usd'],'Unverified annual schedule')
        commit(x,a['new_bases'],a['bonus_slots'],'source schedule; original total and bonus retained',True)
    _, groups, _=verify_pair(read_pair(CURRENT))
    teaminfo={t['TGID']:t['TSNA'] for t in records((CURRENT/'MaddenNext27.ros').read_bytes(),'TEAM') if t['TGID'] in CLUBS}
    opening={(club(x),name(x).casefold().replace('.','')):x for x in players.values() if x['TGID'] in teams}
    source={int(r['PGID']):r for r in read(SR/'players.csv')}
    seasons=defaultdict(list)
    for r in read(SR/'seasons.csv'):seasons[int(r['PGID']),int(r['year'])].append(r)
    pinned_exceptions=set()
    for r in read(AUDIT/'VerifiedChargeExceptions.csv'):
        x=opening[r['team'],r['player'].casefold().replace('.','')]
        sid=int(r['pgid']); n,left=x['PCON'],x['PCYL']; slot=n-left
        current=units(r['rounded_usd'])
        need(x['PCSA']*10000==int(r['madden_charge_usd']) and x['PGID'] not in edits,'Exception baseline differs')
        b=bases(x,'PSB'); bs=bases(x); bs[slot]=current-b[slot]
        why='verified incoming/2026 cap charge; native future retained where unverified'
        for i in range(1,left):
            row=seasons[sid,2026+i]
            if len(row)==1 and row[0]['season_team']==source[sid]['team'] and int(row[0]['cash_paid'] or 0)>0:
                charge=units(row[0]['cap_number'])
                if b[slot+i]<charge<=16383:
                    bs[slot+i]=charge-b[slot+i]
        keep=False
        if sid==14833:
            need(x['PTSA']==8475 and x['PSBO']==0 and (n,left)==(3,3),'Waddle fixture drift')
            bs=[488,2708,3046]
            why='validated Waddle split; retain $84.75M headline separately'
            keep=True
        # Keep the signed headline where the corrected playing slots and
        # unchanged bonus fit alongside bounded elapsed slots. Do not push
        # old cap charges into future seasons just to reconcile a headline.
        if not keep and slot and sid!=1758:
            remainder=x['PTSA']-sum(b)-sum(bs[slot:])
            if slot<=remainder<=slot*16383:
                past=bs[:slot]
                d=remainder-sum(past)
                for i in range(slot):
                    mv=min(d,16383-b[i]-past[i]) if d>=0 else -min(-d,past[i]-1)
                    past[i]+=mv;d-=mv
                if not d:
                    bs=past+bs[slot:]
                    keep=True
        commit(x,bs,b,why,keep)
        pinned_exceptions.add(x['PGID'])
    penalties={t:0 for t in teams}
    penalties[next(t for t,v in teams.items() if v['TSNA']=='MIA')]=2323
    by_team=defaultdict(list)
    for p in players.values():
        if p['TGID'] in teams:by_team[p['TGID']].append(p)
    mins={(r['team'],r['name'].casefold().replace('.','')):units(r['minimum_usd']) for r in read(SR/'scenario.csv')}
    audit=[]
    for tid,t in sorted(teams.items(),key=lambda x:x[1]['TSNA']):
        roster=by_team[tid]
        need(sum(p['PCSA'] for p in roster)==t['TMSA'],'Mismatched original team payroll')
        def effective(p):return p|edits.get(p['PGID'],{})
        corrected=sum(effective(p)['PCSA'] for p in roster)
        needed=max(0,corrected+penalties[tid]+RESERVE-CAP)
        if needed:
            need(needed<=400,'Unexpected remaining deficit; no automatic blanket cuts')
            options=[]
            for base in roster:
                x=effective(base); slot=x['PCON']-x['PCYL']
                if x['PCYL']<2 or base['PGID'] in pinned_exceptions or base['PGID'] in edits:continue
                floor=mins.get((source_team(t['TSNA']),name(x).casefold().replace('.','')))
                if floor is None:continue
                a,b=bases(x),bases(x,'PSB')
                room=min(a[slot]-floor,16383-a[slot+1]-b[slot+1],a[slot]//5)
                if room>=needed:options.append((room,x['PGID'],base,a,b,slot))
            need(options,'No bounded deferral at '+t['TSNA'])
            _,_,base,a,b,slot=max(options)
            a[slot]-=needed;a[slot+1]+=needed
            commit(base,a,b,'opening injury reserve',True)
        final=sum(effective(p)['PCSA'] for p in roster)
        charges=lambda i: sum((bases(effective(p))[p['PCON']-p['PCYL']+i]+bases(effective(p),'PSB')[p['PCON']-p['PCYL']+i]) for p in roster if p['PCYL']>i)
        need(final==charges(0) and CAP-final-penalties[tid]>=RESERVE,'Not cap compliant')
        audit.append(dict(team=t['TSNA'],before_room_usd=(CAP-t['TMSA'])*10000,
                     verified_adjustments_room_usd=(CAP-corrected-penalties[tid])*10000,
                     reserve_shift_usd=needed*10000,after_room_usd=(CAP-final-penalties[tid])*10000,
                     playing_payroll_usd=final*10000,dead_money_usd=penalties[tid]*10000,
                     committed_2027_usd=charges(1)*10000,team_id=tid))
    # Keep the confirmed modern school values in this new fixture. Match them
    # within club and validate every NFL identity before touching annual fields.
    school={}
    current={(teaminfo[tid],name(p)):p for tid in CLUBS for p in groups[tid]}
    need(len(current)==1759,'Uncertain active player college join')
    for tid,roster in by_team.items():
        for p in roster:
            c=current[club(p),name(p)]
            need(all(p[k]==c[k] for k in ('PCON','PCYL','PTSA','PSBO')),'Current contract differs from opening fixture')
            if c['PCOL']!=p['PCOL']:school[p['PGID']]={'PCOL':c['PCOL']}
    free={name(p):p for p in groups[FA]}
    if len(free)==len(groups[FA]):
        for p in players.values():
            c=free.get(name(p))
            if p['TGID']==FA and c and c['PCOL']!=p['PCOL']:school[p['PGID']]={'PCOL':c['PCOL']}
    data=patch_db(src,school,{'PCOL'})
    buckets=defaultdict(dict)
    for pid,fields in edits.items():buckets[tuple(sorted(fields))][pid]=fields
    for keys,group in buckets.items():data=patch_db(data,group,set(keys))
    team_fields={r['team_id']:{'TMSA':(r['playing_payroll_usd']+r['dead_money_usd'])//10000,'TCP0':r['dead_money_usd']//10000} for r in audit}
    data=update_team(data,team_fields,True)
    final={p['PGID']:p for p in records(data,'PLAY')}
    need(final=={i:p|edits.get(i,{})|school.get(i,{}) for i,p in players.items()},'PLAY differs beyond allowed edits')
    native_team=records(src,'TEAM')
    need(records(data,'TEAM')==[t|team_fields.get(t['TGID'],{}) for t in native_team],'Unexpected TEAM change')
    from db_reader import directory
    old={n:src[s+4:e+4] for n,s,e in directory(src)[1]}
    new={n:data[s+4:e+4] for n,s,e in directory(data)[1]}
    need(old.keys()==new.keys() and all(old[n]==new[n] for n in old if n not in {'PLAY','TEAM'}),'Non-target table changed')
    out.mkdir()
    (out/'CapSweep26.fra').write_bytes(data)
    write(out/'teams.csv',audit);write(out/'players.csv',log)
    rep=dict(baseline=CONTROL,candidate=sha(data),initial_over_cap=sum(r['before_room_usd']<0 for r in audit),
        final_over_cap=sum(r['after_room_usd']<0 for r in audit),player_contracts=len(edits),new_college_fields=len(school),
        reserve_teams=[r['team'] for r in audit if r['reserve_shift_usd']],minimum_room_usd=min(r['after_room_usd'] for r in audit))
    (out/'receipt.json').write_text(json.dumps(rep,indent=2)+'\n')
    print(json.dumps(rep,indent=2))
    for r in sorted(audit,key=lambda x:x['after_room_usd'])[:12]:print(r['team'],r['before_room_usd'],r['after_room_usd'],r['reserve_shift_usd'])
def source_team(tsna):
    return dict(ARI='Cardinals',ATL='Falcons',BAL='Ravens',BUF='Bills',CAR='Panthers',
          CHI='Bears',CIN='Bengals',CLE='Browns',DAL='Cowboys',DEN='Broncos',DET='Lions',
          GB='Packers',HOU='Texans',IND='Colts',JAX='Jaguars',KC='Chiefs',MIA='Dolphins',MIN='Vikings',
          NE='Patriots',NO='Saints',NYG='Giants',NYJ='Jets',OAK='Raiders',PHI='Eagles',PIT='Steelers',
          SD='Chargers',SEA='Seahawks',SF='49ers',STL='Rams',TB='Buccaneers',TEN='Titans',WAS='Commanders')[tsna]
if __name__=='__main__':stage()
