"""Generate compile-only immutable historical records from an explicitly hash-pinned FINAL audit.

No preview, unresolved row, unverified year/week/opponent, or duplicate key may be invented.

"""

from pathlib import Path

import argparse,csv,datetime,hashlib,json,re,collections

ROOT=Path(__file__).resolve().parents[3];FRANCHISES=ROOT/'Franchise/History/Assets/baseline-2025.csv'

FIELDS='toid franchise scope tsix value season date week phase opponent source_url source_page coverage_status notes'.split()

APPROVED={'verified_era_bal_complete','verified_era_guide_season','verified_era_modern_full','verified_era_official_annual','verified_era_reg_post','verified_era_scoring'}

UNRESOLVED={'historical_scope_missing','source_conflict_review','metadata_review'}

def sha(b):return hashlib.sha256(b).hexdigest()

def require(c,m):

 if not c:raise ValueError(m)

def integer(s,lo,hi,name):

 require(re.fullmatch(r'-?(0|[1-9][0-9]*)',s or '') is not None,name+' not integer')

 n=int(s);require(lo<=n<=hi,name+' outside range');return n

def ascii_text(s,n,label):

 require(len(s)<=n and all(32<=ord(c)<=126 for c in s),label+' exceeds native safe ASCII width')

 return s

def compile_rows(rows,franchises,approved=APPROVED,unresolved=UNRESOLVED):

 expected={(i,scope,j)for i in franchises for scope in ('game','season')for j in range(16)}

 require(len(rows)==1024 and len(expected)==1024,'full 1024-key audit required, including missing rows')

 seen=set();ready=[];held=[]

 for r in rows:

  i=integer(r['toid'],1,32,'toid');scope=r['scope'];j=integer(r['tsix'],0,15,'category')

  key=(i,scope,j);require(key in expected and key not in seen,'invalid or duplicate audit key');seen.add(key)

  require(franchises[i]==r['franchise'],'franchise lineage mismatch')

  status=r['coverage_status'];require(status in approved or status in unresolved,'unrecognized audit status '+status)

  if status in unresolved:

   held.append({'toid':i,'scope':scope,'tsix':j,'status':status});continue

  val=integer(r['value'],-2147483648,2147483647,'record value');year=integer(r['season'],1966,2025,'Super Bowl era season')

  require(j not in (0,1,8,9) or val>=0,'negative points not valid')

  require(bool(r['source_url'].strip()),'verified row lacks source')

  if scope=='season':

   require(r['phase']=='REG' and not r['date'] and not r['week'] and not r['opponent'],'season requires REG and no made-up game metadata')

   week=opp=''

  else:

   phase=r['phase'];require(phase in ('REG','WC','DIV','CONF','SB'),'game phase not verified')

   date=r['date']

   require(bool(date),'verified game record missing date');dt=datetime.date.fromisoformat(date)

   require(dt.year in (year,year+1),'date/season lineage mismatch')

   if phase=='REG':

    week=r['week'];require(week=='?' or (re.fullmatch(r'[1-9][0-9]?',week or '') and 1<=int(week)<=31),'unknown/invalid REG week')

   else:

    require(r['week'] in ('?',phase) or (r['week'].isdigit() and 1<=int(r['week'])<=31),'playoff week conflict')

    week=phase

   opp=ascii_text(r['opponent'],16,'historic opponent display')

   require(bool(opp),'verified game missing opponent label')

  ready.append((i,scope,j,val,year,week,opp))

 require(seen==expected,'audit key incomplete')

 return sorted(ready,key=lambda x:(x[0],x[1],x[2])),held

def emit(rows):

 text='// Generated exclusively from the separately approved FINAL 1966-2025 audit.\n#pragma once\n#include "TeamRecordOverlayMath.h"\nnamespace TeamRecordOverlay {\ninline constexpr Row VerifiedRows[]={\n'

 for i,scope,j,v,y,w,o in rows:

  text+='    {%d,Scope::%s,%d,%d,%d,%s,%s},\n'%(i,'Game'if scope=='game'else'Season',j,v,y,json.dumps(w),json.dumps(o))

 return (text+'};\n}\n').encode('ascii',errors='strict')

def main():

 p=argparse.ArgumentParser(description=__doc__)

 p.add_argument('input',type=Path);p.add_argument('--expected-sha256',required=True);p.add_argument('--expected-verified',required=True,type=int)

 p.add_argument('--out',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True)

 p.add_argument('--allow-verified-status',action='append',default=[]);p.add_argument('--allow-unresolved-status',action='append',default=[])

 a=p.parse_args();src=a.input.resolve()

 require(src.is_relative_to(ROOT.parent),'outside project')

 require(not any(w in src.name.lower()for w in ('preliminary','preview','draft','unreviewed')),'refuse preliminary/non-final data')

 require(not a.out.exists() and not a.receipt.exists() and a.out.resolve().is_relative_to(ROOT.parent)and a.receipt.resolve().is_relative_to(ROOT.parent),'output paths must be new project files')

 b=src.read_bytes();require(sha(b)==a.expected_sha256.lower(),'approved final source hash mismatch')

 f=FRANCHISES.read_bytes();franchises={int(x['toid']):x['team']for x in csv.DictReader(f.decode('utf-8-sig').splitlines())}

 reader=csv.DictReader(b.decode('utf-8-sig').splitlines());require(reader.fieldnames==FIELDS,'audit schema mismatch')

 rows=list(reader);approved=APPROVED|set(a.allow_verified_status);unresolved=UNRESOLVED|set(a.allow_unresolved_status)

 ready,held=compile_rows(rows,franchises,approved,unresolved)

 require(len(ready)==a.expected_verified and 0<len(ready)<=1024,'verified row count mismatch, do not promote')

 blob=emit(ready)

 receipt={'scope':'1966-2025 NFL seasons; game REG plus POST; season REG; net total offense','input':str(src),'input_sha256':sha(b),'franchise_map_sha256':sha(f),'output_sha256':sha(blob),'verified_rows':len(ready),'held_rows':len(held),'coverage_status':dict(collections.Counter(x['coverage_status']for x in rows)),'held_keys':held,'compiler_sha256':sha(Path(__file__).read_bytes())}

 with a.out.open('xb')as out:out.write(blob)

 with a.receipt.open('x',encoding='utf8')as out:json.dump(receipt,out,indent=2)

 print(len(ready),'verified;',len(held),'held;',sha(blob))

if __name__=='__main__':main()

