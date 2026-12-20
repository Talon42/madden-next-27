"""Stream nflverse 2004–2025 REG plays into the local career supplement.

Run from the repository root: python -B Rosters/career_stats_pbp.py
Move the existing output CSV before refreshing; never persists raw PBP.
"""
import concurrent.futures as futures,csv,gzip,hashlib,io,json,re,time,urllib.request
from collections import Counter
from pathlib import Path

root=Path(__file__).resolve().parent/"Working Data"/"CareerStats"
url="https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_{}.csv.gz"
cols=("passing_long","rushing_long","receiving_long","kickoff_return_long","punt_return_long","kickoff_return_tds","punt_return_tds","interception_return_long","interception_return_tds","def_fumble_return_tds","kickoffs","kickoff_touchbacks")

def good(p):
    return bool(re.fullmatch(r"00-\d{7}",p or ""))

def nz(v):
    return v not in ("","NA","NaN",None)

def integer(v):
    n=float(v); assert n.is_integer(); return int(n)

class Reader:
    def __init__(self,fp):
        self.fp=fp; self.h=hashlib.sha256(); self.n=0
    def read(self,n):
        b=self.fp.read(n)
        self.h.update(b); self.n+=len(b)
        return b

def process(yr):
    result={}; audit=Counter()
    def put(pid,key,v):
        if not good(pid) or not nz(v):return
        n=integer(v); rec=result.setdefault(pid,{})
        if key.endswith("_long"):rec[key]=max(n,rec.get(key,n))
        else:rec[key]=rec.get(key,0)+n
    req=urllib.request.Request(url.format(yr),headers={"User-Agent":"Python NFL stats aggregation"})
    with urllib.request.urlopen(req,timeout=35) as response:
      stream=Reader(response)
      with io.TextIOWrapper(gzip.GzipFile(fileobj=stream),encoding="utf-8-sig",newline="") as source:
        reader=csv.DictReader(source)
        required={"season","season_type","play_type","two_point_attempt","complete_pass","rush_attempt","passer_player_id","receiver_player_id","rusher_player_id","passing_yards","receiving_yards","rushing_yards","return_yards","kicker_player_id","kickoff_attempt","punt_attempt","touchback","return_touchdown","td_player_id","td_team","defteam","interception","interception_player_id","fumble_recovery_1_player_id","fumble_recovery_2_player_id","fumble_recovery_1_team","fumble_recovery_2_team","fumble_lost","lateral_receiver_player_id","lateral_receiving_yards","lateral_rusher_player_id","lateral_rushing_yards"}
        assert required<=set(reader.fieldnames),required-set(reader.fieldnames)
        for r in reader:
            if r['season_type']!='REG' or r['play_type'] in ('no_play','','NA') or r['two_point_attempt']=='1':continue
            assert int(r['season'])==yr
            audit["rows"]+=1
            if r['complete_pass']=='1':
                put(r['passer_player_id'],"passing_long",r['passing_yards'])
                put(r['receiver_player_id'],"receiving_long",r['receiving_yards'])
                put(r['lateral_receiver_player_id'],"receiving_long",r['lateral_receiving_yards'])
            if r['rush_attempt']=='1':
                put(r['rusher_player_id'],"rushing_long",r['rushing_yards'])
                put(r['lateral_rusher_player_id'],"rushing_long",r['lateral_rushing_yards'])
            for flag,role,prefix in [('kickoff_attempt','kickoff_returner','kickoff_return'),('punt_attempt','punt_returner','punt_return'),('interception','interception','interception_return')]:
                if r[flag]!='1':continue
                p=r[role+'_player_id']; lat=r['lateral_'+role+'_player_id']
                if good(p) and not good(lat):put(p,prefix+"_long",r['return_yards'])
                elif good(lat):audit[prefix+"_lateral_long_skipped"]+=1
                if r['return_touchdown']=='1' and good(r['td_player_id']) and r['td_player_id'] in (p,lat):put(r['td_player_id'],prefix+"_tds",1)
            if r['kickoff_attempt']=='1':
                put(r['kicker_player_id'],"kickoffs",1)
                if r['touchback']=='1':put(r['kicker_player_id'],"kickoff_touchbacks",1)
            td=r['td_player_id']
            if r['fumble_lost']=='1' and r['return_touchdown']=='1' and r['td_team']==r['defteam'] and good(td) and any(td==r[f'fumble_recovery_{i}_player_id'] and r[f'fumble_recovery_{i}_team']==r['defteam'] for i in [1,2]):
                put(td,"def_fumble_return_tds",1)
    return result,dict(year=yr,url=url.format(yr),sha256=stream.h.hexdigest(),bytes=stream.n,players=len(result),**audit)

def retry(yr):
    for i in range(3):
        try:return process(yr)
        except (OSError,TimeoutError) as e:
            if i==2:raise
            print(yr,'retry',e,flush=True);time.sleep(i+1)

def main():
    name=root/"pbp_player_reg_2004_2025.csv"
    if name.exists():
        raise FileExistsError(f"Move the existing snapshot first: {name}")
    root.mkdir(parents=True,exist_ok=True)
    data={}; receipts=[]
    with futures.ThreadPoolExecutor(max_workers=7) as pool:
        tasks={pool.submit(retry,yr):yr for yr in range(2004,2026)}
        for ft in futures.as_completed(tasks):
            yr=tasks[ft]; result,receipt=ft.result();data[yr]=result;receipts.append(receipt)
            print(yr,receipt['rows'],len(result),flush=True)
    with name.open("x",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=["player_id","season",*cols]);writer.writeheader()
        for yr,result in sorted(data.items()):
            for pid,r in sorted(result.items()):writer.writerow(dict(player_id=pid,season=yr,**r))
    report=dict(sources=sorted(receipts,key=lambda x:x['year']),output_sha256=hashlib.sha256(name.read_bytes()).hexdigest(),player_seasons=sum(map(len,data.values())),scope="Regular-season play-by-play, seasons 2004–2025; excluding no-plays and two-point tries. Longs are max across explicitly credited plays. Return lengths omit laterals where per-returner distances are unavailable. TDs require explicit scorer ID and return-type linkage; defensive fumble TDs require an opposing fumble and matching defensive recovery/scorer. Missing cells are no credited observation, not source-verified zero.")
    (root/"pbp_source_receipt.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(name, report["player_seasons"],report["output_sha256"])

if __name__=="__main__":
    main()
