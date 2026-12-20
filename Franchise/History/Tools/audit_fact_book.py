"""Reproduce the baseline from the official PDF. Usage: py audit_fact_book.py <pdf>."""
import pymupdf as f, re, collections, sys
d=f.open(sys.argv[1])
teamre=re.compile(r'(?m)^[ \t]*([*# \t]*[A-Z][^0-9\n\t]{1,43}?)[*#\u2020\u2021\u2022\u00b7 ]*\t[\t \n]*(\d{1,2})[\t \n]+(\d{1,2})[\t \n]+(\d{1,2})[\t \n]+(?:[01]?\.\d{3})(?=\s|$)')
yearre=re.compile(r'(?m)^[ \t]*(19[2-9]\d|20[0-2]\d)(?:[ \t]+(NFL|AFL|AAFC))?[* \t]*$')

records=[]
for i in range(383,418):
 s=d[i].get_text()
 ys=list(yearre.finditer(s))
 bounds=[0]+[a.start() for a in ys[1:]]+[len(s)]
 for j,(a,b) in enumerate(zip(bounds,bounds[1:])):
  matches=list(teamre.finditer(s,a,b))
  if i==384: matches=list(teamre.finditer(s))[j*32:(j+1)*32]
  if i==409: matches=list(teamre.finditer(s))[(1-j)*26:(2-j)*26]
  y,league=ys[j].group(1,2)
  for m in matches:
   records.append((int(y),league or '',m[1].strip(' *#\u2020\u2021'),int(m[2]),int(m[3]),int(m[4]),i+1))

mappings=[
 ('CHI','Chicago Bears','Chicago|Chicago Bears|Chi. Bears|Decatur Staleys|Chicago Staleys',1920),
 ('CIN','Cincinnati Bengals','Cincinnati',1968),
 ('BUF','Buffalo Bills','Buffalo',1960),
 ('DEN','Denver Broncos','Denver',1960),
 ('CLE','Cleveland Browns','Cleveland',1950),
 ('TB','Tampa Bay Buccaneers','Tampa Bay',1976),
 ('ARI','Arizona Cardinals','Chicago Cardinals|Chi. Cardinals|St. Louis|Phoenix|Arizona|Card-Pitt',1920),
 ('LAC','Los Angeles Chargers','L.A. Chargers|Los Angeles Chargers|San Diego',1960),
 ('KC','Kansas City Chiefs','Kansas City|Dallas Texans',1960),
 ('IND','Indianapolis Colts','Baltimore|Indianapolis',1953),
 ('DAL','Dallas Cowboys','Dallas|Dallas Cowboys',1960),
 ('MIA','Miami Dolphins','Miami',1966),
 ('PHI','Philadelphia Eagles','Philadelphia|Phil-Pitt',1933),
 ('ATL','Atlanta Falcons','Atlanta',1966),
 ('SF','San Francisco 49ers','San Francisco',1950),
 ('NYG','New York Giants','N.Y. Giants|New York Giants',1925),
 ('JAX','Jacksonville Jaguars','Jacksonville',1995),
 ('NYJ','New York Jets','N.Y. Jets|New York Jets|N.Y. Titans',1960),
 ('DET','Detroit Lions','Portsmouth Spartans|Portsmouth|Detroit',1930),
 ('GB','Green Bay Packers','Green Bay Packers|Green Bay',1921),
 ('CAR','Carolina Panthers','Carolina',1995),
 ('NE','New England Patriots','Boston Patriots|New England',1960),
 ('LV','Las Vegas Raiders','Oakland|Las Vegas|L.A. Raiders',1960),
 ('LAR','Los Angeles Rams','Los Angeles|St. Louis|L.A. Rams|Los Angeles Rams|Cleveland',1937),
 ('BAL','Baltimore Ravens','Baltimore',1996),
 ('WAS','Washington Commanders','Boston|Boston Braves|Washington',1932),
 ('NO','New Orleans Saints','New Orleans',1967),
 ('SEA','Seattle Seahawks','Seattle',1976),
 ('PIT','Pittsburgh Steelers','Pittsburgh|Phil-Pitt|Card-Pitt',1933),
 ('TEN','Tennessee Titans','Houston|Tennessee',1960),
 ('MIN','Minnesota Vikings','Minnesota',1961),
 ('HOU','Houston Texans','Houston',2002),
]
official={}
for code,full,_,_ in mappings:
 m=re.search(r'^'+re.escape(full)+r'(?: \d{1,2})?\s+(\d{1,4})\s+(\d{1,4})\s+(\d{1,2})\s',d[337].get_text(),re.M)
 assert m,full
 official[code]=tuple(map(int,m.groups()))
print('toid,team,wins,losses,ties,winning_seasons')
for toid,(code,full,names,start) in enumerate(mappings,1):
 seasons={}
 for y,l,n,w,loss,t,page in records:
  n=' '.join(n.replace(',','.').split())
  if l=='AAFC':
   if (code,n) not in (('CLE','Cle. Browns'),('SF','San Francisco')): continue
  elif y<start or n not in names.split('|'): continue
  if n in ('Card-Pitt','Phil-Pitt'): continue
  if code=='IND' and y>1983 and n!='Indianapolis': continue
  if code=='LAR' and not (n=='Cleveland' and y<=1945 or n=='St. Louis' and 1995<=y<=2015 or n not in ('Cleveland','St. Louis')): continue
  if code=='ARI' and n=='St. Louis' and not 1960<=y<=1987: continue
  if code=='TEN' and n=='Houston' and y>1996: continue
  if code=='WAS' and n=='Boston' and y>1936: continue
  if code=='CLE' and 1996<=y<=1998: continue
  assert y not in seasons, (code,y,n,seasons.get(y))
  seasons[y]=(w,loss,t,n,page)
 got=tuple(sum(row[k] for row in seasons.values()) for k in range(3))
 assert got==official[code], (code,got,official[code])
 print(toid,code,*official[code],sum(w>l for w,l,*_ in seasons.values()),sep=',')
