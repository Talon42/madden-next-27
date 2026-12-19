from calibrate import *
import html
porc=dict(zip('PCTH PKAC PTHA PPBK PRBK PACC PTAK PSPD PAGI PINJ PKPR PTHP PCAR PKRT PBTK PSTR PJMP PAWR'.split(),'PCAW PKAW PTAW PPBW PRBW PACW PTCW PSEW PAGW PINW PKPW PTPW PCRW PKRW PBTW PSTW PJUW PAWW'.split()))
fields=BASE+['POVR','PIMP']
labels=dict(zip(fields,'Speed Strength Awareness Agility Acceleration Catching Carrying Jump Tackle Throw_power Pass_block Run_block Kick_power Kick_accuracy Return Stamina Injury Toughness Break_tackle Throw_accuracy Overall Importance'.split()))
def detail(pos,k):
 if k in motion.MOVE:return 'Position quantiles and drill checks in measurements.csv. '+('Controlled speed effect unavailable. ' if pos=='QB' else '')+'Review within-position maxima in exceptions.csv.'
 if k in ['PSTR','PJMP']:return 'Combine bench or vertical offers a partial proxy only. '+('DL strength predicts sacks.' if pos in ['LE','RE','DT'] and k=='PSTR' else 'No validated point conversion.')
 if k=='PTHP':return 'Independent arm trait. QB controlled tests separate Y/A more than completion.'
 if k=='PKPR':return 'Keep leg strength. Specialist tests separate long FG rates and punt distance.'
 if k in ['PSTA','PINJ','PTGH','PKRT']:return 'No isolated dosage or role exposure evidence. Preserve source even if era medians differ.'
 if k=='PIMP':return 'Separate depth-dependent construct. Report current and raw only. No new depth inferred.'
 if k=='POVR':return 'Derived summary. Compare stored and recalculated. No independent write.'
 if pos=='QB' and k in ['PTHA','PAWR']:return 'Controlled completion and sack response. Compare QB Index and pass efficiency without player overrides.'
 if pos in ['K','P'] and k in ['PAWR','PKAC']:return 'Controlled FG accuracy effect stronger than punt accuracy. Awareness effect unresolved. Restrict both shifts.'
 if k in ['PRBK','PPBK'] and pos in policy.OL:return 'Unit rushing association stronger than sack prevention. Preserve pass/run specialization.'
 if pos=='HB' and k in ['PCAR','PBTK']:return 'Fumble rate and broken tackles support differentiation. Rushing EPA weak for individual rank.'
 if pos in ['WR','TE','HB'] and k in ['PCTH','PAWR']:return 'YAC, drop and role research confounded by opportunity. EPA ranks are a secondary check.'
 if k=='PTAK' and policy.rule(pos,k):return 'Tackle opportunities and defensive scheme confound event counts. Preserve tackling order where possible.'
 if policy.rule(pos,k):return 'Role-relevant estimator input. No isolated causal conversion. Bounded fit only.'
 return 'No defensible separate correction for this role. Preserve translated value.'
