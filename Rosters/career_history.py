"""Build historical career archive candidates, never deploying game or stage files.

Run python -B Rosters/career_history.py after career_stats.py and source matching.
Only PCDE/PCOF/PCKI schemas are expanded in the current team inputs; the
original member9 career records are the source of truth for all career values.
"""
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from struct import pack_into
import json

from career_stats import (
    GAME, WORK, INDICES, OPENING_YEAR, MAPPINGS, MAXIMA, EXTRA, active_players,
    archive, member, rebuild, unpack, records, directory, read_csv, need, digest,
    native, number, whole, fg_distances, table_bytes, verify_archive,
)
from db_reader import crc

PINS={
    'DB_TEMPLATES.dat':'a44801d19aef6ae19d9dd440a49631c79523ab89bbbfe020467acdbd62740cf2',
    'DB_TEAMS.dat':'143821cb12eb70c674156fc01102793c8b2d8c19b3b746d9d33a9f9336700a13',
}
PC_TO_PS = {t:'PS'+t[2:] for t in MAPPINGS}
PC_EXPANDED = {'PCDE','PCOF','PCKI'}
TEAM_ALIASES={'JAC':'JAX','SD':'LAC','OAK':'LV','STL':'LA','LAR':'LA','WSH':'WAS','GNB':'GB','KAN':'KC','NWE':'NE','NOR':'NO','SFO':'SF','TAM':'TB'}
def standard_team(code):
    return TEAM_ALIASES.get(code,code)

def position_teams(teams):
    result={}
    for i in range(32):
        team,=records(member(teams,i),'TEAM')
        code=standard_team(team['TSNA'])
        need(code not in result and team['TGID']==i+1,f'Unexpected native team mapping {code}')
        result[code]=team['TGID']
    need(len(result)==32 and result['IND']==10 and result['SF']==15 and result['NE']==22 and result['BUF']==3,
         'Native IDs do not fit verified stock historical team examples')
    return result

