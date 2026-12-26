"""Human-readable complete two-arm prospective screen review; no game/cache writes."""
import argparse,json
from pathlib import Path
import numpy as np
import prospective_validation as V
def mean(seq):
    x=list(seq);return float(np.mean(x)) if x else float("nan")
def pp(x):return f'{x:.2f}' if np.isfinite(x) else 'n/a'
def mark(v,g):return ('[check]' if g[0]<=v<=g[1] else '[x]')+f' {v:.2f}'
def goal(g):return f'{g[0]:g}-{g[1]:g}'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 assert a.input.resolve().is_relative_to(V.M.ROOT) and a.output.resolve().is_relative_to(V.M.ROOT) and not a.output.exists()
 d=json.loads(a.input.read_text());m=d['meta'];c=m['candidate']['cal'];n=m['paths_requested'];records=d['records']
 assert not m['smoke'] and m['mode']=='screen' and n==12 and len(records)==2*n and not d['failures']
 by={(r['path'],r['arm']):r['audit'] for r in records};assert len(by)==2*n
 gate=d['gate_diagnostics'][str(c)];lines=[f'# Trial{c} independent prospective screen','',
 'Offline paired 12-path conditional model, same calibrated absolute FA768 market, exact pre65 training cutoff. [check]/[x] are pooled means against audit goals, not individual pass rates; age and specialist monitors separately. This is not a live franchise audit.',
 f"Primary {gate['primary_transition']}: {gate['primary_effect_wins']}/12 paths cleared meaningful reduction in both final-five transition windows (goal 9/12). Screen signal: {'PASS' if gate['paired_9_of_12_signal'] else 'FAIL'}. No statistical finalist approval.",
 '',f"Primary meaningful threshold: {m['hypothesis']['min_effect_pp']:.1f} pp. Wilson 95% frequency interval {gate['primary_effect_wilson95'][0]:.1%}-{gate['primary_effect_wilson95'][1]:.1%}.",
 '',
 '## Paired primary transition results',
 '|Path|Y15 parent numerator/denominator|Y15 candidate|Reduction pp|Y30 parent|Y30 candidate|Reduction pp|','|---:|---:|---:|---:|---:|---:|---:|']
 if m.get('adaptive'):
    lines[0]=f'# Trial{c} bounded adaptive prospective screen'
    lines[2]='Offline paired adaptive 12-path conditional model; verified parent records reused from prior failed bank, identical FA768 sources and pre65 cache. This is NOT an independent finalist. [check]/[x] are pooled means against audit goals, not individual path pass rates.'
 if m['hypothesis']['direction']=='increase':
    lines=[z.replace('meaningful reduction','meaningful increase').replace('Reduction pp','Increase pp') for z in lines]
 primary=gate['primary_transition'];effects=gate['paired_primary_effect_pp']
 for i in range(n):
    items=[]
    for h in ('15','30'):
        for arm in (65,c):
            q=by[i,arm][h]['primary_transitions'][primary]
            items.append(f"{q['cross_or_remain']}/{q['start']}")
        e=effects[i][0 if h=='15' else 1];items.append(f'{e:.2f}' if e is not None else 'n/a')
    lines.append('|'+str(i+1)+'|'+'|'.join(items)+'|')
 for h in ('15','30'):
    parent=[by[i,65][h] for i in range(n)];child=[by[i,c][h] for i in range(n)]
    lines.extend(['',f'## {h}-year horizon','',
    '|Core rating goal|Audit range|Parent full|Candidate full|Parent final5|Candidate final5|Path passes parent -> candidate|Drift paths parent -> candidate|',
    '|---|---|---:|---:|---:|---:|---:|---:|'])
    for k,g in zip(V.LABELS,V.THRESHOLDS):
        p1=[q['target_metrics'][k] for q in parent];c1=[q['target_metrics'][k] for q in child]
        vals=[mark(mean(z[v] for z in x),g) for v in ('full','late') for x in (p1,c1)]
        lines.append('|'+k+'|'+goal(g)+'|'+'|'.join(vals)+f"|{sum(not z['failed'] for z in p1)}/12 -> {sum(not z['failed'] for z in c1)}/12|{sum(z['sustained_movement'] for z in p1)} -> {sum(z['sustained_movement'] for z in c1)}|")
    lines.extend(['','|Position 90+ normalized|Audit range|Parent full|Candidate full|Parent final5|Candidate final5|','|---|---|---:|---:|---:|---:|'])
    for k,g in V.POS_TARGETS.items():
        vals=[mark(mean(q['pos_review'][k][v] for q in x),g) for v in ('full','late') for x in (parent,child)]
        lines.append('|'+k+'|'+goal(g)+'|'+'|'.join(vals)+'|')
    lines.extend(['','|Mature generated cohort|Audit range %|Parent %|Candidate %|','|---|---|---:|---:|'])
    for i,g in enumerate(V.MATURE):
        lines.append(f"|{(80,85,90,95)[i]}+|{g[0]:.2f}-{g[1]:.2f}|{mark(mean(q['mature'][i] for q in parent),g)}|{mark(mean(q['mature'][i] for q in child),g)}|")
    lines.extend(['','|OVR band %|RAT07 opening reference % / diagnostic tolerance|Parent full|Candidate full|Parent final5|Candidate final5|','|---|---|---:|---:|---:|---:|'])
    for i,(lo,hi) in enumerate(V.L.AUDIT_BANDS):
        ref=(0,0,1.42,4.94,17.16,19.15,18.35,20.63,11.93,4.72,1.42,.28)[i];tol=max(2,.15*ref);g=(max(0,ref-tol),ref+tol,ref)
        formatter=(lambda z:mark(z,g)) if 50<=lo<90 else pp
        vals=[formatter(mean(q[v]['bands'][i] if v=='full' else q['blocks'][-1]['bands'][i] for q in x)) for v in ('full','late') for x in (parent,child)]
        label=f'{ref:.2f} +/-{tol:.2f}' if 50<=lo<90 else f'{ref:.2f} monitor'
        lines.append(f'|{lo}-{hi-1}|{label}|'+'|'.join(vals)+'|')
    lines.extend(['','|Age proxy (club participant)|Audit goal|Parent full|Candidate full|Parent late|Candidate late|','|---|---|---:|---:|---:|---:|'])
    for k,g in V.AGES.items():
        vals=[mark(mean(q['age_proxy_review'][k][v] for q in x),g) for v in ('full','late') for x in (parent,child)]
        lines.append('|'+k+'|'+goal(g)+'|'+'|'.join(vals)+'|')
    lines.extend(['','|Position elite age & count monitor (final5)|Audit goal|Parent 90+ age / 95+ age / top10 age|Candidate 90+ age / 95+ age / top10 age|Parent 90+ / 95+ count|Candidate 90+ / 95+ count|','|---|---|---:|---:|---:|---:|'])
    for k in [*V.POS_TARGETS,'K','P']:
        vals=[]
        for x in (parent,child):
            ag=[mean(q['elite_ages'][k][field] for q in x if q['elite_ages'][k][field] is not None) for field in ('elite_age','sup_age','top_age')]
            vals.append('/'.join(pp(z) for z in ag))
        for x in (parent,child):vals.append('/'.join(pp(mean(q['elite_ages'][k][field] for q in x)) for field in ('elite_n','sup_n')))
        lines.append('|'+k+'|PRG05 monitor; K/P separate|'+'|'.join(vals)+'|')
    lines.extend(['','|Secondary outcomes|Audit goal|Parent|Candidate|','|---|---|---:|---:|'])
    for k in ('QB','DE'):
        for field in ('first90','first90_rate_pp','first90_age_mean','first90_under28'):
            vals=[mean(q['first90'][k][field] for q in x if q['first90'][k][field] is not None) for x in (parent,child)]
            lines.append(f'|{k} {field}|Monitor, preserve emergence|{pp(vals[0])}|{pp(vals[1])}|')
    for field in ('top_under28','sup_n'):
        vals=[mean(q['elite_ages']['QB'][field] for q in x) for x in (parent,child)]
        lines.append(f'|QB {field}|Monitor, preserve youth / viability|{pp(vals[0])}|{pp(vals[1])}|')
    for field in ('selected_fa','fa_restored_share','pool_shortfall','absolute_shape_shortfall','absolute_shape_surplus','forced_club','trimmed_pool'):
        vals=[mean(q['pool'][field] for q in x) for x in (parent,child)]
        lines.append(f'|{field}|Monitor, no material deterioration|{pp(vals[0])}|{pp(vals[1])}|')
 lines.extend(['','## Material paired guardrail deterioration','', '|Diagnostic|Normalized worsening|','|---|---:|'])
 for k,v in gate['unrelated_guardrail_material_deterioration'].items():lines.append(f'|{k}|{v:.3f}|')
 if not gate['unrelated_guardrail_material_deterioration']:lines.append('|None|0|')
 lines.extend(['','RAT07 league bands use the measured 2026 opener and review tolerance; paired guardrails retain their preregistered path-specific opening references. This is not a full position/role/attribute-band, small-band growth or live audit. Sim stats, cap, actual participant ages and game stability require live audit; long forecast remains conditional on one prior FA768 archive.'])
 a.output.write_text('\n'.join(lines)+'\n',encoding='utf8')
if __name__=='__main__':main()
