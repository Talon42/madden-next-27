"""Regenerate compact, audit-aware validation table (ASCII, no game writes)."""
import argparse,json
from pathlib import Path
from extract import HERE,OUT
from model import REPORT
def fmt(v,target=None):
 return f'{v:.3f}'+(' OK' if target and target[0]<=v<=target[1] else ' X' if target else '')
def state(a,b):
 return 'better' if a<b-.01 else 'worse' if a>b+.01 else 'tie'
def main(through):
 b=json.loads((OUT/'Backtests.json').read_text());c=b['chronological'];r=json.loads((OUT/f'Trial54-Retry-Validation-through-{through}.json').read_text())
 def counts(m):
  result={k:0 for k in ('better','tie','worse')}
  for v in m.values():result[state(v['model_mae'],v['baseline_mae'])]+=1
  return '/'.join(str(result[k]) for k in ('better','tie','worse'))
 s=['Sim-stat prediction validation','==============================','',
 'Audit standard: v2.8.1. Trial45-53 mature quick-sim profile only.',
 '150 verified archive seasons extracted; 120 same-profile seasons fit.',
 'Outer full-run holdout: '+str(b['group-heldout']['seasons'])+' seasons; '+counts(b['group-heldout']['metrics'])+' (better/tie/worse).',
 'Outer chronological holdout: '+str(c['seasons'])+' seasons; '+counts(c['metrics'])+' (better/tie/worse).',
 'Independent Trial54 Retry: '+str(r['seasons'])+' seasons (2026-'+str(through)+'); '+counts(r['metrics'])+' (better/tie/worse).',
 'Tie = MAE difference <= .01 native units. MAE is out-of-sample absolute error,',
 'not deviation from NFL target; pp for rates, native units for yards, plays, counts.',
 'Trial54 OK/X only marks audit-range status of the period mean shown,',
 'not the official per-period audit verdict. No target for TE share.',
 '',f"{'Metric':17} {'Audit goal':17} {'Chrono model/base':20} {'Skill':7} {'Retry actual':14} {'Retry forecast':15}",'-'*100]
 for k in REPORT:
  a=c['metrics'][k];v=r['metrics'][k];bounds=v['audit'];goal='-'.join(str(x) for x in bounds) if bounds else 'Monitor'
  s.append(f"{k:17} {goal:17} {a['model_mae']:7.3f} / {a['baseline_mae']:7.3f}    {state(a['model_mae'],a['baseline_mae']):7} {fmt(v['actual_mean'],bounds):14} {fmt(v['forecast_mean'],bounds):15}")
 s.extend(['','Strongest chronological gains: rush yards/attempt, completions, INT rate,',
 'WR catch/yard milestones, TE catch share and scoring. Rare threshold counts,',
 'QB touchdowns, 4th-down conversion and punt efficiency remain noisy;',
 'prefer historical baseline or wider uncertainty where skill is absent.',
 'The prospective check freezes all same-profile historical training data before',
 'decoding Retry Post stats; it does not predict future-year rosters or actual',
 'game event sequences, and no game settings were changed. Full errors and',
 'season records are retained in Build Output/PredictionModel/Backtests.json',
 'and Trial54-Retry-Validation-through-'+str(through)+'.json.',
 '','The first independent Retry forecast used opening Reg saves only. It is',
 'prospective with respect to fitting and outcome decoding, not a proof of',
 'a 15-year free-running projection. Re-run report.py with --through after',
 'a new verified validation result. All audit limits unchanged.',''])
 (HERE/'Validation.md').write_text('\r\n'.join(s),encoding='ascii',newline='')
 print('\n'.join(s))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--through',type=int,default=2032);a=ap.parse_args();main(a.through)

