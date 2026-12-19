"""Madden 05 PC Patch 6 native tendency classifier, VA 0x705C90.

Replays the integer comparisons used by native editor caller 0x64AFD0.
PYRP=0 selects rookie thresholds. Codes 0/1 are position-specific and
2 usually means balanced. This is independent of stored Overall.
"""

def tendency(position, ratings, years_pro):
    p=int(position); rookie=int(years_pro)==0
    if not 0 <= p <= 20 or not 0 <= int(years_pro) <= 31:
        raise ValueError("Invalid position or experience")
    strength, agility, speed, acceleration, catching, break_tackle, tackle, pass_block, run_block, kick_power, kick_accuracy = (int(ratings[k]) for k in ("PSTR","PAGI","PSPD","PACC","PCTH","PBTK","PTAK","PPBK","PRBK","PKPR","PKAC"))
    s,g,v,a,c,b,t,pb,rb,k,q = strength,agility,speed,acceleration,catching,break_tackle,tackle,pass_block,run_block,kick_power,kick_accuracy
    if not all(0 <= x <= 99 for x in (s,g,v,a,c,b,t,pb,rb,k,q)):
        raise ValueError("Invalid tendency input rating")
    def pick(zero, one): return 0 if zero else 1 if one else 2
    if p==0:
        if v<=65 and g<=60 and a<=65: return 0
        return (1 if v>=70 else 2) if rookie else pick(False,v>=67 and g>=64 and a>=65)
    if p==1:
        return pick(v<=88 and b>=88 and s>=(65 if rookie else 70), (b<=70 and v>=88 and a>=86) if rookie else (b<=82 and v>=90 and g>=88 and a>=88))
    if p==2:
        return pick(pb>=55 and rb>=55 and c<=60, (c>=65 and pb<=55 and rb<=55) if rookie else (c>=65 and g>=65 and pb<=60 and rb<=60))
    if p==3:
        return pick((v<=88 and a<=90 and b>=50 and s>=50) if rookie else (v<=86 and a<=90 and c>=80), (v>=88 and a>=88 and b<=50 and s<=50) if rookie else (v>=90 and a>=88 and b<=50 and s<=50 and c<=75))
    if p==4:
        return pick(v<=65 and c<=(64 if rookie else 60) and rb>=(55 if rookie else 60) and pb>=(55 if rookie else 60), (v>=62 and c>=65) if rookie else (v>=65 and c>=70 and rb<=60 and pb<=60))
    if p in (5,6,7,8,9):
        if rookie: return 0 if pb<rb-5 else 1 if pb>rb+5 else 2
        run_floor=85 if p in (5,9) else 82
        pass_floor=85 if p in (6,8) else 82
        return pick(pb<rb and rb>=run_floor,pb>rb and pb>=pass_floor)
    if p in (10,11):
        return pick(v>=70 and g>=(55 if rookie else 70) and a>=(60 if rookie else 80),v<=67 and a<=79 and t>=(75 if rookie else 80) and s>=77)
    if p==12:
        if rookie: return pick(v>=55 and g>=50 and a>=65,v<=55 and a<=64 and t>=77 and s>=80)
        return pick(v>=60 and g>=60 and a>=80,v<=55 and a<=69 and t>=80 and s>=85)
    if p in (13,15):
        if rookie: return pick(v>=78 and g>=60 and a>=65 and s<=69,v<=79 and a<=82 and s>=70)
        return pick(v>=80 and g>=70 and a>=80 and s<=73,v<=79 and a<=82 and s>=70 and t>=80)
    if p==14:
        return pick(v>=72 and g>=70 and a>=60,v<=71 and s>=77) if rookie else pick(v>=76 and g>=70 and a>=75,v<=75 and s>=75 and t>=85)
    if p==16:
        return pick(v>=90 and g>=(70 if rookie else 88) and a>=(80 if rookie else 90),v<=89 and s>=56 and (not rookie or a<=79))
    if p==17:
        return pick(v>=85 and g>=65 and a>=65 and s<=59,s>=60) if rookie else pick(v>=85 and g>=84 and a>=84 and c>=60 and s<=61,s>=62 and t>=70)
    if p==18:
        return pick(v>=86 and g>=65 and a>=65 and s<=61,s>=62 and v<=85) if rookie else pick(v>=85 and g>=84 and a>=84 and c>=60 and s<=61,s>=62 and t>=75 and v<=87)
    if rookie:
        return pick(q<=(84 if p==19 else 80) and k>=88,q>=(85 if p==19 else 81) and (p==20 or k<=85))
    return pick(k>=q and k>=89,q>=85)
