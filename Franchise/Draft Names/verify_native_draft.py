"""Read-only native draft checkpoint validator for the sealed Ordered Final DB."""
import argparse, collections, json, math, sys
from pathlib import Path
sys.dont_write_bytecode=True
from audit_name_sources import ROOT,sha,rows
from build_name_candidates import suffix,require
CANDIDATE=Path(__file__).resolve().parent/'Build Output'/'Ordered Final'/'StreamedData.db'
PIN='930bf3a18608403e62a5d208b9d067da54a1440d961efe5c167b0ace4361f08f'

def classify(names,records,field):
    d=collections.defaultdict(list)
    for r in records:d[r[field]].append(r['SPSL'])
    missing=[n for n in names if n not in d]
    high=[{'name':n,'minimum_native_slot':min(d[n])} for n in names if n in d and min(d[n])>=32768]
    return {'observed_names':len(names),'missing_names':missing,'distinct_names':len(set(names)),
            'direct_high_key_draws':len(high),'high_examples':high[:12],
            'exact_field_width_draws':sum(len(n.encode('ascii'))==(11 if field=='PFNA' else 13) for n in names)}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('save',type=Path,help='read-only exact post-generation pre-draft archive')
    args=p.parse_args()
    require(args.save.resolve().is_relative_to(ROOT.parent.resolve()),'Save must be inside authorized Madden project root')
    c=CANDIDATE.read_bytes(); require(sha(c)==PIN,'Incorrect candidate DB')
    b=args.save.read_bytes()
    prospects=[r for r in rows(b,'PLAY',['PGID','POID','TGID','PFNA','PLNA','PPOS','PSKI']) if r['TGID']==1015]
    draft=rows(b,'DRPL',['PGID'])
    ids=[r['PGID'] for r in prospects]; drids=[r['PGID'] for r in draft]
    first=classify([r['PFNA'] for r in prospects],rows(c,'SPNM',['PFNA','SPSL']),'PFNA')
    last=classify([r['PLNA'] for r in prospects],rows(c,'DRYR',['PLNA','SPSL']),'PLNA')
    gates={'257_native_prospects':len(prospects)==257,
           'unique_PGID':len(ids)==len(set(ids)),
           'DRPL_one_to_one':len(drids)==len(ids) and set(drids)==set(ids),
           'no_blank_names':all(r['PFNA'] and r['PLNA'] for r in prospects),
           'first_in_candidate':not first['missing_names'],'surname_in_candidate':not last['missing_names'],
           'first_directly_proves_unsigned_high_key':first['direct_high_key_draws']>0,
           'surname_directly_proves_unsigned_high_key':last['direct_high_key_draws']>0}
    s=collections.Counter(suffix(r['PLNA']) for r in prospects if suffix(r['PLNA']))
    requested=sum(s[n] for n in ('JR','II','III'))
    report=dict(save=str(args.save),save_sha256=sha(b),candidate_sha256=sha(c),gates=gates,
                count=len(prospects),positions=dict(collections.Counter(r['PPOS'] for r in prospects)),
                skin_codes=dict(collections.Counter(r['PSKI'] for r in prospects)),
                first=first,last=last,suffix_counts=dict(s),requested_suffix_count=requested,
                requested_suffix_share=requested/len(prospects) if prospects else None,
                success=all(gates.values()),
                caveat='Proves selected names are only found at high native indices; exact-width UI rendering and progression/rollover require separate observations.')
    print(json.dumps(report,indent=2))
    return 0 if report['success'] else 1
if __name__=='__main__':sys.exit(main())
