"""Compare all 32 Madden opening cap ledgers to a pinned public cap snapshot."""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
import csv
import json
import re

ROOT=Path(__file__).resolve().parent
INPUT=ROOT/'Local'/'CapSweep-2026'/'teams.csv'
OUT=ROOT/'Local'/'LeagueCapReconciliation-2026'
SOURCE='https://overthecap.com/salary-cap-space'
BASE=301200000
ALIAS={'LAC':'SD','LAR':'STL','LV':'OAK'}
class LeagueTables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows=[];self.row=None;self.col=None;self.club=None
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='tr':
            self.row=[];self.club=None
        if tag=='td' and self.row is not None:self.col=''
        if tag=='a' and self.col is not None and 'team-link ' in attrs.get('class',''):
            self.club=attrs['class'].split()[-1]
    def handle_data(self,data):
        if self.col is not None:self.col+=data
    def handle_endtag(self,tag):
        if tag=='td' and self.col is not None and self.row is not None:
            self.row.append(self.col.strip());self.col=None
        if tag=='tr' and self.row is not None:
            if self.club and len(self.row)==6:self.rows.append((self.club,self.row))
            self.row=None;self.col=None;self.club=None
def usd(word):
    n=re.sub(r'[,$\s]','',word)
    return -int(n[1:-1]) if n.startswith('(') else int(n)
def run():
    html=urlopen(Request(SOURCE,headers={'User-Agent':'Mozilla/5.0'}),timeout=20).read()
    page=LeagueTables();page.feed(html.decode('utf-8'))
    # Source explicitly lists the current $301.2M cap first. Validate both
    # the first season table and the season headings before using tab order.
    years=re.findall(rb'Base Salary Cap: \$(\d+,\d+,\d+)',html)
    if not years or years[0]!=b'301,200,000' or len(page.rows)!=32*len(years):
        raise ValueError('Source season structure has changed')
    def year(i):
        result={}
        for code,row in page.rows[i*32:(i+1)*32]:
            name,room,eff,num,active,dead=row
            code=ALIAS.get(code,code)
            if code in result:raise ValueError('Duplicate club in season')
            result[code]=dict(name=name,cap_room=usd(room),effective=usd(eff),players=int(num),active=usd(active),dead=usd(dead))
        return result
    otc=year(0); otc27=year(1)
    with INPUT.open(encoding='utf-8-sig') as f: madden={r['team']:r for r in csv.DictReader(f)}
    if len(otc)!=32 or otc.keys()!=madden.keys():raise ValueError(f'Club sets differ: {otc.keys() ^ madden.keys()}')
    rows=[]
    for code,g in madden.items():
        p=otc[code]; p27=otc27[code]; active=int(g['playing_payroll_usd']); dead=int(g['dead_money_usd']); room=int(g['after_room_usd'])
        if BASE-active-dead!=room:raise ValueError(code+' saved ledger does not reconcile')
        adjusted=p['cap_room']+p['active']+p['dead']
        baseline_adjustment=adjusted-BASE
        missing_dead=p['dead']-dead
        active_gap=p['active']-active
        room_gap=room-p['cap_room']
        if room_gap!=missing_dead+active_gap-baseline_adjustment:raise ValueError('Bridge failed for '+code)
        rows.append(dict(team=code,club=p['name'],madden_room_usd=room,nfl_room_usd=p['cap_room'],
            madden_minus_nfl_room_usd=room_gap,madden_active_usd=active,nfl_active_usd=p['active'],
            active_scope_or_contract_gap_usd=active_gap,madden_dead_usd=dead,nfl_dead_usd=p['dead'],
            missing_dead_usd=missing_dead,nfl_adjusted_cap_usd=adjusted,nfl_cap_adjustment_usd=baseline_adjustment,
            madden_room_if_only_missing_dead_added_usd=room-missing_dead,
            madden_room_if_nfl_dead_and_cap_adjustment_added_usd=room-missing_dead+baseline_adjustment,
            nfl_accounted_players=p['players'],nfl_projected_2027_room_usd=p27['cap_room'],
            nfl_projected_2027_effective_room_usd=p27['effective'],nfl_2027_dead_usd=p27['dead']))
    rows.sort(key=lambda r:r['madden_minus_nfl_room_usd'],reverse=True)
    OUT.mkdir(exist_ok=False)
    (OUT/'source.html').write_bytes(html)
    (OUT/'receipt.json').write_text(json.dumps(dict(url=SOURCE,retrieved_utc=datetime.now(timezone.utc).isoformat(),
        source_sha256=sha256(html).hexdigest(),input_sha256=sha256(INPUT.read_bytes()).hexdigest(),teams=len(rows),
        extra_room_25m=sum(r['madden_minus_nfl_room_usd']>=25000000 for r in rows),
        extra_room_50m=sum(r['madden_minus_nfl_room_usd']>=50000000 for r in rows),
        negative_after_dead_only=sum(r['madden_room_if_only_missing_dead_added_usd']<0 for r in rows),
        negative_after_dead_and_adjusted_cap=sum(r['madden_room_if_nfl_dead_and_cap_adjustment_added_usd']<0 for r in rows)),indent=2)+'\n')
    with (OUT/'LeagueCapAudit.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print((OUT/'receipt.json').read_text())
    fmt=lambda val:f'{val/1e6:,.2f}'
    for r in rows:
        print(r['team'],*(fmt(r[k]) for k in ('madden_room_usd','nfl_room_usd','madden_minus_nfl_room_usd','nfl_dead_usd',
                 'active_scope_or_contract_gap_usd','nfl_cap_adjustment_usd','madden_room_if_only_missing_dead_added_usd','nfl_2027_dead_usd')))
if __name__=='__main__':run()