def seasonize(crosswalk, stats, pbp, adv, snaps, clubs):
    identities={int(x['PGID']):x for x in crosswalk}
    by_pfr={x['PFR_ID']:int(x['PGID']) for x in identities.values() if x['PFR_ID']}
    plays={(x['player_id'],int(x['season'])):x for x in pbp}
    advanced={(int(x['PGID']),int(x['season'])):x for x in adv}
    snap_teams=defaultdict(dict)
    for x in snaps:
        if x['game_type']!='REG' or not any(number(x,f) for f in ('offense_snaps','defense_snaps','st_snaps')):
            continue
        pid=by_pfr.get(x['pfr_player_id'])
        if pid is None:
            continue
        team=standard_team(x['team'])
        need(team in clubs,f'Unknown PFR historical club {team}')
        y=int(x['season'])
        game=x['game_id']
        d=snap_teams[pid,y]
        need(d.get(game,team)==team,f'Conflicting historical club {pid}/{game}')
        d[game]=team
    result={ps:[] for ps in PC_TO_PS.values()}
    cov=Counter()
    keys=set()
    unresolved=[]
    for x in stats:
        pid=int(x['PGID']); y=int(x['season']); key=pid,y; ident=identities[pid]
        need(x['player_id']==ident['GSIS_ID'] and x['season_type']=='REG' and OPENING_YEAR-32<=y<OPENING_YEAR,
             f'Invalid historical identity or season {key}')
        need(key not in keys,f'Duplicate history season {key}');keys.add(key)
        q=plays.get((x['player_id'],y),{})
        pa=advanced.get(key,{})
        units={t:{} for t in PC_TO_PS}
        for t, mapping in MAPPINGS.items():
            if t=='PCNG':
                continue
            for f,s in mapping.items():
                parts=[number(x,p) for p in s] if isinstance(s,tuple) else [number(x,s)]
                if all(v is not None for v in parts):
                    units[t][f]=sum(parts)
        for t,m in MAXIMA.items():
            for f,s in m.items():
                v=number(x,s)
                if v is not None:units[t][f]=v
        for t,m in EXTRA.items():
            for f,(s,_) in m.items():
                v=number(q,s)
                if v is not None:units[t][f]=v
        units['PCKI'].update(fg_distances(x,cov))
        if number(x,'carries') and number(x,'carries')==number(pa,'pfr_rush_att'):
            for f,s in (('cuyh','pfr_rush_yac'),('cubt','pfr_rush_brk_tkl')):
                v=number(pa,s)
                if v is not None:units['PCOF'][f]=v
        if ((number(x,'targets') or number(x,'receptions')) and
                tuple(number(x,k) for k in ('targets','receptions'))==
                tuple(number(pa,k) for k in ('pfr_rec_tgt','pfr_rec_rec'))):
            v=number(pa,'pfr_rec_drop')
            if v is not None:units['PCOF']['ccdr']=v
        for t,rows in units.items():
            if not rows or not any(rows.values()):
                continue
            vals={f.replace('c','s',1):whole(Decimal(v)) for f,v in rows.items()}
            for f,v in rows.items():
                if whole(Decimal(v))!=v:cov[f'rounded_{f}']+=1
            result[PC_TO_PS[t]].append(dict(PGID=pid,SEYR=y-OPENING_YEAR,**vals))
        gp=number(x,'best_observed_gp')
        if gp is None or gp<=0:
            cov['unobserved_games']+=1
            continue
        need(gp==whole(gp) and gp<=31,f'Unrepresentable games played {key}: {gp}')
        known=Counter(snap_teams[key].values())
        recent=standard_team(x['recent_team'])
        if sum(known.values())==gp:
            # Stock stores separate PSNG rows for same player/year after trade.
            assigned=known
            cov['psng_exact_snap_club_seasons']+=1
            if len(known)>1:cov['psng_split_club_seasons']+=1
        elif recent in clubs and len(set(known)|{recent})==1:
            # This is the actual source's last credited club, not current roster affiliation.
            assigned={recent:whole(gp)}
            cov['psng_sourced_recent_club_seasons']+=1
        else:
            # Keep known club/game pairs only. Never assign unresolved games
            # to the current club, synthesize their split or invent a club ID.
            need(sum(known.values())<=gp,f'Snap totals exceed verified games {key}')
            assigned=known
            unresolved.append(dict(PGID=pid,season=y,observed=whole(gp),
                                   assigned=sum(known.values()),recent_team=recent,observed_clubs=sorted(known)))
            cov['psng_unresolved_team_split_seasons']+=1
        for club,count in sorted(assigned.items()):
            result['PSNG'].append(dict(PGID=pid,SEYR=y-OPENING_YEAR,sgYY=clubs[club],sgmp=count))
    for name,rows in result.items():
        rows.sort(key=lambda x:(x['PGID'],x['SEYR'],x.get('sgYY',0)))
        key=lambda x:(x['PGID'],x['SEYR'],x.get('sgYY',0))
        need(len({key(x) for x in rows})==len(rows),f'Duplicate {name} historical identity')
    return result,cov,unresolved

def encode_seasons(data,history,pgids=None):
    schemas=unpack(data)
    out={}
    for name,rows in history.items():
        t=schemas[name]
        need(t.used==0, f'Refusing already seeded {name} history')
        z=[]
        for r in rows:
            if pgids is not None and r['PGID'] not in pgids:continue
            need(not(set(r)-set(t.fields)),f'{name}: source contains unknown native fields')
            try:
                z.append({f:native(loc,r.get(f,0)) for f,loc in t.fields.items()})
            except ValueError as e:
                raise ValueError(f"{name}/{r['PGID']}/{r['SEYR']+OPENING_YEAR}: {r} ({e})") from e
        if z:out[name]=z
    return out

def splice_tables(db,bodies):
    end,table_positions=directory(db)
    result=bytearray(db[:end+4])
    for i,(name,start,stop) in enumerate(table_positions):
        pack_into('<I',result,28+i*8,len(result)-4-end)
        result.extend(bodies.get(name,db[start+4:stop+4]))
    pack_into('<I',result,8,len(result))
    pack_into('<I',result,20,crc(result[:20]))
    pack_into('<I',result,end,crc(result[24:end]))
    return bytes(result)

def verify_body_changes(before,after,allowed):
    first,last=table_bytes(before),table_bytes(after)
    need(first.keys()==last.keys(),'Changed member table inventory')
    diff={n for n,b in first.items() if last[n]!=b}
    need(diff<=allowed,f'Unexpected table changes: {diff-allowed}')

