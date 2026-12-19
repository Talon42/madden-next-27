"""Build static SVG charts from derived CSV tables, using no external assets."""
from html import escape
from pathlib import Path
from summarize import HERE, csv_rows


def make(name,title,subtitle,panels):
    width=1000; panel_h=235; height=110+panel_h*len(panels)
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
       '<rect width="100%" height="100%" fill="#fff"/>',
       '<g font-family="Segoe UI,Arial,sans-serif" fill="#203040">',
       f'<text x="35" y="42" font-size="25" font-weight="600">{escape(title)}</text>',
       f'<text x="35" y="70" font-size="14" fill="#576573">{escape(subtitle)}</text>']
    palette=['#2f72a6','#cf6c31','#378373','#8858a3']
    for i,(heading,labels,series,lo,hi,unit) in enumerate(panels):
        y0=95+i*panel_h; left=88; top=y0+36; plot_w=850; plot_h=145
        s.append(f'<text x="35" y="{y0+18}" font-size="17" font-weight="600">{escape(heading)}</text>')
        for j in range(5):
            v=lo+(hi-lo)*j/4; y=top+plot_h-(v-lo)/(hi-lo)*plot_h
            s.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left+plot_w}" y2="{y:.1f}" stroke="#e3e8ed"/>')
            s.append(f'<text x="{left-9}" y="{y+4:.1f}" font-size="12" text-anchor="end">{v:g}{unit}</text>')
        xs=[left+j*plot_w/max(1,len(labels)-1) for j in range(len(labels))]
        for x,label in zip(xs,labels):s.append(f'<text x="{x:.0f}" y="{top+plot_h+17}" font-size="12" text-anchor="middle">{escape(str(label))}</text>')
        for k,(legend,values) in enumerate(series):
            c=palette[k]; points=[(x,top+plot_h-(v-lo)/(hi-lo)*plot_h) for x,v in zip(xs,values)]
            s.append(f'<polyline fill="none" stroke="{c}" stroke-width="2.5" points="'+ ' '.join(f'{x:.1f},{y:.1f}' for x,y in points)+'"/>')
            for x,y in points:s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{c}"/>')
            x=92+k*216; y=y0+217
            s.append(f'<line x1="{x}" y1="{y-4}" x2="{x+20}" y2="{y-4}" stroke="{c}" stroke-width="3"/><text x="{x+26}" y="{y}" font-size="12">{escape(legend)}</text>')
    s.extend(['</g>','</svg>']); (HERE/name).write_text('\n'.join(s),encoding='utf8')


def charts():
    dist=csv_rows(HERE/'distribution.csv'); labels=['QB','HB','FB','WR','TE','LT','LG','C','RG','RT','LE','RE','DT','LOLB','MLB','ROLB','CB','FS','SS','K','P']
    snapshots=['stock','current','proposed']; panels=[]
    for rating in ('PIMP','PSTA','PINJ','PTGH'):
        ss=[]
        for snap in snapshots:
            values=[float(next(r['mean'] for r in dist if r['snapshot']==snap and r['population']=='club' and r['position']==p and r['rating']==rating)) for p in labels]
            ss.append((snap.title(),values))
        panels.append((rating,labels,ss,25,100,''))
    make('rating_distributions.svg','Club rating means by position','Stock Patch 6 and current/proposed opening roster, 0–99 rating units',panels)
    c=csv_rows(HERE/'checkpoint_summary.csv'); runs=sorted({r['run'] for r in c}); years=[2026,2030,2035,2040,2045,2050,2055]; panels=[]
    for rating in ('PSTA','PINJ','PTGH','PIMP'):
        ss=[]
        for run,legend in zip(runs,('Narrow baseline','Wide candidate')):
            vals=[float(next(r[rating+'_mean'] for r in c if r['run']==run and r['checkpoint']==f'Reg{y}' and r['population']=='club' and r['position']=='-1')) for y in years]
            ss.append((legend,vals))
        panels.append((rating,years,ss,40,100,''))
    make('franchise_rating_trends.svg','Durability and importance over 30 seasons','Club player means at regular-season opening. Changing cohorts, generated players and age progression.',panels)
    d=csv_rows(HERE/'injury_bins.csv'); panels=[]; bands=['0–59','60–69','70–79','80–89','90–99']; lows=[0,60,70,80,90]
    for rating in ('PINJ','PSTA','PTGH'):
        for subset,title in [('healthy_open','All matched, healthy at opening'),('healthy_first','Natural position first depth slot, healthy at opening')]:
            ss=[]
            for run,legend in zip(runs,('Narrow baseline','Wide candidate')):
                values=[100*float(next(r['prevalence'] for r in d if r['run']==run and r['position']=='-1' and r['subset']==subset and r['rating']==rating and r['lo']==str(x))) for x in lows]
                ss.append((legend,values))
            panels.append((f'{rating} — {title}',bands,ss,0,12,'%'))
    make('injury_prevalence.svg','End-of-season listed injury prevalence','Same team and position; records remaining at Post, not cumulative injury incidence.',panels)


if __name__=='__main__':charts()
