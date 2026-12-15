"""Append a balanced 100-player supplement to the first-run 2026 roster.

Run from Rosters. Inputs and generated artifacts are kept under ignored Local.
The pinned input archive is the scratch schedule/controller/FB integration.
Existing converted player records (including IDs, portraits and ratings) stay fixed.
"""
from collections import Counter
from csv import DictWriter
from pathlib import Path
from shutil import copyfile
import argparse
import json

import appearance, bio, build_roster as roster, distribution, match_overall, ratings

EXPECTED_TEMPLATES = 'a3a2f1472c0bf4058a14b824be70580e022113257cc7682e5a63196a188436de'
EXPECTED_TEAMS = '687e11308f14d7c93e3d1dc0c8cd7f313887467470e993e5c09f4e16ae1f1292'
TOTAL = 400
POSITIONS = 'QB HB FB WR TE LT LG C RG RT LE RE DT LOLB MLB ROLB CB FS SS K P'.split()


def sha(blob):
    return roster.sha256(blob).hexdigest()


def ranked(rows):
    return sorted(rows, key=lambda p: (-int(p['POVR']), int(p['PGID'])))


def select(existing, source):
    def pos(p):
        return int(p['PositionCode'])
    old_ids = {p['PGID'] for p in existing}
    clubs = Counter(pos(p) for p in existing if p['TGID'] != '1009')
    old_fas = [p for p in existing if p['TGID'] == '1009']
    before = Counter(map(pos, old_fas))
    available = ranked(p for p in source if p['TGID'] == '1009' and pos(p) < 21
                       and p['PGID'] not in old_ids)
    assert len(old_fas) == 300 and len(available) == 875
    by_pos = {i: [p for p in available if pos(p) == i] for i in range(21)}
    # Reserve only the shortfall below 14% of active clubs (minimum five).
    # FB/K/P have no reserve; any may still earn an unrestricted OVR slot.
    floors = {i: min(before[i]+len(by_pos[i]), max(5, (14*clubs[i]+50)//100))
              for i in range(21) if i not in (2,19,20)}
    forced = [p for i,g in floors.items() for p in by_pos[i][:max(0,g-before[i])]]
    need = TOTAL-len(old_fas)
    assert len(forced) <= need
    forced_ids = {p['PGID'] for p in forced}
    open_pool = [p for p in available if p['PGID'] not in forced_ids]
    added = ranked(forced+open_pool[:need-len(forced)])
    after = before+Counter(map(pos, added))
    assert sum(after.values()) == TOTAL and all(after[i]>=g for i,g in floors.items())
    ranks = {p['PGID']:('position minimum' if p['PGID'] in forced_ids else 'overall')
             for p in added}
    return added, ranks, clubs, before, after, floors


def write_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        writer = DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def build(root, out, suffix=""):
    a = (root/('data0/DB_TEMPLATES.dat'+suffix)).read_bytes()
    b = (root/('data0/DB_TEAMS.dat'+suffix)).read_bytes()
    assert sha(a)==EXPECTED_TEMPLATES and sha(b)==EXPECTED_TEAMS, 'Unexpected scratch archive baseline'
    original_src = Path('Local/M27')
    existing = roster.read(original_src/'candidate_pool.csv')
    added, ranks, clubs, before, after, floors = select(existing,roster.read(original_src/'players.csv'))
    # Use unmodified Astra inputs and methods in a separate working directory.
    stage = out/'M27'
    stage.mkdir(parents=True)
    (out/'Stock').mkdir()
    for name in ('NFL.csv','fields.csv'):
        copyfile(original_src.parent/'Stock'/name,out/'Stock'/name)
    for name in ('DCHT.csv','appearance.json','equipment.csv'):
        copyfile(original_src/name,stage/name)
    pool = existing+[dict(p,IR_Flag=0) for p in added]
    count = len(pool)
    assert count == 2332
    write_csv(stage/'candidate_pool.csv',pool)
    for module in (appearance,bio,roster,distribution,match_overall,ratings):
        module.SOURCE=stage
    ratings.project(count)
    distribution.experiment()
    match_overall.fit()
    bio.project(count)
    appearance.main()

    stock = roster.member((roster.ROOT/'DB_TEMPLATES.dat').read_bytes(),5)
    stock_players = [p for p in roster.records(stock,'PLAY') if p['TGID'] in roster.CLUBS]
    live_db = roster.member(a,5)
    old = roster.records(live_db,'PLAY')
    old_fa = roster.records(roster.member(b,228),'PLAY')
    assert len(old_fa)==300 and {p['PGID']:p for p in old_fa}=={p['PGID']:p for p in old if p['TGID']==1009}
    blocked={p['PGID'] for p in old}
    for i in range(len(roster.archive_layout(b)[1])):
        db=roster.member(b,i)
        if db[:4]==b'DB\0\x08' and 'PLAY' in roster.unpack(db):
            blocked.update(row['PGID'] for row in roster.records(db,'PLAY'))
    # Reuse the exact converter for player data; assign only unused expansion IDs
    # to new rows. Do not apply its pool-wide re-fit to the existing 2,232 players.
    _, lookup, _ = roster.convert(stock_players,blocked,count)
    spare=(i for i in range(18000,32767) if i not in blocked)
    new=[]
    report=[]
    for p in added:
        i=next(spare)
        row=dict(lookup[p['PGID']],PGID=i,POID=i,PSXP=0)
        new.append(row)
        report.append(dict(SourcePGID=p['PGID'],Name=p['Name'],Position=POSITIONS[int(p['PositionCode'])],
                           SourceOverall=p['POVR'],ConvertedOverall=row['POVR'],PGID=i,Reason=ranks[p['PGID']]))
    assert len({p['PGID'] for p in new})==100 and not any(p['PGID'] in blocked for p in new)
    chart=roster.records(live_db,'DCHT')
    new_chart=[dict(PGID=p['PGID'],TGID=1009,PPOS=p['PPOS'],ddep=0) for p in new]
    db1=roster.rebuild(live_db,dict(PLAY=old+new,DCHT=chart+new_chart))
    db2=roster.rebuild(roster.member(b,228),dict(PLAY=old_fa+new))
    x=roster.archive(a,{5:db1})
    y=roster.archive(b,{228:db2})
    for key,before_blob,after_blob,changed in (
        ('template',a,x,[5]),('team',b,y,[228])):
        assert [i for i in range(len(roster.archive_layout(before_blob)[1]))
                if roster.member(before_blob,i)!=roster.member(after_blob,i)]==changed,key
    assert roster.records(roster.member(x,5),'PLAY')==old+new
    assert roster.records(roster.member(x,5),'DCHT')==chart+new_chart
    assert roster.records(roster.member(y,228),'PLAY')==old_fa+new
    assert roster.unpack(roster.member(x,3))['DCHT'].cap>=len(new_chart)+1932
    (out/'DB_TEMPLATES.dat').write_bytes(x)
    (out/'DB_TEAMS.dat').write_bytes(y)
    write_csv(out/'supplement.csv',report)
    write_csv(out/'position-balance.csv',[dict(Position=s,Active=clubs[i],Before=before[i],
                  Minimum=floors.get(i,''),Added=after[i]-before[i],After=after[i])
                  for i,s in enumerate(POSITIONS)])
    receipt=dict(total=TOTAL,added=len(new),templates_sha256=sha(x),teams_sha256=sha(y),
                 position_minimum_picks=sum(r['Reason']=='position minimum' for r in report))
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
    print(json.dumps(receipt,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scratch_game',type=Path)
    parser.add_argument('new_local_output',type=Path)
    parser.add_argument('--baseline-suffix',choices=('', '.before-fa400.rollback'),default='')
    args=parser.parse_args()
    local=Path('Local').resolve()
    output=args.new_local_output.resolve()
    assert output.is_relative_to(local) and output!=local and not output.exists()
    build(args.scratch_game.resolve(),output,args.baseline_suffix)
