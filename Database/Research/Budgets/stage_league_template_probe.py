"""Build exact-ish league save and an independent no-DLL template inheritance probe."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from stage_miami_cap_probe import edit_table, read
from build_roster import archive,member,rebuild,records,unpack
from db_reader import archive_layout,directory,need
from stage_salaries import patch_db
from stage_team_ratings import update_team

HERE=Path(__file__).resolve().parent
LOCAL=HERE.parents[2]/'Franchise/Budgets/Local'
PROBE=LOCAL/'LeagueTemplateProbe-2026'
BASE=LOCAL/'CapSweep-2026'/'CapSweepFix.fra'
CAP=301200000
def sha(blob):return sha256(blob).hexdigest()
def units(x):return (int(x)+5000)//10000
def run(game):
    ref=BASE.read_bytes()
    need(sha(ref)=='77f87fe4c9be786acce84d6da773ff1386ce9a4230d680655b820d33d67f0742','Test save baseline drift')
    arch=(game/'data0'/'DB_TEMPLATES.dat').read_bytes()
    need(sha(arch)=='67d63fe8464cfd82aea04bc1e466b29a6c22023ff5ea18dc457b6960db53cd56','Installed template differs from verified college baseline')
    team_names={r['TGID']:r['TSNA'] for r in records(ref,'TEAM') if r['TGID']<32}
    ledger={r['team']:r for r in read(LOCAL/'OpeningLedger-2026'/'OpeningLedger.csv')}
    benchmark={r['team']:r for r in read(LOCAL/'LeagueCapReconciliation-2026'/'LeagueCapAudit.csv')}
    source={int(r['pgid']):r for r in read(LOCAL/'OpeningLedger-2026'/'PlayerCharges.csv')}
    players={p['PGID']:p for p in records(ref,'PLAY') if p['TGID']<32}
    need(set(team_names.values())==set(ledger)==set(benchmark) and set(players)==set(source) and len(players)==1759,
         'Unexpected club or player coverage')
    edits=defaultdict(dict)
    exceptions=[]
    payroll=defaultdict(int)
    for i,p in players.items():
        r=source[i]
        need(p['PFNA']+' '+p['PLNA']==r['name'] and team_names[p['TGID']]==r['team']
             and p['PCSA']*10000==int(r['native_charge_usd']),f'Player identity drift {i}')
        n,left=p['PCON'],p['PCYL'];slot=n-left
        b=p[f'PSB{slot}']
        target=units(r['opening_charge_rounded_usd'])
        if target<=b:
            exceptions.append(dict(name=r['name'],team=r['team'],published_target_usd=target*10000,
                test_charge_usd=(b+1)*10000,reason='Preserve existing bonus and positive base'))
            target=b+1
        payroll[p['TGID']]+=target
        delta=p['PCSA']-target
        if not delta:continue
        fields={f'PSA{slot}':target-b,'PCSA':target}
        for j in range(slot):
            a=p[f'PSA{j}']; bp=p[f'PSB{j}']
            move=min(delta,16383-bp-a) if delta>=0 else -min(-delta,a-1)
            if move:fields[f'PSA{j}']=a+move
            delta-=move
        if delta:fields['PTSA']=p['PTSA']-delta
        need(0<target<=16383 and p['PSBO']<=fields.get('PTSA',p['PTSA'])<=65535,'Contract width limit')
        edits[tuple(sorted(fields))][i]=fields
    save=ref
    for keys,group in edits.items():save=patch_db(save,group,set(keys))
    bank={}
    audit=[]
    for gid,club in sorted(team_names.items()):
        dead=units(ledger[club]['current_dead_money_usd'])
        future=units(benchmark[club]['nfl_2027_dead_usd'])
        total=payroll[gid]+dead
        bank[gid]={'TCP0':dead,'TCP1':future,'TMSA':total}
        adjusted=units(ledger[club]['adjusted_cap_usd'])*10000
        audit.append(dict(team=club,payroll_usd=payroll[gid]*10000,dead_2026_usd=dead*10000,
            dead_2027_usd=future*10000,inclusive_payroll_usd=total*10000,
            flat_cap_room_usd=CAP-total*10000,adjusted_cap_room_usd=adjusted-total*10000))
    save=update_team(save,bank,True)
    need(records(save,'SLRI')[0]['SCAD']==CAP and records(save,'GOPT')==records(ref,'GOPT'),
         'League rules changed')
    for t in records(save,'TEAM'):
        if t['TGID'] in bank:
            need(all(t[k]==v for k,v in bank[t['TGID']].items()),'Save TEAM cap values differ')
    before={n:ref[s+4:e+4] for n,s,e in directory(ref)[1]}
    after={n:save[s+4:e+4] for n,s,e in directory(save)[1]}
    need(before.keys()==after.keys() and {n for n in before if before[n]!=after[n]}=={'PLAY','TEAM'},'Save has unrelated writes')
    # The roster TEAM schema has no TCP0/TCP1. Seed only the native
    # franchise TEAM table; test whether creation keeps or rebuilds it.
    stock=member(arch,3)
    t=unpack(stock)['TEAM']
    need(t.used==0 and t.cap>=32 and {'TCP0','TCP1','TMSA'}<=t.fields.keys(),'Unexpected franchise TEAM schema')
    rows=[]
    for r in records(ref,'TEAM'):
        if r['TGID'] in bank:
            row={k:r[k] for k in t.fields}
            # Use native pre-sweep payroll with the new penalty. The
            # executable still generates the playing contracts in this probe.
            values=bank[r['TGID']].copy()
            values['TMSA']=r['TMSA']-r['TCP0']+values['TCP0']
            rows.append(row|values)
    need(len(rows)==32 and len({r['TGID'] for r in rows})==32,'Incomplete template seed')
    seeded=rebuild(stock,{'TEAM':rows})
    p={n:stock[s+4:e+4] for n,s,e in directory(stock)[1]}
    q={n:seeded[s+4:e+4] for n,s,e in directory(seeded)[1]}
    need(p.keys()==q.keys() and {n for n in p if p[n]!=q[n]}=={'TEAM'},'Unexpected franchise template writes')
    template=archive(arch,{3:seeded})
    need(records(member(template,3),'TEAM')==rows,'Template did not round trip')
    need(all(member(template,i)==member(arch,i) for i in range(len(archive_layout(arch)[1])) if i!=3),'Unrelated member changed')
    PROBE.mkdir()
    (PROBE/'DB_TEMPLATES.dat').write_bytes(template)
    (PROBE/'LeagueCap26.fra').write_bytes(save)
    (PROBE/'receipt.json').write_text(json.dumps(dict(original_template_sha256=sha(arch),
        seeded_template_sha256=sha(template),league_save_sha256=sha(save),
        league_cap_usd=CAP,over_flat=sum(r['flat_cap_room_usd']<0 for r in audit),
        over_adjusted_model=sum(r['adjusted_cap_room_usd']<0 for r in audit),
        player_rows_changed=sum(map(len,edits.values())),template_team_rows=32),indent=2)+'\n')
    (PROBE/'cap-audit.json').write_text(json.dumps(dict(teams=audit,exceptions=exceptions),indent=2)+'\n')
    print((PROBE/'receipt.json').read_text())
if __name__=='__main__':
    run(Path(sys.argv[1]))
