"""Starter-only endpoint association across teams, within season and position."""
from collections import defaultdict
import numpy as np
import statistics as st
from summarize import HERE, LOCAL, csv_rows, numeric, out


def main():
    rows=[numeric(r) for r in csv_rows(LOCAL/'player_seasons.csv')]
    output=[]
    availability=[]
    predictors=['PINJ','PSTA','PTGH','PIMP','POVR','PAGE','PYRP','PAWR','PSPD','PSTR','PACC','PAGI']
    for run in sorted({r['run'] for r in rows}):
        starters=[r for r in rows if r['run']==run and r['TGID']==r['post_TGID'] and r['PPOS']==r['post_PPOS'] and not r['injury_rows'] and r['depth']==0]
        for listed in (0,1):
            group=[r for r in starters if bool(r['post_injury_rows'])==bool(listed)]
            games=[r['post_sgmp'] for r in group if r['post_sgmp'] is not None]
            starts=[r['post_sgms'] for r in group if r['post_sgms'] is not None]
            codes=[r['post_INJL'] for r in group if r['post_INJL'] is not None]
            ordinary=[x for x in codes if 24<=x<=253]
            availability.append(dict(run=run,post_listed=listed,n=len(group),games_known=len(games),mean_games=st.mean(games) if games else None,starts_known=len(starts),mean_starts=st.mean(starts) if starts else None,terminal=sum(x>=254 for x in codes),ordinary=len(ordinary),short=sum(x<24 for x in codes),mean_remaining_display_weeks=st.mean((x-24)//20+1 for x in ordinary) if ordinary else None,IR=sum(r['post_INIR']==1 for r in group)))
        for cohort in ('all_starters','opening_players','later_players'):
            q=[r for r in rows if r['run']==run and r['TGID']==r['post_TGID'] and r['PPOS']==r['post_PPOS'] and not r['injury_rows'] and r['depth']==0 and (cohort=='all_starters' or (r['opening_identity']==1)==(cohort=='opening_players'))]
            for outcome in ('post_injury','post_sgmp'):
                pp=[r for r in q if outcome!='post_sgmp' or r[outcome] is not None]
                a=np.asarray([[int(r['post_injury_rows']>0) if outcome=='post_injury' else r[outcome],*[r[p] for p in predictors]] for r in pp],float)
                groups=defaultdict(list)
                for i,r in enumerate(pp):groups[r['checkpoint'],r['PPOS']].append(i)
                for ix in groups.values():a[ix]-=a[ix].mean(axis=0)
                x=a[:,1:]; y=a[:,0]; co=np.linalg.lstsq(x,y,rcond=None)[0]
                # Cluster sandwich uncertainty for repeated career identities, conditional on the fitted specification.
                bread=np.linalg.pinv(x.T@x); residual=y-x@co; cl=defaultdict(lambda:np.zeros(x.shape[1]))
                for i,r in enumerate(pp):cl[tuple(r[k] for k in ('PGID','POID','PFNA','PLNA','PHGT','PCOL'))]+=x[i]*residual[i]
                meat=sum(np.outer(z,z) for z in cl.values()); se=np.sqrt(np.maximum(0,np.diag(bread@meat@bread)))
                for k,b,s in zip(predictors,co,se):output.append(dict(run=run,cohort=cohort,outcome=outcome,predictor=k,n=len(pp),players=len(cl),fixed_effect_cells=len(groups),coefficient=b,cluster_se=s,ci95_low=b-1.96*s,ci95_high=b+1.96*s))
    out(HERE/'starter_sensitivity.csv',output)
    out(HERE/'availability_summary.csv',availability)


if __name__=='__main__':main()
