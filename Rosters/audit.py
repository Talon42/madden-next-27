import re,csv
from pathlib import Path
root=Path('Working Data/amp/MaddenEditor/Core/Record')
sources=dict(zip('PLAY TEAM COCH CITY STAD TUNI DCHT INJY PORC PCDE PCOF PCKI PCKP PCOL PSDE PSOF PSKI PSKP PSOL PSNG TSSE'.split(),'PlayerRecord TeamRecord CoachRecord CityRecord StadiumRecord UniformRecord DepthChartRecord InjuryRecord OverallRecord CareerStatsDefenseRecord CareerStatsOffenseRecord CareerPuntKickRecord CareerPKReturnRecord CareerStatsOffensiveLineRecord SeasonStatsDefenseRecord SeasonStatsOffenseRecord SeasonPuntKickRecord SeasonPKReturnRecord SeasonStatsOffensiveLineRecord SeasonGamesPlayedRecord SeasonStatsTeamRecord'.split()))
import struct
from collections import Counter

sources.update(PCNG='CareerGamesPlayedRecord',PICO='GameOptionRecord',PLAB='FRAPlayBooks',SAYR='SalaryCapIncrease')
refs={}
for t,name in sources.items():
 path=next(root.rglob(name+'.cs'))
 for key,code in re.findall(r'^\s*(?:public|private|protected|internal)\s+(?:const|static readonly) string (\w+)\s*=\s*"(\w{4})"',path.read_text(errors='replace'),re.M):
  refs[t,code]=key
refs['PLAY','PMOR']='MORALE'
for pair in list(refs):
    if refs[pair].upper()==pair[1].upper():
        del refs[pair]

# Independent source claims and conflicts. Do not import later game enums.
notes={
'PTEN':('Player tendency','Attributes','QB examples: Manning 0, Vick 1, Pennington 2. Position-specific.'),
'PJER':('Jersey sleeve style','Equipment','All 2,009 NFL/FA rows = 1. No variant validated.'),
'PMUS':('Muscle option','Appearance','0/1/2. Separate from PUTS and muscle sliders.'),
'PCEL':('Celebration frequency','Behavior','Operation Sports and tentative Amp comment. Not a proven percentage.'),
'PUCL':('Signature celebration selector','Behavior','Hypothesis. Only 35 nonzero NFL/FA rows. All have PCEL >= 55. Bettis 25, Johnson 24.'),
'PSTM':('Sleeve temperature threshold','Equipment','Tentative Amp comment. Values cluster on multiples of five. Units unverified.'),
'PLHY':('Last healthy year offset','Status','Tentative Amp comment. Raw 33 = signed -31 throughout NFL/FA. Possible sentinel.'),
'PLPL':('','Status','100 throughout NFL/FA. Popularity and progression theories lack discriminating evidence.'),
'PVCO':('Previous contract length','Contract','Equals PCON in stock NFL/FA. Previous meaning from Amp.'),
'PVSB':('Previous signing bonus','Contract','Equals PSBO in stock NFL/FA. Previous meaning from Amp.'),
'PVTS':('Previous total salary','Contract','Equals PTSA in stock NFL/FA. Previous meaning from Amp.'),
'POID':('Original player ID / NFL ID','Database','Equals PGID in stock NFL/FA. Keep both keys.'),
'PMOR':('Player morale','Status','Amp reuses this for right sleeve in 2019. Retain older interpretation.'),
}
conflicts={
'PLTH':'Left knee brace vs thigh','PRTH':'Right knee brace vs thigh',
'PGSL':'Grass sleeves vs left sleeves','PTSL':'Turf sleeves vs temperature sleeves',
'PMGS':'Rear muscle vs rear fat','PMTS':'Waist vs body weight slider',
**{k:'PS2 turf equipment vs Amp team equipment' for k in 'TLHA TRHA TLEL TREL TLWR TRWR'.split()}}
manual={
'PLAB':{'PI34':'3-4 defense flag','BNAM':'Playbook name','BGID':'Playbook ID','BORD':'Playbook order','BOFF':'Offensive playbook flag'},
'PLML CCML':{'CLRF':'Referenced statistic code','STVL':'Stat threshold','MLTY':'Milestone type','PLML':'Player milestone ID','CCML':'Coach milestone ID'},
'PIRA':{'PGIJ':'Injury parameter','SEWN':'Season week'},
'PLRP':{'PAGE':'Position age threshold','RERA':'Retirement parameter'},
'PLPS POSG DRPS':{'PORI':'Unit (0 offense, 1 defense, 2 specialists)','PPGR':'Position group','PPIM':'Position importance','PPIA':'Position count parameter'},
'CPSE':{'CCID':'Coach ID','PPIM':'Position importance'},
'CPSE CPOM':{'CDPT':'Coach preference code'},
'CPOM':{'PTEN':'Player tendency','PRMO':'Coach preference modifier (signed)'},
'PMRA':{'PMRG':'Rating group'},
'PFOA':{'PYRP':'Years pro'},
'PICO':{'PRID':'Record ID (unique in PICO)','OSRM':'Stats display mode','TLGL':'Team logo ID'},
'SBHY':{'TDNA':'Team name','THOA':'Home or away','TLGL':'Team logo ID','TTYP':'Team type','tskr':'Kick return yards','tspr':'Punt return yards','tspt':'Possession time (seconds)',**{'tsq'+str(i):'Points in quarter '+str(i) for i in range(1,5)}},
'FOGT':{'FGRD':'Fog red','FGBL':'Fog blue','FGGR':'Fog green','FTRD':'Tint red','FTBL':'Tint blue','FTGN':'Tint green','FGCN':'Fog condition code','FOGA':'Fog parameter A','FOGB':'Fog parameter B'},
'FANS':{'PJEN':'Jersey number','FSKN':'Skin tone','FHRC':'Hair color','FHAT':'Hat','FBDT':'Body type','FHRS':'Hair style','FFPN':'Face paint','FTOR':'Torso','FPNT':'Pants'},
'STAD':{'SP02':'North end deck 3 (Amp spells SPO2)'},
'OPRA':{'COPS':'Coach position'},
'COCH':{'CSBL':'Super Bowl losses','CCPW':'Playoff wins','CSXP':'Coach portrait ID','CRBT':'Running back carry distribution'},
'DCSB':{'PLSB':'Substitute position','DPTG':'Depth group',**{'PLA'+str(i):'Attribute selector '+str(i) for i in range(1,4)},**{'PLP'+str(i):'Attribute percentage '+str(i) for i in range(1,4)}},
'TEPE':{'ggmP':'Games played','ggmS':'Games started','ggdp':'Downs played'},
'PCOL PSOL':{'PGID':'Player game ID','SEYR':'Season offset'},
'PSNG':{'sgYY':'Historical team ID'},
'PCDE PSDE':{'clsa':'Safeties','slsa':'Safeties'},
'PSKI PCKI':{p+'k'+k+'b':label+' blocked' for p in 'cs' for k,label in [('e','Extra points'),('f','Field goals')]},
}
shared={'TGID':'Team ID','SGID':'Stadium ID','UFID':'Uniform ID','TUCO':'Team uniform combination','CYID':'City ID','PDRP':'Draft position group','PPOS':'Position ID','PCPH':'Career phase','SEYR':'Season index','SEWN':'Season week'}
def readable(x,v):
    if x['field']=='CLRF' and x['table'] in ('CCML','PLML'):
        return v.to_bytes(4,'little').decode('ascii')
    if x['type']=='4':
        return struct.unpack('<f',v.to_bytes(4,'little'))[0]
    if x['type']=='2' and v>=1<<(x['bits']-1):
        return v-(1<<x['bits'])
    return v