def expanded_team(db,full9,full_pc,history,pgids):
    # Construct only three career bodies using the exact wider stock member 9
    # descriptors. Refuse any divergence in preexisting common player values.
    needed={}
    for t in PC_EXPANDED:
        incoming=[r for r in full_pc[t] if r['PGID'] in pgids]
        before=records(db,t)
        reduced={r['PGID']:r for r in before}
        need(len(reduced)==len(before) and reduced.keys()=={r['PGID'] for r in incoming},f'{t}: career ID mirror differs')
        need(all(all(x[k]==v for k,v in reduced[x['PGID']].items()) for x in incoming),f'{t}: common career values differ')
        needed[t]=incoming
    donor=rebuild(full9,needed,{n:len(vals) for n,vals in needed.items()})
    donor_bodies=table_bytes(donor)
    corrected=splice_tables(db,{n:donor_bodies[n] for n in PC_EXPANDED})
    csch,sch=unpack(corrected),unpack(full9)
    for n in PC_EXPANDED:
        need(csch[n].fields==sch[n].fields and csch[n].size==sch[n].size and records(corrected,n)==needed[n],
             f'{n}: exact wider career schema/value verification failed')
    season_rows=encode_seasons(corrected,history,pgids)
    out=rebuild(corrected,season_rows)
    verify_body_changes(db,out,PC_EXPANDED|set(season_rows))
    return out

def build():
    source={n:(GAME/n).read_bytes() for n in PINS}
    need(all(digest(b)==PINS[n] for n,b in source.items()),f'Unexpected installed input archives: { {n:digest(b) for n,b in source.items()} }')
    a,b=(source[n] for n in PINS)
    players,member_players=active_players(a,b)
    template9=member(a,9)
    full_pc={n:records(template9,n) for n in PC_TO_PS}
    files=['opening_identity_crosswalk.csv','opening_player_seasons.csv','pbp_player_reg_2004_2025.csv','opening_pfr_advanced_seasons.csv']
    snap_paths=sorted(WORK.glob('snap_counts_*.csv'))
    history,cov,uncertain=seasonize(*(read_csv(WORK/n) for n in files),
              (row for p in snap_paths for row in read_csv(p)),position_teams(b))
    allowed=set(history)
    encoded=encode_seasons(template9,history)
    a9=rebuild(template9,encoded)
    verify_body_changes(template9,a9,allowed)
    afinal=archive(a,{9:a9})
    bfinal=archive(b,{i:expanded_team(member(b,i),template9,full_pc,history,{x['PGID'] for x in member_players[i]}) for i in INDICES})
    verify_archive(a,afinal,{9});verify_archive(b,bfinal,set(INDICES))
    expected_by_player=defaultdict(lambda:defaultdict(list))
    main_sch=unpack(a9)
    for n in history:
        for row in records(a9,n):
            expected_by_player[n][row['PGID']].append(row)
    for i in INDICES:
        d=member(bfinal,i); ids={r['PGID'] for r in member_players[i]}
        for n in PC_EXPANDED|allowed:
            actual=records(d,n)
            if n in allowed:
                expected=[r for id,rows in expected_by_player[n].items() if id in ids for r in rows]
            else:
                expected=[r for r in full_pc[n] if r['PGID'] in ids]
            need(actual==expected,f'{n}: final archive team spot {i} differs')
    out=WORK/'HistoryCandidate';out.mkdir(exist_ok=True)
    outputs=dict(zip(PINS,(afinal,bfinal)))
    for n,data in outputs.items():
        p=out/n;p.write_bytes(data);need(digest(p.read_bytes())==digest(data),f'{n}: disk readback failed')
    receipt=dict(inputs=PINS,outputs={n:digest(data) for n,data in outputs.items()},
                 historical_rows={n:len(rows) for n,rows in history.items()},coverage=cov,
                 uncertain_historical_team_splits=uncertain,expanded_club_career_schemas=sorted(PC_EXPANDED),
                 games_team_encoding='Native 1-based historical team IDs verified against stock Bledsoe, Manning and Owens; known split seasons use multiple PSNG rows',
                 season_encoding='Native signed six-bit SEYR = NFL season - 2026, 2005 through 2025',
                 source_files={n:digest((WORK/n).read_bytes()) for n in files},
                 member3_schemas_untouched=True,franchise_import_verified=False)
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in receipt.items() if k!='uncertain_historical_team_splits'},indent=2))
    print(out)

if __name__=='__main__':
    build()
