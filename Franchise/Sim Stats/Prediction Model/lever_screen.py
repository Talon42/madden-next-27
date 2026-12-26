"""Native lever screening: partial effects only, not a fitted game engine."""
import argparse,json
from pathlib import Path
from extract import OUT

def duration(base,a,b,c,center=6,limit=11):
 """Native ordinary clock-draw branch, no hurry-up/clock state."""
 assert all(0<=x<limit for x in (a,b,c))
 return 1 if base+center-a<1 else 60 if base+center-b>60 else base+center-c

def duration_mean(base,center,limit):
 return sum(duration(base,a,b,c,center,limit) for a in range(limit) for b in range(limit) for c in range(limit))/limit**3

def screen(league):
 # Documented matched legacy reference: same opening save, but modern roster/cross-branch
 # responses not identified. Use only bracketed directional sensitivity for trial design.
 rush=league['ypc'];sack=league['sack'];cmp=league['cmp']
 return {
 'rush_common_path_extra_yards': {'current_half_yard_mean':.5,'candidates':[
  {'additional_yards':d,'fixed_branch_gain':d,'illustrative_yPC':rush+d*((4.872+4.889)/2-(4.402+4.310)/2)/.5}
  for d in (.25,.5)],
  'caveat':'Historical half vs full-yard matched seed shift; not an independent modern roster forecast. Verify YPC, scoring, RB1k, total plays, QB carry share.'},
 'clean_pocket':{'current':225,'candidates':[
  {'value':v,'raw_clean_probability_delta_pp':100*(v-225)/256,
   'illustrative_sack_rate_range_pp':sorted([sack-(v-225)*.25,sack-(v-225)*.38])} for v in (224,226)],
  'caveat':'Raw gate shift exact before clipping. Legacy 217->223 and 223->225 season changes bundled across branches/assignment, so 0.25-0.38pp/tick is directional prior, not causal range or confidence interval.'},
 'interception_given_incompletion':{'current':2,'candidates':[
  {'value':v,'raw_conditional_probability_delta_pp':100*(v-2)/256,'illustrative_int_pct':league['int']+(100-cmp)*(v-2)/256} for v in (1,3)],
  'caveat':'Fixed failure opportunity and unclipped native conditional threshold; pressure, clipping, PD/drop redistribution, and scoring omitted.'},
 'pace':{'current_center':6,'current_draw_limit':11,'ordinary_mean_duration_for_base20':duration_mean(20,6,11),'candidates':[
  {'center':c,'draw_limit':l,'ordinary_mean_duration_for_base20':duration_mean(20,c,l)} for c,l in ((6,10),(6,12))],
  'caveat':'Three independent native draws. No season play-count projection from this alone; hurry-up and RNG trajectory matter.'},
 'fourth_down':{'current_intercept':81,'ordinary_threshold_yards_1_through_6':[max(0,min(100,81-13*d)) for d in range(1,7)],
 'candidate_intercept_83':[max(0,min(100,83-13*d)) for d in range(1,7)],'caveat':'Exact baseline branch before coach/context corrections; fourth attempts and conversion cannot be inferred without field-position and yards-to-go exposure.'}
 }
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--prediction',type=Path,default=OUT/'Prediction.json');args=a.parse_args();p=json.loads(args.prediction.read_text());q=screen(p.get('control',p['league']));(OUT/'LeverScreen.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))

