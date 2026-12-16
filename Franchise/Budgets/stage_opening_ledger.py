"""Stage the auditable 2026 opening ledger, without touching save files."""
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import html
import json
import os
from pathlib import Path
import re
import sys
import unicodedata
from urllib.request import Request,urlopen

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path.insert(0,str(REPO/'Rosters'))
from build_roster import records
from current_roster import CURRENT,CLUBS
from db_reader import need

LOCAL=HERE/'Local'
OUT=Path(os.environ.get('MADDEN_OPENING_LEDGER_OUT',str(LOCAL/'OpeningLedger-2026')))
SWEEP=LOCAL/'CapSweep-2026'/'CapSweep26.fra'
LEAGUE=LOCAL/'LeagueCapReconciliation-2026'
SLUGS=dict(ARI='arizona-cardinals',ATL='atlanta-falcons',BAL='baltimore-ravens',BUF='buffalo-bills',CAR='carolina-panthers',
CHI='chicago-bears',CIN='cincinnati-bengals',CLE='cleveland-browns',DAL='dallas-cowboys',DEN='denver-broncos',DET='detroit-lions',
GB='green-bay-packers',HOU='houston-texans',IND='indianapolis-colts',JAX='jacksonville-jaguars',KC='kansas-city-chiefs',
MIA='miami-dolphins',MIN='minnesota-vikings',NE='new-england-patriots',NO='new-orleans-saints',NYG='new-york-giants',
NYJ='new-york-jets',OAK='las-vegas-raiders',PHI='philadelphia-eagles',PIT='pittsburgh-steelers',SD='los-angeles-chargers',
SEA='seattle-seahawks',SF='san-francisco-49ers',STL='los-angeles-rams',TB='tampa-bay-buccaneers',TEN='tennessee-titans',WAS='washington-commanders')
def sha(x):return sha256(x).hexdigest()
def units(x):return (x+5000)//10000
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def norm(x):
    return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',re.sub(r'\s+(jr\.?|sr\.?|ii|iii|iv)$','',x,flags=re.I).casefold()))
def usd(x):
    x=x.strip().replace('$','').replace(',','')
    return -int(x[1:-1]) if x.startswith('(') else int(x)
def nm(p):return p['PFNA']+' '+p['PLNA']
def get(code):
    url='https://overthecap.com/salary-cap/'+SLUGS[code]
    for endpoint in (url, url.replace('://overthecap.com','://server.overthecap.com'),url):
        try:
            data=urlopen(Request(endpoint,headers={'User-Agent':'Mozilla/5.0'}),timeout=8).read()
            break
        except OSError as exc:
            error=exc
    else:
        raise RuntimeError(f'Cannot read {code} salary page') from error
    text=data.decode('utf-8')
    start=re.search(r'<h4>Active Roster \(\d+ total\)</h4>',text)
    end=re.search(r'<h4>Active Roster \(\d+ total\)</h4>',text[start.end():])
    need(start and end,'Club table missing: '+code)
    section=text[start.end():start.end()+end.start()]
    dout=[]; live=[]
    for m in re.finditer(r'<h5>(.*?)</h5><table.*?<tbody>(.*?)</tbody>',section,re.S):
        group=html.unescape(m[1])
        if group in ('Dead Money','Practice Squad','Injured Reserve','Physically Unable to Perform','Non-Football Injury','Suspended','Reserve/Future') or group:
            for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',m[2],re.S):
                cells=re.findall(r'<td\b[^>]*>(.*?)</td>',row,re.S)
                if len(cells)!=2:continue
                person=re.search(r'/player/[^/]+/(\d+)/?[^"]*">([^<]+)</a>',cells[0])
                if person:
                    d=dict(team=code,section=group,otc_id=person[1],name=html.unescape(person[2]),charge_usd=usd(cells[1]))
                    (dout if group=='Dead Money' else live).append(d)
    first=section.split('</tbody>',1)[0]
    for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',first,re.S):
        cells=list(re.finditer(r'<td\b([^>]*)>(.*?)</td>',row,re.S))
        if not cells:continue
        person=re.search(r'/player/[^/]+/(\d+)/?[^"]*">([^<]+)</a>',cells[0][2])
        if not person:continue
        # Displayed cap number is the only unclassified numeric cell in a
        # player row; transaction estimates occupy explicitly tagged cells.
        charges=[c[2] for c in cells[1:] if not c[1].strip() and re.fullmatch(r'\$[\d,]+',c[2].strip())]
        need(len(charges)==1,f'No unique first-year cap charge for {code}: {person[2]}')
        live.append(dict(team=code,section='Active Roster',otc_id=person[1],name=html.unescape(person[2]),charge_usd=usd(charges[0])))
    need(live and dout,'Missing caps for '+code)
    return code,(url,data,live,dout)
