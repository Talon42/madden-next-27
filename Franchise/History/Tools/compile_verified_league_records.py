from pathlib import Path
from decimal import Decimal
import csv,json,collections,hashlib,datetime,argparse
ROOT=Path(__file__).resolve().parents[3]
a=argparse.ArgumentParser(description='Reproduce verified league history C++ data, not installed files');a.add_argument('--out',type=Path,required=True);args=a.parse_args();D=args.out.resolve();assert D.is_relative_to(ROOT.parent) and not D.exists();D.mkdir(parents=True)
p=ROOT/'Franchise/History/Assets/league-records-through-2025.csv';pin='a547bfce0f7d8e0f684a2ffb9ea778cec0a14385ffc8c2432946639f53a7bc9d';assert hashlib.sha256(p.read_bytes()).hexdigest()==pin
r=list(csv.DictReader(p.open(encoding='utf8')));assert len(r)==64 and len({(x['scope'],int(x['psix']))for x in r})==64
# The native Team column copies at most 16 bytes including NUL. Preserve historical city/club, do not map defunct clubs to modern team IDs.
short={'Los Angeles Rams':'L.A. Rams','Chicago Cardinals':'Chi. Cardinals','New England Patriots':'N.E. Patriots','Tampa Bay Buccaneers':'T.B. Buccaneers','Pittsburgh Steelers':'Pitt. Steelers','Washington Redskins':'Wash. Redskins','Cleveland Browns':'Cle. Browns','Minnesota Vikings':'Minn. Vikings','San Diego Chargers':'S.D. Chargers','Kansas City Chiefs':'K.C. Chiefs','New Orleans Saints':'N.O. Saints','Baltimore Ravens':'Bal. Ravens','Tennessee Titans':'Tenn. Titans','San Francisco 49ers':'S.F. 49ers','St. Louis Cardinals':'St.L. Cardinals','Jacksonville Jaguars':'Jax. Jaguars','Cincinnati Bengals':'Cin. Bengals','Green Bay Packers':'G.B. Packers','Atlanta Falcons':'Atl. Falcons'}
# Native-style tenths displayed with one decimal. Official exact source can retain extra precision in historical display where available; trim trailing zeros but keep .0 when scale10.
rows=[]
for x in sorted(r,key=lambda x:(x['scope']!='S',int(x['psix']))):
 i=int(x['psix']);assert 0<=i<32 and x['scope']in('S','G') and x['coverage']==('REG'if x['scope']=='S'else'REG+POST')
 y=int(x['season']);assert 1920<=y<=2025 and x['source_url'] and x['player'] and x['team'];w=x['week'] if x['scope']=='G'else'N/A'
 if x['scope']=='G':assert x['date'] and w;datetime.date.fromisoformat(x['date']);assert w in ('WC','DIV','CONF','SB')or w.isdigit()
 sc=int(x['native_scale']);assert sc==(10 if i in (6,11,16,29)else 1);v=Decimal(x['official_value_exact']);s=int(v*sc);assert s==int(x['native_scaled_value_truncate']);assert 0<=s<=100000
 team=short.get(x['team'],x['team']);assert len(team.encode('ascii'))<=15,(x['team'],team)
 value=str(v).rstrip('0').rstrip('.')if sc==10 else str(int(v));value=value if sc==1 or '.'in value else value+'.0'
 assert len(value)<=8 and len(w)<=4 and len(x['player'].encode('ascii'))<=24
 rows.append(dict(scope='Season'if x['scope']=='S'else'Game',psix=i,scaledValue=s,year=y,valueText=value,player=x['player'],team=team,week=w,fullTeam=x['team']))
Q=lambda s:json.dumps(s,ensure_ascii=True)
lines=['#pragma once','#include <cstdint>','#include <cstddef>','namespace LeagueRecordHistory {','enum class Scope:int {Season=0,Game=1};','enum class ReadStatus:int {Valid,Missing,Failed};','struct Row {Scope scope;int psix;int scaledValue;int year;const char* valueText;const char* player;const char* team;const char* week;};','inline constexpr Row Rows[64]={']
for x in rows:lines.append('    {Scope::'+x['scope']+', '+str(x['psix'])+', '+str(x['scaledValue'])+', '+str(x['year'])+', '+', '.join(Q(x[k])for k in ('valueText','player','team','week'))+'}, // '+x['fullTeam'])
lines+=['};','constexpr const Row* Lookup(Scope scope,int ix) {','    if(ix<0||ix>=32||(scope!=Scope::Season&&scope!=Scope::Game))return nullptr;','    const auto& row=Rows[(scope==Scope::Game?32:0)+ix];','    return row.scope==scope&&row.psix==ix?&row:nullptr;','}','constexpr ReadStatus Status(int rc) {return rc==0?ReadStatus::Valid:rc==132?ReadStatus::Missing:ReadStatus::Failed;}','constexpr bool HistoricalWins(const Row* r,ReadStatus status,int nativeValue,int nativeYear,int currentYear) {','    if(!r||r!=Lookup(r->scope,r->psix)||currentYear<0||currentYear>29)return false;','    if(status==ReadStatus::Missing)return true;','    if(status!=ReadStatus::Valid||nativeYear<0||nativeYear>currentYear||nativeValue<0)return false;','    // All 32 native selectors are strict higher-is-new-record. Ties retain historical oldest value at native precision.','    return nativeValue<=r->scaledValue;','}','}']
out=D/'LeagueRecordHistoryData.h';out.write_text('\n'.join(lines)+'\n',encoding='ascii')
receipt={'source_sha256':pin,'header_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'rows':len(rows),'scale10_fields':[6,11,16,29],'threshold_rule':'integer native truncation, equality retains historical','team_label_bytes_max':max(len(x['team'])+1 for x in rows),'player_label_bytes_max':max(len(x['player'])+1 for x in rows),'names':rows};(D/'League Record Data Compile Receipt.json').write_text(json.dumps(receipt,indent=2),encoding='ascii');print(receipt['header_sha256'],receipt['team_label_bytes_max'],receipt['player_label_bytes_max'])
