"""Compare observed NFL snap workload to direct STA using the verified PFR crosswalk."""
from collections import defaultdict, Counter
import statistics as st
import numpy as np
from summarize import HERE, PROJECT, LOCAL, csv_rows, out, POSITIONS


def ranks(v):
    order=sorted(range(len(v)),key=lambda i:v[i]); result=np.zeros(len(v)); k=0
    while k<len(order):
        j=k+1
        while j<len(order) and v[order[j]]==v[order[k]]:j+=1
        result[order[k:j]]=(k+j-1)/2;k=j
    return result


def main():
    source=PROJECT/'Rosters/Working Data/CareerStats'
    cross={int(r['PGID']):r for r in csv_rows(source/'opening_identity_crosswalk.csv')}
    roster=csv_rows(LOCAL/'conversion_dry_run.csv'); ids=Counter(r['PFR_ID'] for r in cross.values() if r['PFR_ID']); snaps=defaultdict(list)
    for season in (2023,2024,2025):
        for r in csv_rows(source/f'snap_counts_{season}.csv'):
            if r['game_type']!='REG' or not r['pfr_player_id']:continue
            snaps[r['pfr_player_id']].append(r)
    rows=[]
    for r in roster:
        p=cross.get(int(r['PGID'])); valid=p is not None and p['POID']==r['POID'] and p['PFNA']==r['PFNA'] and p['PLNA']==r['PLNA'] and p['PFR_ID'] and ids[p['PFR_ID']]==1
        games=snaps.get(p['PFR_ID'],[]) if valid else []
        games=[g for g in games if sum(int(g[k]) for k in ('offense_snaps','defense_snaps','st_snaps'))>0]
        row={k:r[k] for k in ('PGID','PFNA','PLNA','PPOS','PAGE','PYRP','population','old_PSTA','old_PINJ','old_PTGH')}
        row.update(PFR_ID=p['PFR_ID'] if valid else '',match_status='unique verified crosswalk' if valid else 'missing or conflicting crosswalk',positive_snap_games=len(games) if games else None)
        row['mean_snaps_per_observed_game']=st.mean(sum(int(g[k]) for k in ('offense_snaps','defense_snaps','st_snaps')) for g in games) if games else None
        row['mean_max_phase_share']=st.mean(max(float(g[k]) for k in ('offense_pct','defense_pct','st_pct')) for g in games) if games else None
        row['share_games_with_60plus_snaps']=st.mean(sum(int(g[k]) for k in ('offense_snaps','defense_snaps','st_snaps'))>=60 for g in games) if games else None
        rows.append(row)
    out(LOCAL/'nfl_workload_players.csv',rows)
    stat=[]
    for pos in range(21):
        for pop in ('club','FA'):
            all_rows=[r for r in rows if int(r['PPOS'])==pos and r['population']==pop]
            for threshold in (1,8,24):
                q=[r for r in all_rows if r['positive_snap_games'] is not None and r['positive_snap_games']>=threshold]
                for metric in ('mean_snaps_per_observed_game','mean_max_phase_share','share_games_with_60plus_snaps'):
                    x=ranks([int(r['old_PSTA']) for r in q]); y=ranks([r[metric] for r in q]); corr=float(np.corrcoef(x,y)[0,1]) if len(q)>=8 and np.std(x)>0 and np.std(y)>0 else None
                    stat.append(dict(position=POSITIONS[pos],population=pop,minimum_observed_games=threshold,total=len(all_rows),qualified=len(q),metric=metric,spearman=corr))
    out(HERE/'nfl_workload.csv',stat)
    print('crosswalk',sum(r['match_status']=='unique verified crosswalk' for r in rows),'has games',sum(r['positive_snap_games'] is not None for r in rows))


if __name__=='__main__':main()