def run():
    source={r['team']:r for r in read(LEAGUE/'LeagueCapAudit.csv')}
    if '--local-source' in sys.argv:
        # Pinned season export is a fallback for the club pages; league
        # dead-money totals still come from the pinned December snapshot.
        path=REPO/'Rosters'/'Local'/'SalaryResearch'/'seasons.csv'
        rows=read(path)
        pages={}
        league_html=(LEAGUE/'source.html').read_bytes()
        for code,slug in SLUGS.items():
            label=slug.split('-')[-1].casefold()
            live={}
            for r in rows:
                if (r['year']=='2026' and r['season_team'].casefold()==label and
                    int(r['cash_paid'] or 0)>0 and int(r['cap_number'] or 0)>0):
                    live[(r['otc_id'],r['cap_number'])]=dict(team=code,section='Local player contract snapshot',otc_id=r['otc_id'],
                        name=r.get('name',''),charge_usd=int(r['cap_number']))
            pages[code]=('https://overthecap.com/salary-cap-space',league_html,list(live.values()),[])
    else:
        with ThreadPoolExecutor(max_workers=4) as pool: pages=dict(pool.map(get,sorted(SLUGS)))
    save=SWEEP.read_bytes()
    need(sha(save)=='170a781115db913157f30d272514a050e062e2a823ca58a5ce278ada6552c962','Unexpected game fixture')
    stock=(CURRENT/'MaddenNext27.ros').read_bytes()
    teams={t['TGID']:t['TSNA'] for t in records(stock,'TEAM') if t['TGID'] in CLUBS}
    stockmap={(teams[p['TGID']],nm(p)):p for p in records(stock,'PLAY') if p['TGID'] in teams}
    id_evidence={int(r['PGID']):r for r in read(REPO/'Rosters'/'Local'/'SalaryResearch'/'players.csv')}
    save_teams={t['TGID']:t['TSNA'] for t in records(save,'TEAM') if t['TGID']<32}
    save_players=records(save,'PLAY')
    salaries=[]; penalties=[]; merged=[]
    for club,(url,data,live,dead) in pages.items():
        ref=source[club]
        reported_dead=int(ref['nfl_dead_usd'])
        # Some paid settlement lines have no player URL; make any remainder
        # visible instead of pretending the itemized download is exhaustive.
        dead_items=sum(x['charge_usd'] for x in dead)
        penalties.extend(dead)
        if dead_items!=reported_dead:
            penalties.append(dict(team=club,section='Source remainder / snapshot refresh',
              otc_id='',name='Unallocated source difference',charge_usd=reported_dead-dead_items))
        rows=[p for p in save_players if save_teams.get(p['TGID'])==club]
        dest={}; seen=set()
        for p in rows:
            native=stockmap[club,nm(p)]
            ev=id_evidence[native['PGID']]
            candidates=[r for r in live if r['otc_id']==ev['otc_id'] and ev['status']=='same team']
            reason='same club plus reviewed contract source id'
            if not candidates:
                candidates=[r for r in live if norm(r['name'])==norm(nm(p))]
                reason='same club and exact normalized full name'
            ids={r['otc_id'] for r in candidates}
            if len(ids)==1 and next(iter(ids)) not in seen:
                ident=next(iter(ids));seen.add(ident)
                cost=sum(x['charge_usd'] for x in candidates)
            else:
                reason='unmatched/ambiguous; retain franchise charge'
                cost=p['PCSA']*10000
            dest[p['PGID']]=units(cost)
            salaries.append(dict(team=club,pgid=p['PGID'],name=nm(p),native_charge_usd=p['PCSA']*10000,
                      matched_source_charge_usd=cost,opening_charge_rounded_usd=units(cost)*10000,
                      matched=int(reason.startswith('same')),rule=reason))
        native_payroll=sum(x['PCSA'] for x in rows)*10000
        need(native_payroll==int(ref['madden_active_usd']),'Starting payroll drift: '+club)
        payroll=sum(dest.values())*10000
        modeled_dead=units(reported_dead)*10000
        adjusted=units(int(ref['nfl_adjusted_cap_usd']))*10000
        room=adjusted-payroll-modeled_dead
        merged.append(dict(team=club,players=len(rows),source_matches=sum(s['matched'] for s in salaries if s['team']==club),
            native_payroll_usd=native_payroll,roster_matched_payroll_usd=payroll,current_dead_money_usd=modeled_dead,
            team_salary_including_penalties_usd=payroll+modeled_dead,adjusted_cap_usd=adjusted,
            team_cap_credit_usd=adjusted-301200000,roster_scoped_room_usd=room,published_nfl_room_usd=ref['nfl_room_usd'],
            room_if_data_only_global_cap_usd=301200000-payroll-modeled_dead,
            tape_source_summed_active_usd=sum(r['charge_usd'] for r in live),source_url=url,source_sha256=sha(data)))
    OUT.mkdir(exist_ok=False)
    write(OUT/'OpeningLedger.csv',merged)
    write(OUT/'PlayerCharges.csv',salaries)
    write(OUT/'PenaltyBreakdown.csv',penalties)
    result=dict(player_source='Local verified seasons export' if '--local-source' in sys.argv else 'Live OTC team pages',teams=len(merged),player_matches=sum(r['matched'] for r in salaries),total_players=len(salaries),
            over_cap_after_per_team_adjustment=sum(r['roster_scoped_room_usd']<0 for r in merged),
            over_cap_with_global_cap=sum(r['room_if_data_only_global_cap_usd']<0 for r in merged),
            highest_room=max(r['roster_scoped_room_usd'] for r in merged),lowest_room=min(r['roster_scoped_room_usd'] for r in merged))
    print(json.dumps(result,indent=2))
    for r in sorted(merged,key=lambda r:r['roster_scoped_room_usd'])[:10]+[r for r in merged if r['team'] in ('MIA','IND','ARI')]:
        print(*(r[k] for k in ('team','source_matches','roster_matched_payroll_usd','current_dead_money_usd','team_cap_credit_usd','roster_scoped_room_usd','room_if_data_only_global_cap_usd')))
if __name__=='__main__':run()
