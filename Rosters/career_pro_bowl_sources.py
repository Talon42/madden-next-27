"""Resolve historic Pro Bowl rosters into the 2026 opening roster. Read-only to game files.

Requires the local NFL identity crosswalk, player identity table and BeautifulSoup.
Roster pages are secondary historical indexes; verify disputed names and coverage
against official NFL selections. Event year is one greater than season year.
"""
import csv,re,unicodedata,urllib.request,concurrent.futures,collections,hashlib,json
from pathlib import Path
from bs4 import BeautifulSoup
d=Path(__file__).resolve().parent / 'Working Data' / 'CareerStats'
def rows(p):
 with p.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def norm(s):return re.sub(r"[^a-z0-9]","",unicodedata.normalize("NFKD",s).casefold())
cross=rows(d/"opening_identity_crosswalk.csv")
universe=rows(d/"players_nflverse.csv")
byname=collections.defaultdict(dict)
for p in universe:
 for name in {p["display_name"],p["football_name"],p["first_name"]+" "+p["last_name"],p["common_first_name"]+" "+p["last_name"]}:
  if name.strip() and p["gsis_id"]: byname[norm(name)][p["gsis_id"]]=p
ix={p["GSIS_ID"]:p for p in cross if p["GSIS_ID"]}
aliases={"kevinbyardiii":"Kevin Byard","patricksurtainii":"Pat Surtain II","willanderson":"Will Anderson Jr.","marvindavidmoore":"David Moore","joshallenlinebacker":"Josh Hines-Allen","ajcoleiii":"A. J. Cole","cedrickwilsonjr":"Cedrick Wilson Jr.","patmahomes":"Patrick Mahomes"}
def grab(event):
 url=f"https://en.wikipedia.org/wiki/{event}_Pro_Bowl"+("_Games" if event>=2023 else "")
 raw=urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=15).read()
 s=BeautifulSoup(raw,"html.parser"); links=[]; tables=[]
 if event in (2014,2015,2016):
  for h in s.find_all(["h3","h4"]):
   if h.get_text().startswith(("Team ","Selected")):
    t=next(b for b in h.parent.next_siblings if getattr(b,"name",None))
    assert t.name=="table"
    tables.append(t)
  assert len(tables)==3
  for t in tables:links.extend(t.select("a[title]"))
 else:
  for t in s.find_all("table"):
   h=t.find("tr")
   if not h or not h.get_text(" ",strip=True).startswith("Position"):continue
   tables.append(t)
   for tr in t.find_all("tr")[1:]:
    for td in tr.find_all(["td","th"],recursive=False)[1:]: links.extend(td.select("a[title]"))
  assert len(tables)==6,(event,len(tables))
 matches={}; ambiguous=[]
 for a in links:
  name=a.get_text(" ",strip=True); title=a["title"]; k=norm(name)
  if re.search(r"\bseason\b|Cowboys$|Cowboys \(",title,flags=re.I):continue
  if k=="joshallen" and ("linebacker" in title or "defensive end" in title or not "quarterback" in title and (event==2020 or event==2024)): k="joshallenlinebacker"
  if k in aliases:k=norm(aliases[k])
  ps=list(byname[k].values())
  exact=[p for p in ps if norm(p["display_name"])==k]
  if exact:ps=exact
  prior=[p for p in ps if p["rookie_season"].isdigit() and int(p["rookie_season"])<=event-1 and (not p["last_season"].isdigit() or int(p["last_season"])>=event-1)]
  ps=prior
  pin={('lamarjackson','Lamar Jackson'):'00-0034796',('chrisjones','Chris Jones (defensive tackle, born 1994)'):'00-0032762',('connormcgovern','Connor McGovern (American football, born 1997)'):'00-0035679',('tylersmith','Tyler Smith (American football)'):'00-0037243',('byronyoung','Byron Young (linebacker)'):'00-0039137'}.get((k,title))
  if pin:ps=[x for x in ps if x['gsis_id']==pin]
  if len(ps)==1:
   p=ix.get(ps[0]["gsis_id"])
   if p:matches[p["PGID"]]=dict(season=event-1,award_code=14,player=p["nfl_name"],PGID=p["PGID"],POID=p["POID"],PFNA=p["PFNA"],PLNA=p["PLNA"],source_url=url)
  elif any(x["gsis_id"] in ix for x in ps):ambiguous.append((name,title,[(x["gsis_id"],x["display_name"]) for x in ps]))
 return event-1,matches,ambiguous,hashlib.sha256(raw).hexdigest(),url,len(links)
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex: results=list(ex.map(grab,range(2006,2027)))
out=[]; unver=[]
for year,m,a,sha,u,n in results:
 print(year,len(m),n,a); out.extend(m.values());unver.extend(a)
for name in ("Lamar Jackson","Marlon Humphrey","Kyle Hamilton","Josh Allen","Myles Garrett","Matthew Stafford","Aaron Rodgers","Shedeur Sanders","Travis Kelce","Russell Wilson","Jack Fox"):
 print(name,[(x["season"],x["PGID"]) for x in out if x["player"]==name])
if len(out)<450: raise ValueError("Unexpected coverage")
with (d/"nfl_pro_bowl_2005_2025.csv").open("w",encoding="utf-8",newline="") as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(sorted(out,key=lambda x:(x["season"],int(x["PGID"]))))
(d/"nfl_pro_bowl_source_receipt.json").write_text(json.dumps({"source":"Historical event rosters (original selections and named replacements); dates converted to NFL season", "seasons":[dict(season=y,url=u,sha256=sha,matched=len(m)) for y,m,a,sha,u,n in results],"unresolved":unver},indent=2),encoding="utf-8")
