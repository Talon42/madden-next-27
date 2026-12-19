"""Read raw Post game-stat tables for regular-season opportunity and workload only."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import statistics as st
from summarize import HERE, PROJECT, ROOT, LOCAL, csv_rows, numeric, POSITIONS, out
from db_reader import directory, read_table, active_records

STATS={'BOFF':['gaat','guat','gcca','gacm','gasa','gufu'], 'BDEF':['gdta','glsa','gdtl','glsk'],
       'BOLN':['gopa','gosa'], 'BKIC':['gkfa','gpat'], 'BKPR':['grka','grpa']}


def capture(path):
    b=path.read_bytes(); ts={k:(s,e) for k,s,e in directory(b)[1]}
    def rows(k,fields):
        return list(active_records(b,read_table(b,*ts[k]),fields,k))
    s,=rows('SEAI',['SEYR','SEWT','SEWN'])
    regular=rows('SCHD',['SEWT','SEWN','GHTG','GATG','GSTA'])
    complete=[r for r in regular if r['SEWT']==25 and r['GSTA'] in (2,3,4)]
    assert len(complete)==272
    keys=['PGID','TGID','SEWT','SEYR','SEWN']
    totals=defaultdict(dict); weeks=defaultdict(set); records=defaultdict(int)
    for table,fields in STATS.items():
        for r in rows(table,[*keys,*fields]):
            if r['SEWT']!=25 or r['SEYR']!=s['SEYR'] or r['TGID']>=32:continue
            k=(r['PGID'],r['TGID']); weeks[k].add(r['SEWN']);records[k]+=1
            d=totals[k]
            for field in fields:d[field]=d.get(field,0)+r[field]
    return path.parent.name,path.stem,totals,weeks,records


def main():
    pairs=defaultdict(list)
    for r in csv_rows(LOCAL/'player_seasons.csv'):
        r=numeric(r);pairs[r['run'],'Post'+r['checkpoint'][-4:]].append(r)
    result=[]; aggregates=defaultdict(list)
    with ProcessPoolExecutor(5) as p:
        for run,cp,t,w,rec in p.map(capture,sorted((ROOT/'FranchiseSim').glob('*/Post????.fra'))):
            for r in pairs[run,cp]:
                # Native game records keyed by opening team. Retain same-player transfers but do not attribute
                # later-team workload to opening team. Only identity-qualified Reg→Post pairs enter.
                k=r['PGID'],r['TGID']; d=t.get(k,{})
                row={q:r[q] for q in ('run','checkpoint','PGID','POID','PFNA','PLNA','TGID','PPOS','PAGE','PYRP','POVR','PSTA','PINJ','PTGH','PIMP','depth','injury_rows','post_injury_rows','post_TGID','post_PPOS')}
                row.update(event_week_count=len(w[k]) if k in w else None,observed_event_rows=rec.get(k),**{f:d.get(f) for fields in STATS.values() for f in fields})
                result.append(row)
                if r['TGID']==r['post_TGID'] and r['PPOS']==r['post_PPOS'] and r['injury_rows']==0:
                    classification='first' if r['depth']==0 else 'reserve_or_unknown'
                    aggregates[(run,r['PPOS'],classification,int(r['post_injury_rows']>0))].append(row)
    out(LOCAL/'regular_player_workload.csv',result)
    summary=[]
    for (run,pos,role,inj),rs in aggregates.items():
        for metric in ['event_week_count','gaat','guat','gcca','gdta','gopa','gkfa','gpat']:
            values=[r[metric] for r in rs if r[metric] is not None]
            summary.append(dict(run=run,position=POSITIONS[pos],opening_role=role,listed_at_post=inj,total=len(rs),metric=metric,known=len(values),mean=st.mean(values) if values else None))
    out(HERE/'regular_workload_summary.csv',summary)
    print(len(result),'matched player seasons;',sum(r['event_week_count'] is not None for r in result),'with regular event record')


if __name__=='__main__':main()