def compare_ps2(pool):
    with open('Working Data/ref/saves/DEFAULT/DEFAULT_PLAY.csv',encoding='utf-8-sig') as f:
        ps={r['PGID']:r for r in csv.DictReader(f)}
    matches=[(p,ps[str(p['PGID'])]) for p in pool if str(p['PGID']) in ps and
             all(p[k]==ps[str(p['PGID'])][k] for k in ('PFNA','PLNA'))]
    for p,r in matches:
        r['PLHY']=str(int(r['PLHY']) & 63)
    return {k:f"{sum(str(p[k])==r[k] for p,r in matches)}/{len(matches)}" for k in pool[0]}

def audit(atlas,tables,pool,out,write):
    ps2=compare_ps2(pool)
    attrs={x['field']:x['meaning'] for x in atlas if x['table']=='PLAY'}
    changes=[]
    for x in atlas:
        t,k=x['table'],x['field']
        old=x['meaning']
        source=t
        if t=='SBHY' and k.startswith('ts'): source='TSSE'
        if t in ('OPRA','PMRA'): source='PLAY'
        if t=='PICO' and k!='OSRM': source='PC'+('DE' if ('PCDE',k) in refs else 'OF') if k.startswith('c') else 'PLAY'
        amp=refs.get((source,k),'')
        x.update(amp=amp,reference=sources[source]+'.cs' if amp else '',note='',ps2Equal=ps2.get(k,'') if t=='PLAY' else '')
        if amp:
            if not old:
                x['meaning']=amp.replace('_',' ').capitalize()
            x['evidence']=('Code analogy' if source!=t else 'PS2 + Amp' if x['evidence']=='PS2 dictionary' else 'Amp')
        if t=='PORC' and amp.startswith('PLAYER_'):
            x['meaning']=amp[7:].replace('_',' ').capitalize()+' weight'
        if t in ('OPRA','PMRA') and k in attrs:
            x['meaning']=attrs[k]+' parameter'
        if (t,k) in {('PCKI','cplN'),('PSKI','splN'),('PSOF','salN'),('PSOF','sulN')}:
            variant={'cplN':'cpIN','splN':'spIN','salN':'saln','sulN':'suln'}[k]
            x.update(reference=sources[t]+'.cs',note=f'Amp spelling {variant} differs. Keep exact PC code. ',amp=refs.get((t,variant),''))
        if t=='PLAY' and k in notes:
            x['meaning'],x['group'],x['note']=notes[k]
            if k in ('PLHY','PCEL','PUCL','PSTM'): x['evidence']='Hypothesis'
            if k.startswith('PV'): x['evidence']='Amp interpretation'
        if t=='PLAY' and k in conflicts:
            x.update(evidence='Disputed',note=conflicts[k]+'. PS2 guide retained for comparison.')
        for names,fields in manual.items():
            if t in names.split() and k in fields:
                x['meaning']=fields[k]
                if not amp: x['evidence']='Hypothesis'
        if not x['meaning'] and k in shared:
            x.update(meaning=shared[k],evidence='Code analogy')
        if t in ('PCKI','PSKI') and k[1:3] in ('ka','km') and k[-1] in 'acde':
            x['meaning']='Field goal '+('attempts' if k[2]=='a' else 'makes')+' '+dict(a='1-29',c='30-39',d='40-49',e='50+')[k[-1]]+' yards'
        if t in ('PCOL','PSOL','PSOF','PCOF','PSNG','PCNG','PSDE','PCDE','PSKI','PCKI','PCKP','PSKP') and k=='SEYR':
            x.update(meaning='Season offset',note='Signed six-bit value plus 2004 for historical seasons.')
        if t=='PICO' and k=='OSRM':
            x.update(evidence='Code analogy',note='Amp GameOptionRecord. 0 often matches career values. 1 mixes periods.')
        if t=='PICO' and k=='PRID':
            x.update(evidence='PC observed',note='63 unique integers from 0 to 65. External target unknown.')
        if t=='CPOM' and k=='PRMO':
            x['note']='17 draft groups x 3 tendencies x 3 coach preferences. See CPOM_readable.csv.'
        if t=='PLAY' and k=='PSXP':
            x['note']='Poor cross-platform match. Do not copy portrait IDs by assumption.'
        if t=='PLAY' and k in ('PSTM','PCEL','PLHY','PLPL','PUCL'):
            x['reference']='PlayerRecord.cs (comment or code only)'
        if t=='PLAY' and k in ('PGSL','PTSL'):
            x['note']+=' The two fields differ on 229 NFL/FA rows.'
        if t=='PICO' and k.startswith('c'):
            x['note']='Same code as a career stat. PICO values can differ from career totals.'
        if t in ('PLML','CCML') and k=='CLRF': x['evidence']='PC decoded'
        vals=[readable(x,r[k]) for r in tables.get(t,[])]
        x.update(decodedMin=min(vals,default=''),decodedMax=max(vals,default=''))
        if not x['group']: x['group']=t
        if t in ('PCDE','PCOF','PCKI','PCKP','PCNG') and k.startswith('c'):
            sk='s'+k[1:]
            season='PS'+t[2:]
            sx=next(f for f in atlas if f['table']==season and f['field']==sk)
            by_id={}
            for r in tables[season]:
                by_id.setdefault(r['PGID'],[]).append(readable(sx,r[sk]))
            pairs=[(readable(x,r[k]),by_id[r['PGID']]) for r in tables[t] if r['PGID'] in by_id]
            agg=max if k.endswith(('L','N','R')) else sum
            checks=[v==agg(vs) for v,vs in pairs if v or any(vs)]
            if checks:
                x['note']+=f'Career = {agg.__name__} of {season}.{sk} for {sum(checks)}/{len(checks)} linked nonzero cases.'
            else:
                x['note']+='No linked nonzero values for aggregation test.'
        changes.append(dict(table=t,field=k,before=old,after=x['meaning'],evidence=x['evidence'],amp=amp,reference=x['reference'],note=x['note'],ps2Equal=x['ps2Equal']))
    write(out/'crosscheck.csv',changes)
    for t in ('CPOM','PORC','PLML','CCML','FOGT','OCIN','ORBA','ORAD','OTAI'):
        schema={x['field']:x for x in atlas if x['table']==t}
        write(out/(t+'_readable.csv'),[{k:readable(schema[k],v) for k,v in r.items()} for r in tables[t]])
    print('Audit',Counter(x['evidence'] for x in changes))
    print('New meanings',sum(bool(x['after']) and not x['before'] for x in changes))
