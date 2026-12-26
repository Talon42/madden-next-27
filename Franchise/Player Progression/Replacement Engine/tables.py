from results import *
def read(n):return list(csv.DictReader(open(OUT/(n+'.csv'))))
def fmt(v):return ' | '.join(f'{x:.2f}' if isinstance(x,(float,np.floating)) else str(x) for x in v)
text=[]
def add(s):text.append(s+'\n')
def table0(h,v):
 add('| '+fmt(h)+' |\n|'+'---|'*len(h)+'\n'+'\n'.join('| '+fmt(row)+' |' for row in v)+'\n')
def main():
 per=read('periods');pos=read('position_bands');m=read('maturity');tr=read('transitions95')
 pr=read('prediction');ch=read('development')
 def select(rows,n,t,env=('SIM014','SIM018')):
  return [r for r in rows if r['case']==n and r['donors'] in env and r.get('period',r.get('cohorts'))==t]
 def avg(z,h):
  if not z:return ['-']*len(h.split())
  return [np.mean([float(row[k]) for row in z if row[k]!='']) if any(row[k]!='' for row in z) else '-' for k in h.split()]
 tags=list(periods)[1:];names=list(dict.fromkeys(v['case'] for v in per))
 add('# Detailed comparisons | NEXT 27 offline progression research\n')
 add('Audit v2.5.0. Observed is the saved SIM-018 career. Other main rows average eight seeds per environment with equal weighting of SIM-014 and SIM-018 donors. A dash indicates an unavailable test. A zero is measured or modeled. Annual records represent Week 1 club populations. All ellite count gates use 1,759 equivalent players except the raw QB gate. Values below are rounded for reading. See the CSV files for donor-specific results and additional precision.\n'.replace('ellite','elite'))
 add('## Held-out prediction by natural position\n')
 add('Each gain is the percent reduction in test mean squared error against the corresponding controls. Negative values indicate a worse prediction. The first two columns of gains predict future PP. The rest predict future opportunity-adjusted efficiency. Increment is the improvement from adding B2 to B1 in percentage points. Context adds current attributes, starts, games and unit ratings to both controls.\n')
 for sample,label in [('year','Next season'),('window','Next checkpoint window')]:
  add('### '+label+'\n')
  rr=[]
  for p in J.POS:
   d={(r['sample'],r['target']):r for r in pr if r['position']==p}
   if not d:continue
   e=d[sample,'Efficiency'];q=d[sample,'PP']
   a=[p,e['test_n'],*avg([q],'B1_pct B2_pct'),*avg([e],'B1_pct B2_pct add_B2 lo_add hi_add')]
   if sample=='year':a.extend(avg([d['year_context','Efficiency']],'B1_pct B2_pct'))
   rr.append(a)
  table0(['Pos','Pairs','PP via B1','PP via B2','Eff via B1','Eff via B2','Increment','95% low','95% high']+(['Context B1','Context B2'] if sample=='year' else []),rr)
 add('## All paired comparisons\n')
 for tag in tags:
  add('### '+tag+'\n')
  table0(['Case','90+','95+','99','QB90+','Mean','Mean peak 90+','Annual joint RAT %'],[[n,*avg(z,'scaled90 scaled95 scaled99 qb90 mean avgPeak90'),100*avg(z,'annual_all_RAT_fraction')[0]] for n in names if (z:=select(per,n,tag))])
 add('## Generated pro years 4-7, equal class weights\n')
 for t in ['first','extended']:
  add('### '+('2027-33' if t=='first' else '2042-48, extrapolated supply')+'\n')
  table0(['Case','80+','85+','90+','95+','Paths meeting all four (%)'],[[n,*avg(z,'pct80 pct85 pct90 pct95'),100*avg(z,'fraction_paths_all_PRG03')[0]]for n in names if (z:=select(m,n,t))])
 add('## Movement into and out of 95+\n')
 add('Raw annual averages by destination year. Rise is the percentage of prior under-95 club players crossing up. Fall and leave are percentages of prior 95+ club players. Leave includes any disappearance from club rosters. Each environment pools its transitions before percentages are averaged. Small denominators make rates unstable.\n')
 for n in ['Observed','Native','Guard','B1_skill','B2_skill','Core14']:
  add('### '+n+'\n')
  table0(['Years','Start','Up','Arrive high','Down','Leave','End','Rise %','Fall %','Leave %'],[[t,*avg(z,'start95 rose arrived95 fell leftClub end95 pctRisingFromBelow pctFell pctLeft')] for t in tags if (z:=[v for v in select(tr,n,t) if v['position']=='ALL'])])
 add('## Core14 band shares and position counts\n')
 add('Each band in the league table is percent of club players. The reference is the approved measured opener. The actual SIM-018 opening distribution differs slightly. The tables by position give raw mean player counts, including injured members. Primary is mean OVR at natural depth rank zero. FB has no rostered players. See position_bands.csv for the equivalent table for every arm, donor and depth category.\n')
 head=['<40','40-49','50-59','60-64','65-69','70-74','75-79','80-84','85-89','90-94','95-98','99']
 table0(['Years',*head],[['Reference',*(np.array([0,0,25,87,302,337,323,363,210,83,25,5])*100/1760)],*[[t,*avg(select(per,'Core14',t),' '.join('pct_'+x for x in bn.split()))]for t in periods]])
 for t in periods:
  add('### '+t+'\n')
  z=select(pos,'Core14',t)
  table0(['Pos','Primary',*head,'90+'],[[p,*avg([a for a in z if a['position']==p and a['role']=='primary'],'mean'),*avg([a for a in z if a['position']==p and a['role']=='all'],bn+' raw90plus')] for p in J.POS])
 add('## Robustness of the selected architecture\n')
 add('Independent refers to re-drawing whole donor seasons each year. Linked has correlated donor ranks and new seeds. Transfer uses alternate archives and a third seed set. All use the same incoming SIM-018 player supply.\n')
 for n in ['Native','Core14','Core14Quiet']:
  add('### '+n+'\n')
  table0(['Scenario','Years','90+','95+','99','QB90+','Mean','Annual joint RAT %'],[[label,t,*avg(z,'scaled90 scaled95 scaled99 qb90 mean'),100*avg(z,'annual_all_RAT_fraction')[0]]for label,env in [('Independent',['SIM014','SIM018']),('Linked',['linked014','linked018']),('Transfer',['SIM013','SIM016'])]for t in tags if (z:=select(per,n,t,env))])
 (OUT/'Comparison tables.md').write_text('\n'.join(text),encoding='utf-8')
if __name__=='__main__':main()