def generate(y,states,pl):
 native=read('porc').set_index('PPOS')
 assoc=read('association')
 assoc=assoc[assoc['subset']=='all']
 modern=modern_pool.copy()
 modern['PBTK']=modern.PBKT
 mapped=(modern[list(ACCURACY)].sum(axis=1)+1)//3
 decisions=[];stats=[];extras=[]
 qnames='min p10 p25 median p75 p90 p95 p99 max'.split()
 def describe(x):
  x=pd.to_numeric(pd.Series(x),errors='coerce').dropna()
  return [len(x),*np.percentile(x,[0,10,25,50,75,90,95,99,100])] if len(x) else [0]+[np.nan]*9
 for i,pos in enumerate(P):
  ix=active&(a.PPOS==i)
  j=modern.PPOS==i
  rawroom=modern[j];stock=old[old.PPOS==i]
  for k in 'PBCV PBSG PBSK PDRR PEGO PELU PFMS PHSN PLBK PLCE PLCI PLHT PLIB PLJM PLMC PLPE PLPM PLPO PLPR PLPU PLRL PLSA PLSC PLSM PLTR PLZC PMRR PPBF PPBS PPLA PRBF PRBS PTAD PTAM PTAS PTOR PTUP SRRN'.split():
   extras.append([pos,k,*describe(rawroom[k]),'composite input' if k in ACCURACY else 'archive only','no standalone 05 counterpart'])
  for k in fields:
   source=rawroom[k]
   comparable=mapped[j] if k=='PTHA' else source
   q05=describe(stock[k]);q27=describe(source);qm=describe(comparable)
   delta=qm[4]-q05[4]
   direction='higher' if delta>=3 else 'lower' if delta<=-3 else 'comparable'
   rc=linear(pos)[1].get(k,0)
   cat='physical' if k in fixed else 'insufficient' if k in ['PKRT','PSTA','PINJ','PTGH','PIMP'] else 'football skill'
   action='retain';cost=bound=0
   formula='Retain mapped input'
   if k in motion.MOVE:
    action='rescale';formula='Frozen movement_lookup by position and input'
   elif k=='POVR':action='recalibrate';formula='Derived only from unchanged estimator'
   elif k=='PIMP':formula='Current metadata retained. No proposed importance.'
   elif rc and policy.rule(pos,k):
    cost,bound=policy.rule(pos,k);action='recalibrate';formula='Bounded projection'
    if (pos,k) in prior_info:
     m,d=prior_info[pos,k]
     formula=f'Prior x - ({d:.2f}) exp(-0.5 ((x-{m})/16)^2), then bounded projection'
   ac=assoc[(assoc.position==pos)&(assoc.trait==k)]
   evidence=' | '.join(f'{r.outcome} {float(r.adjusted_rank_r):+.2f} n={r.n}' for r in ac.itertuples())
   confidence='low' if cat=='insufficient' or action=='recalibrate' else 'moderate'
   if k in motion.MOVE and pos in ['FB','K','P']:confidence='low'
   if (pos,k) in prior_info or (pos=='QB' and k in ['PAWR','PTHA']) or (pos in ['K','P'] and k=='PKAC') or k=='POVR':confidence='moderate'
   pc=porc.get(k)
   sources={'stock':stock[k],'RL5':source,'mapped_full':comparable}
   if k in BASE:
    sources.update(direct=orig.loc[ix,k],athletic=ath.loc[ix,k],corrected=pre.loc[ix,k],experimental=a.loc[ix,k],proposed=y.loc[ix,k])
    if action=='retain':assert orig.loc[a.PPOS==i,k].equals(y.loc[a.PPOS==i,k])
   elif k=='POVR':
    sources.update(direct=states['Direct'][ix],athletic=pl.Athletic_OVR[ix],corrected=pl.Corrected_OVR[ix],experimental=states['Current'][ix],proposed=states['Proposed'][ix])
   else:sources.update(direct=src.PIMP[ix],experimental=a.PIMP[ix],proposed=a.PIMP[ix])
   for sample,x in sources.items():stats.append([pos,k,sample,*describe(x)])
   decisions.append([pos,k,labels[k],cat,action,confidence,q05[4],q27[4],qm[4],delta,direction,np.median(sources['proposed']),pc,native.loc[i,pc] if pc else None,rc,cost,bound,formula,detail(pos,k),evidence])
 def table(data,cols,n):
  z=pd.DataFrame(data,columns=cols);out(z,n);return z
 summary=table(decisions,'position field label category action confidence stock50 raw50 mapped50 gap direction proposed50 PORC_code PORC_value estimator_per_point cost bound formula evidence adjusted_associations'.split(),'decisions')
 assert len(summary)==462
 table(stats,['position','field','sample','n',*qnames],'audit_quantiles')
 table(extras,['position','field','n',*qnames,'handling','reason'],'modern_only')
 doc=['''<!doctype html><meta charset="utf-8"><title>NEXT 27 · Rating decisions</title><style>body{font:15px Segoe UI,Arial;background:#eff3f6;margin:0;color:#203955}header{background:#17334e;color:white;padding:18px;position:sticky;top:0}select{font:inherit;padding:5px}main{max-width:1250px;margin:auto}article{display:none}article.on{display:block}table{border-collapse:collapse;background:white;width:100%}th,td{text-align:left;padding:10px;border-bottom:1px solid #dae3ea;vertical-align:top}tr:hover{background:#e4f4f2}summary{cursor:pointer;color:#006e64}small{color:#535e74}p{line-height:1.5}</style><header>NEXT 27 &nbsp; / &nbsp; Attribute audit &nbsp; <select onchange="document.querySelector('.on').classList.remove('on');document.getElementById(this.value).classList.add('on')">''']
 doc.extend(f'<option>{p}</option>' for p in P)
 doc.append('</select></header><main><p>Club medians in order of stock 05, original RL5, mapped RL5 and proposed. Source populations differ. PORC is a table weight. The next number is the unrounded project OVR change per point. Expand an action for constraints and historical evidence.</p>')
 for pos in P:
  doc.append(f'<article id="{pos}" class="{"on" if pos=="QB" else ""}"><table><tr><th>Rating</th><th>Class</th><th>05 / 27 / mapped / final</th><th>Scale</th><th>PORC / model</th><th>Decision and evidence</th></tr>')
  for r in summary[summary.position==pos].itertuples():
   pc='—' if not r.PORC_code else f'{r.PORC_value:g}'
   doc.append(f'<tr><td>{r.label.replace("_"," ")}<br><small>{r.field}</small></td><td>{r.category}</td><td>{r.stock50:g} / {r.raw50:g} / {r.mapped50:g} / {r.proposed50:g}</td><td>{r.direction}</td><td>{pc} / {r.estimator_per_point:g}</td><td><details><summary>{r.action} · {r.confidence}</summary><p>{r.formula} · cost {r.cost:g}, fit bound {r.bound:g}</p>{r.evidence}<p>{r.adjusted_associations}</p></details></td></tr>')
  doc.append('</table></article>')
 Path('Audit.html').write_text(''.join(doc)+'</main>',encoding='utf8')
