"""Contract ledger and offline franchise experiments. Money is in native $10k units."""
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from math import ceil, floor
from statistics import mean, median
import random
import struct

from data import POS, GROUP, club, pick, first_drafted_contract, raw_schedule

UNIT = 10000
# Combined native positional requirements observed in roster warnings; remaining groups
# are estimates pending verification of the game's active/injured roster eligibility.
MINIMUM = {'QB':2,'HB':3,'WR':4,'TE':2,'T':4,'G':4,'C':2,'DE':4,'DT':3,
           'OLB':3,'MLB':2,'CB':4,'FS':2,'SS':2,'K':1,'P':1}
ROOM = 'QB HB FB WR TE T G C G T DE DE DT OLB MLB OLB CB FS SS K P'.split()
TARGET = [87,122,16,190,98,67,61,67,68,61,83,74,165,64,67,66,175,86,78,32,32]
TARGET_MEAN = [73.1,75.7,77,76.6,76.2,77.5,77,77,77,77,76,76,76,75,76,75,76,76,76,78,77]
TARGET_ELITE = [5,6,1,13,5,6,4,4,4,4,6,6,10,4,5,4,11,4,4,6,4]


def f32(x):
    return struct.unpack('<f',struct.pack('<f',x))[0]


def grown(value, rate, year):
    for _ in range(year):
        value = int(f32(f32(value)*f32(1+rate)))
    return value


def rounded(x):
    return int(x+0.5)


@dataclass(frozen=True)
class Deal:
    start: int
    base: tuple
    bonus: tuple
    source: str

    @property
    def end(self):
        return self.start+len(self.base)

    def hit(self, y):
        i = y-self.start
        return self.base[i]+self.bonus[i] if 0<=i<len(self.base) else 0

    def cash(self, y):
        i = y-self.start
        if not 0<=i<len(self.base):
            return 0
        return self.base[i]+(sum(self.bonus) if i==0 and self.source!='opening' else 0)

    def remaining_bonus(self, y):
        return sum(self.bonus[max(0,y-self.start):])

    def scaled(self, base_factor, bonus_factor):
        return replace(self, base=tuple(rounded(v*base_factor) for v in self.base),
                       bonus=tuple(rounded(v*bonus_factor) for v in self.bonus))


@dataclass
class Player:
    id: object
    pos: int
    ovr: int
    exp: int
    age: int
    team: int = -1
    deal: Deal = None
    drafted: int = 0
    previous: int = -1
    eligibility: str = 'available'


def player(k,p,deal=None):
    return Player(k,p['PPOS'],p['POVR'],p['PYRP'],p['PAGE'],p['TGID'] if club(p) else -1,deal,
                  eligibility=p.get('eligibility','unknown'))


def observed_deal(p,y,source='observed'):
    a,b=raw_schedule(p)
    return Deal(y-p['PCON']+p['PCYL'],a,b,source)


def cohort(p):
    age_band=0 if p.age<26 else 1 if p.age<30 else 2 if p.age<34 else 3
    return GROUP[p.pos],min(4,p.exp//3),tier(p),age_band


def tier(p):
    return min(3,max(0,(p.ovr-60)//10))


class Rules:
    def __init__(self, snap, cfg, candidate):
        self.snap=snap
        self.cfg=cfg
        self.c=candidate
        self.cap0=candidate.get('starting_cap',cfg['starting_cap'])
        self.cap_rate=candidate.get('cap_growth',cfg['cap_growth'])
        self.salary_rate=candidate.get('salary_growth',cfg['salary_growth'])
        self.caps=[grown(self.cap0,self.cap_rate,y) for y in range(30)]
        self.inflation=[(1+self.salary_rate)**y for y in range(30)]
        self.rookie=cfg['rookie_anchors']

    def cap(self,y):
        return self.caps[y]/UNIT

    def minimum(self,exp,y):
        floors=self.cfg.get('minimum_salaries',self.snap.floors)
        return ceil(floors[min(len(floors)-1,exp)]*self.inflation[y]/UNIT)

    def demand(self,p,y):
        g=GROUP[p.pos]; x=7 if p.ovr>=99 else max(0,min(7,(p.ovr-30)/10))
        i=floor(x); j=min(7,i+1); w=x-i
        def anchor(f,k):
            row=self.snap.bands[g,k]
            v=self.cfg.get('veteran_anchors',{}).get(str(g),{}).get(str(k),{}).get(f,row[f])
            if f=='SIDO':
                v*=self.c.get('veteran_base_multipliers',{}).get(str(k),1)
                v*=self.c.get('position_multipliers',{}).get(str(g),{}).get(str(k),1)
            return v
        def val(f):
            return ((1-w)*anchor(f,i)+w*anchor(f,j))*self.inflation[y]/UNIT
        bonus=val('SBID')
        total=val('SIDO')+bonus
        # Native SLRI ceiling verified. Row bounds are used only as optional sensitivity.
        if self.cfg['apply_band_limits']:
            total=max(val('SMID'),min(total,val('SMAD')))
        cap=self.cfg.get('offer_ceiling',self.snap.ceiling)*self.inflation[y]/UNIT
        return min(cap,max(self.minimum(p.exp,y),total)),bonus

    def inherited(self,deal):
        return deal.scaled(self.c.get('opening_base_multiplier',1),self.c.get('opening_bonus_multiplier',1))

    def rookie_deal(self,pick,y):
        for (a,x,b),(c,z,d) in zip(self.rookie,self.rookie[1:]):
            if a<=pick<=c:
                w=(pick-a)/(c-a)
                apy=rounded(x+(z-x)*w); sb=rounded(b+(d-b)*w)
                break
        else:
            raise ValueError('pick must be 1..224')
        multiplier=self.c.get('rookie_multiplier',1)
        cap=self.cap(y)
        bonus=rounded(cap*sb*multiplier/1e6/4)*4
        total=rounded(cap*apy*multiplier/1e6*4)
        # Observed native draft allocator rises roughly 30%/year. Increase total
        # until the estimated allocation satisfies each service floor.
        weights=[1,1.3,1.3**2,1.3**3]
        base=allocate(max(0,total-bonus),weights)
        while any(v<self.minimum(i,y) for i,v in enumerate(base)):
            needed=max(self.minimum(i,y)/weights[i]*sum(weights) for i in range(4))
            base=allocate(max(sum(base)+1,ceil(needed)),weights)
        return Deal(y,base,(bonus//4,)*4,'rookie')


def allocate(n,weights):
    total=sum(weights)
    if total<=0:
        weights=[1]*len(weights); total=len(weights)
    a=[floor(n*w/total) for w in weights]
    for i in range(n-sum(a)):
        a[-1-i]+=1
    return tuple(a)


def reprice_deal(deal, ratio, bonus_ratio):
    """Scale signed all-in value once, preserving schedule and bonus allocation."""
    if ratio==1 and bonus_ratio==1:
        return deal
    total=rounded(sum(deal.base+deal.bonus)*ratio)
    bonus=min(total,rounded(sum(deal.bonus)*bonus_ratio))
    if len(set(deal.bonus))==1:
        term=len(deal.base)
        bonus=min(total//term,rounded(bonus/term))*term
    return replace(deal,base=allocate(total-bonus,deal.base),bonus=allocate(bonus,deal.bonus))


class Empirical:
    """Fit only the selected complete early period of the latest build."""
    def __init__(self,snapshots,rules):
        self.transitions=defaultdict(list)
        self.fallback=defaultdict(list)
        self.age_fallback=defaultdict(list)
        self.fa_transitions=defaultdict(list)
        self.prices=defaultdict(list)
        self.terms=defaultdict(list)
        self.rookies=defaultdict(list)
        self.native_rookie_deals=defaultdict(list)
        self.depth=defaultdict(list)
        self.renewal=defaultdict(list)
        self.cut=defaultdict(list)
        self.recontract=defaultdict(list)
        self.recontract_pooled=defaultdict(list)
        self.reset_schedules=defaultdict(list)
        self.reset_schedules_pooled=defaultdict(list)
        for prior,snap in zip(snapshots,snapshots[1:]):
            y=snap.year-2026
            for k,a in prior.players.items():
                p=player(k,a); b=snap.players.get(k)
                if p.team<0:
                    self.fa_transitions[cohort(p)[-1],tier(p)].append(
                        (b is None,0 if b is None else b['POVR']-a['POVR']))
                    continue
                # The archived intervention log records manual Cincinnati
                # cuts during 2028, 2029 and 2032, before the next Reg save.
                if prior.profile=='observed_latest' and prior.year in (2028,2029,2032) and prior.teams[p.team]['TSNA']=='CIN':
                    continue
                retired=b is None
                delta=0 if retired else b['POVR']-a['POVR']
                self.transitions[cohort(p)].append((retired,delta))
                self.fallback[GROUP[p.pos],min(4,p.exp//3),tier(p)].append((retired,delta))
                self.age_fallback[cohort(p)[-1],tier(p)].append((retired,delta))
                expiring=a['PCYL']==1
                if expiring and not retired:
                    self.renewal[tier(p)].append(b['TGID']==a['TGID'])
                if not expiring and not retired:
                    self.cut[tier(p)].append(b['TGID']!=a['TGID'])
                    if b['TGID']==a['TGID']:
                        changed=b['PCYL']==b['PCON'] and raw_schedule(a)!=raw_schedule(b)
                        self.recontract[GROUP[p.pos],tier(p),min(3,p.exp//3)].append(changed)
                        self.recontract_pooled[tier(p)].append(changed)
                        if changed and a['PCYL']>1:
                            committed=observed_deal(a,0).hit(1)
                            if committed>0:
                                base,bonus=raw_schedule(b)
                                sample=(base,bonus,committed)
                                self.reset_schedules[min(4,a['PCYL']),tier(p)].append(sample)
                                self.reset_schedules_pooled[tier(p)].append(sample)
            for k,b in snap.players.items():
                p=player(k,b)
                if b['PYRP']==0:
                    self.rookies[(b['PDRO'] if pick(b) else 8)].append((p.pos,p.ovr,p.age))
                    if club(b) and first_drafted_contract(b):
                        base,bonus=raw_schedule(b)
                        self.native_rookie_deals[b['PDRO']].append((base,bonus,snap.cap))
                if not club(b): continue
                if b['PCYL']==b['PCON'] and b['PCON'] and p.exp>0:
                    d=observed_deal(b,y)
                    ask,expected_bonus=rules.demand(p,y)
                    ratio=sum(d.base+d.bonus)/len(d.base)/max(1,ask)
                    self.prices[GROUP[p.pos],tier(p)].append(max(.35,min(2.5,ratio)))
                    bonus_ratio=sum(d.bonus)/len(d.base)/expected_bonus if expected_bonus else 0
                    self.terms[tier(p)].append((len(d.base),d.base,sum(d.bonus)/max(1,sum(d.base+d.bonus)),min(4,bonus_ratio)))
            for team in snap.teams:
                self.depth[team].append(Counter(p['PPOS'] for p in snap.players.values() if p['TGID']==team))

    def transition(self,p,rng):
        choices=self.transitions[cohort(p)]
        if len(choices)<12: choices=self.fallback[cohort(p)[:3]]
        if len(choices)<12: choices=self.age_fallback[cohort(p)[-1],tier(p)]
        return rng.choice(choices) if choices else (p.exp>13,-2)

    def free_agent_transition(self,p,rng,cpu):
        choices=self.fa_transitions[cohort(p)[-1],tier(p)]
        if not choices:
            return rng.random()<cpu['fa_exit_probability'], -1
        exits=sum(x[0] for x in choices)/len(choices)
        if rng.random()<min(1,exits*cpu['fa_exit_multiplier']):
            return True,0
        return False,rng.choice([delta for gone,delta in choices if not gone] or [-1])

    def new_deal(self,p,y,rules,rng):
        ask,bonus=rules.demand(p,y)
        ratios=self.prices[GROUP[p.pos],tier(p)] or [1]
        term,shape,bshare,bonus_ratio=rng.choice(self.terms[tier(p)] or [(2,(1,1.2),.1,1)])
        ratio=rng.choice(ratios)*rules.cfg['cpu']['signed_price_multiplier']
        total=rounded(min(ask*ratio,rules.cfg.get('offer_ceiling',rules.snap.ceiling)*rules.inflation[y]/UNIT)*term)
        # Empirical signed bonus share; preserve constant annual bonus and
        # empirical base profile independently of the demand quote.
        annual_bonus=rounded(bonus*bonus_ratio) if bonus else rounded(total*bshare/term)
        bonus=min(total//term,annual_bonus)*term
        base=allocate(max(0,total-bonus),shape)
        floors=[rules.minimum(p.exp+i,y) for i in range(term)]
        base=tuple(max(a,b) for a,b in zip(base,floors))
        return Deal(y,base,(bonus//term,)*term,'veteran' if p.exp else 'undrafted')

    def draft_deal(self,pick_number,y,rules,rng):
        if rules.snap.rookie_mode=='slot4' or rules.c.get('rookie_overlay')=='modern':
            return rules.rookie_deal(pick_number,y)
        round_number=(pick_number-1)//32+1
        samples=self.native_rookie_deals[round_number]
        if not samples:
            samples=[d for group in self.native_rookie_deals.values() for d in group]
        if not samples:
            raise ValueError('Legacy rookie estimate needs earlier native rookie deals')
        base,bonus,cap=rng.choice(samples)
        ratio=rules.cap(y)*UNIT/cap
        return Deal(y,tuple(rounded(v*ratio) for v in base),tuple(rounded(v*ratio) for v in bonus),'rookie_legacy')

    def recontract_probability(self,p):
        group=(GROUP[p.pos],tier(p),min(3,max(0,p.exp-1)//3))
        sample=self.recontract[group]
        if len(sample)<20:
            sample=self.recontract_pooled[tier(p)]
        return mean(sample) if sample else 0

    def schedule_linked_recontract(self,p,y,rules,rng):
        """Sample a new observed reset schedule relative to its prior commitment.

        This is a contract change of unknown route, never a reprice of a
        continuing deal. Only earlier realized resets supply the sample.
        """
        choices=self.reset_schedules[min(4,p.deal.end-y+1),tier(p)]
        if len(choices)<12: choices=self.reset_schedules_pooled[tier(p)]
        if not choices: return None
        base,bonus,previous_hit=rng.choice(choices)
        ratio=p.deal.hit(y)/previous_hit
        base=tuple(max(rounded(v*ratio),rules.minimum(p.exp+i,y)) for i,v in enumerate(base))
        bonus=tuple(rounded(v*ratio) for v in bonus)
        return Deal(y,base,bonus,'unknown_recontract')


def state_from(snap,rules):
    people={}
    for k,p in snap.players.items():
        d=rules.inherited(observed_deal(p,0,'opening')) if club(p) else None
        people[k]=player(k,p,d)
    return people


def group_counts(roster):
    return Counter(ROOM[p.pos] for p in roster)


def availability_bounds(roster,cfg):
    available=[p for p in roster if p.eligibility=='available']
    possible=[p for p in roster if p.eligibility!='unavailable']
    def shortage(pool):
        counts=group_counts(pool)
        deficits={g:max(0,n-counts[g]) for g,n in cfg['minimum_positions'].items()}
        return deficits,max(sum(deficits.values()),cfg['minimum_roster']-len(pool),0)
    low,lo=shortage(possible); high,hi=shortage(available)
    return low,high,lo,hi,len(available),len(possible)


def describe(year,rules,people,dead,labels,actual=None,events=None,cap_override=None):
    cap=rules.cap(year) if cap_override is None else cap_override/UNIT
    season=rules.snap.year+year
    roster=defaultdict(list)
    for p in people.values():
        if p.team>=0: roster[p.team].append(p)
    club_rows=[]; shares=defaultdict(lambda:[0,0,0]); players=[]; ledger=[]
    for team in range(32):
        pool=roster[team]; hits=sorted((p.deal.hit(year) for p in pool),reverse=True)
        cash=sum(p.deal.cash(year) for p in pool)
        payroll=sum(hits); penalty=dead.get(team,0); room=cap-payroll-penalty
        shortages,possible_shortages,blocked,possible_blocked,eligible_low,eligible_high=availability_bounds(pool,rules.cfg)
        missing=sum(shortages.values()); minfloor=rules.minimum(0,year)
        injury_floor=rules.minimum(rules.cfg['replacement_experience'],year)
        cache_delta=None; slot_errors=None
        if actual:
            t=actual.teams[team]; native=[p for p in actual.players.values() if p['TGID']==team]
            cache_delta=(t['TMSA']-sum(p['PCSA'] for p in native)-t['TCP0'])*UNIT
            slot_errors=sum(observed_deal(p,year).hit(year)!=p['PCSA'] for p in native)
        club_rows.append(dict(year=year+1,season=season,team=labels[team],team_id=team,players=len(pool),stars=sum(p.ovr>=90 for p in pool),
            cap_usd=round(cap*UNIT),player_cap_usd=payroll*UNIT,dead_usd=penalty*UNIT,cash_usd=cash*UNIT,
            usage=(payroll+penalty)/cap,room_usd=round(room*UNIT),top5_share=sum(hits[:5])/max(1,payroll),
            top5_cap_share=sum(hits[:5])/cap,missing_positions=missing,missing_detail=' '.join(f'{k}:{v}' for k,v in shortages.items() if v),
            possible_missing_positions=sum(possible_shortages.values()),possible_missing_detail=' '.join(f'{k}:{v}' for k,v in possible_shortages.items() if v),
            eligible_min=eligible_low,eligible_max=eligible_high,blocked_slots_possible=possible_blocked,
            blocked_slots=blocked,over_max=len(pool)>rules.cfg['maximum_roster'],cannot_fill_floor=room<blocked*minfloor,
            replacement_floor_usd=injury_floor*UNIT, no_2_replacements=room<blocked*minfloor+2*injury_floor,
            no_3_replacements=room<blocked*minfloor+3*injury_floor,
            no_2_replacements_possible=room<possible_blocked*minfloor+2*injury_floor,
            no_3_replacements_possible=room<possible_blocked*minfloor+3*injury_floor,
            cannot_fill_floor_possible=room<possible_blocked*minfloor,
            cache_residual_usd=cache_delta,slot_errors=slot_errors))
        for p in pool:
            hit=p.deal.hit(year); pcash=p.deal.cash(year)
            if rules.cfg.get('emit_ledger'):
                i=year-p.deal.start
                ledger.append(dict(year=year+1,season=season,team=labels[team],team_id=team,player=str(p.id),position=POS[p.pos],
                    ovr=p.ovr,experience=p.exp,source=p.deal.source,signing_season=p.deal.start+rules.snap.year,
                    previous_team=labels.get(p.previous,''),previous_team_id=p.previous,eligibility=p.eligibility,
                    term=len(p.deal.base),years_remaining=p.deal.end-year,base_usd=p.deal.base[i]*UNIT,
                    bonus_allocation_usd=p.deal.bonus[i]*UNIT,cap_hit_usd=hit*UNIT,cash_usd=pcash*UNIT,
                    future_bonus_usd=p.deal.remaining_bonus(year+1)*UNIT))
            exp_bucket='12+' if p.exp>=12 else f'{p.exp//3*3}-{p.exp//3*3+2}'
            for axis,bucket in [('position',POS[p.pos]),('ovr',str(p.ovr//5*5)+'-'+str(min(99,p.ovr//5*5+4))),('experience',exp_bucket),('obligation',p.deal.source)]:
                line=shares[axis,bucket]; line[0]+=1; line[1]+=hit; line[2]+=pcash
    total=sum(r['player_cap_usd'] for r in club_rows); cash=sum(r['cash_usd'] for r in club_rows)
    for (axis,bucket),(count,hit,paid) in sorted(shares.items()):
        players.append(dict(year=year+1,season=season,axis=axis,bucket=bucket,count=count,player_cap_usd=hit*UNIT,
            player_cap_share=hit*UNIT/max(1,total),cash_usd=paid*UNIT,cash_share=paid*UNIT/max(1,cash)))
    ufa=[p for p in people.values() if p.team<0 and p.ovr>=85]
    room=sorted(r['room_usd'] for r in club_rows)
    stats=dict(year=year+1,season=season,cap_usd=round(cap*UNIT),player_cap_usd=total,cash_usd=cash,
        dead_usd=sum(r['dead_usd'] for r in club_rows),usage=mean(r['usage'] for r in club_rows),
        min_room_usd=room[0],p10_room_usd=room[3],median_room_usd=median(room),p90_room_usd=room[28],max_room_usd=room[-1],
        clubs_near_cap=sum(r['room_usd']<cap*UNIT*.02 for r in club_rows),clubs_under_5m=sum(r['room_usd']<5_000_000 for r in club_rows),clubs_over_cap=sum(r['room_usd']<0 for r in club_rows),
        blocked_clubs=sum(bool(r['blocked_slots'] or r['over_max']) for r in club_rows),
        possible_blocked_clubs=sum(bool(r['blocked_slots_possible'] or r['over_max']) for r in club_rows),
        cannot_fill_floor=sum(r['cannot_fill_floor'] for r in club_rows),no_2_replacements=sum(r['no_2_replacements'] for r in club_rows),
        no_3_replacements=sum(r['no_3_replacements'] for r in club_rows),top5_share=mean(r['top5_share'] for r in club_rows),
        no_3_replacements_possible=sum(r['no_3_replacements_possible'] for r in club_rows),
        players=sum(r['players'] for r in club_rows),stars=sum(r['stars'] for r in club_rows),unsigned85=len(ufa),unsigned90=sum(p.ovr>=90 for p in ufa),
        cache_residual_clubs=sum(bool(r['cache_residual_usd']) for r in club_rows),cache_absolute_usd=sum(abs(r['cache_residual_usd'] or 0) for r in club_rows),
        **(events or {}))
    free=[dict(year=year+1,season=season,player=str(p.id),position=POS[p.pos],ovr=p.ovr,experience=p.exp,
               model_demand_usd=round(rules.demand(p,year)[0]*UNIT)) for p in sorted(ufa,key=lambda p:-p.ovr)]
    return stats,club_rows,players,free,ledger


def replay(snapshots,rules,original):
    prior={}; active={}; old_deals={}; result=[]
    for y,snap in enumerate(snapshots):
        people={}; new_deals={}; baseline_deals={}; delta=Counter(); new_count=0; uncertain=0
        for k,p in snap.players.items():
            if not club(p): people[k]=player(k,p); continue
            original_deal=observed_deal(p,y,'opening' if y==0 else 'observed')
            old=prior.get(k)
            same=old is not None and club(old) and original_deal.start==old_deals[k].start and raw_schedule(p)==raw_schedule(old)
            if y==0:
                d=rules.inherited(original_deal)
            elif same:
                d=active[k]
            else:
                new_count+=1; subject=player(k,p)
                signed=max(0,original_deal.start)
                if signed!=y: uncertain+=1
                if first_drafted_contract(p) and original.snap.rookie_mode=='slot4':
                    a=original.rookie_deal(pick(p),signed); b=rules.rookie_deal(pick(p),signed)
                    d=original_deal.scaled(sum(b.base)/max(1,sum(a.base)),sum(b.bonus)/max(1,sum(a.bonus)))
                    d=replace(d,source='rookie')
                elif first_drafted_contract(p):
                    d=replace(original_deal,source='rookie_legacy')
                    if rules.c.get('rookie_overlay')=='modern':
                        modern=rules.rookie_deal(pick(p),signed)
                        scale=len(d.base)/4
                        total=rounded(sum(modern.base+modern.bonus)*scale)
                        bonus=min(total,rounded(sum(modern.bonus)*scale))
                        d=replace(d,base=allocate(total-bonus,d.base),bonus=allocate(bonus,d.bonus),source='rookie_overlay_estimate')
                else:
                    a,ab=original.demand(subject,signed); b,bb=rules.demand(subject,signed)
                    # Observed signed amount/shape preserved; demand ratio is a counterfactual estimate.
                    d=reprice_deal(original_deal,b/max(1,a),bb/ab if ab else b/max(1,a))
                    d=replace(d,source='veteran' if subject.exp else 'undrafted')
            new_deals[k]=d; baseline_deals[k]=original_deal; people[k]=player(k,p,d)
        for k,d in active.items():
            if k not in new_deals or new_deals[k].start!=d.start or snap.players[k]['TGID']!=prior[k]['TGID']:
                if d.end>y and (k not in new_deals or snap.players[k]['TGID']!=prior[k]['TGID']):
                    delta[prior[k]['TGID']]+=d.remaining_bonus(y)-old_deals[k].remaining_bonus(y)
        dead={i:max(0,t['TCP0']+delta[i]) for i,t in snap.teams.items()}
        captured_cap=snap.cap if rules.cap0==original.cap0 and rules.cap_rate==original.cap_rate else None
        result.append(describe(y,rules,people,dead,{i:t['TSNA'] for i,t in snap.teams.items()},snap,
            {'new_signings':new_count,'ambiguous_signing_year':uncertain,'estimated_dead_delta_usd':sum(delta.values())*UNIT,
             'saved_cap_usd':snap.cap,'cap_path_difference_usd':round(rules.cap(y)*UNIT)-snap.cap,
             'rookie_policy':'modern_overlay_estimate' if original.snap.rookie_mode!='slot4' and rules.c.get('rookie_overlay')=='modern' else original.snap.rookie_mode},captured_cap))
        prior=snap.players; active=new_deals; old_deals=baseline_deals
    return result


def synthetic(opener, rules, empirical, seed, assumption, seasons=30):
    cfg=rules.cfg; cpu=cfg['cpu']; people=state_from(opener,rules)
    labels={i:t['TSNA'] for i,t in opener.teams.items()}
    dead={i:t['TCP0'] for i,t in opener.teams.items()}
    result=[describe(0,rules,people,dead,labels,opener)]
    opener_depth={i:Counter(p.pos for p in people.values() if p.team==i) for i in range(32)}
    league_depth=Counter(p.pos for p in people.values() if p.team>=0)
    renewal_rate={i:mean(empirical.renewal[i] or [.4])*cpu['renewal_multiplier'] for i in range(4)}
    cut_rate={i:mean(empirical.cut[i] or [.04])*cpu['cut_multiplier'] for i in range(4)}
    for y in range(1,seasons):
        rng_year=opener.year-2026+y
        rng=random.Random(seed*100003+rng_year*7919)
        market=random.Random(seed*100019+rng_year*7907)
        draft_rng=random.Random(seed*100043+rng_year*7883)
        cap=rules.cap(y)
        dead=Counter({i:t['TCP1'] for i,t in opener.teams.items()}) if y==1 else Counter()
        rosters={i:[] for i in range(32)}; costs=Counter(); counters=Counter()
        # Soft positional feedback changes transition probabilities, never assigns quotas.
        by_pos=defaultdict(list)
        for p in people.values():
            if p.team>=0: by_pos[p.pos].append(p.ovr)
        feedback={}
        for pos in range(21):
            vals=by_pos[pos] or [70]
            target_mean=cfg['target_mean_ovr'][pos]
            target_elite=cfg['target_elite_counts'][pos]/max(1,cfg['target_position_counts'][pos])
            feedback[pos]=(target_mean-mean(vals),target_elite-sum(v>=90 for v in vals)/len(vals))
        expired=[]
        for k,p in list(people.items()):
            p.previous=p.team
            p.eligibility='available' # future injury/active status is unspecified in synthetic forecasts
            if p.team<0:
                # Week 1-to-Week 1 matched free agents age and accrue service.
                gone,change=empirical.free_agent_transition(p,rng,cpu)
                if gone:
                    del people[k]; continue
                p.ovr=max(40,min(99,p.ovr+change)); p.age+=1; p.exp+=1
                continue
            exit_career,delta=empirical.transition(p,rng)
            p.age+=1; p.exp+=1
            if exit_career:
                if p.deal.end>y:
                    dead[p.team]+=p.deal.remaining_bonus(y)
                    counters['early_exits']+=1
                del people[k]; counters['retired_or_exited']+=1; continue
            if assumption=='target':
                gap,elite=feedback[p.pos]
                delta+=rng.gauss(gap*cpu['target_feedback']+(elite*12 if p.ovr>=82 else 0),.6)
            p.ovr=max(40,min(99,rounded(p.ovr+delta)))
            if p.deal.end<=y:
                p.team=-1; p.deal=None; expired.append(p); counters['expirations']+=1
            else:
                rosters[p.team].append(p); costs[p.team]+=p.deal.hit(y)
        for team in range(32):
            costs[team]+=dead[team]
        if cpu.get('allow_early_recontract',False):
            # Earlier matching Week 1 saves show same-club contracts restarting
            # before expiry. Route unknown; treat as a contract replacement, not
            # a release. The current-year cap must accommodate the new schedule.
            recontract_rng=random.Random(seed*100057+rng_year*7879)
            linked_rng=random.Random(seed*100069+rng_year*7877)
            for team,pool in rosters.items():
                for p in pool:
                    if recontract_rng.random()>=empirical.recontract_probability(p):
                        continue
                    # Keep the same trigger and ordinary-price draws in both
                    # variants; linked prices have an independent draw stream.
                    deal=empirical.new_deal(p,y,rules,recontract_rng)
                    if cpu.get('schedule_linked_recontract',False):
                        deal=empirical.schedule_linked_recontract(p,y,rules,linked_rng)
                        if deal is None: continue
                    delta=deal.hit(y)-p.deal.hit(y)
                    if costs[team]+delta<=cap:
                        costs[team]+=delta
                        p.deal=replace(deal,source='unknown_recontract')
                        counters['early_contract_replacements']+=1
        goals={}
        for team in range(32):
            if assumption=='target':
                # Scale the actual depth preference only in expectation. Stochastic
                # rounding retains individual club variation and avoids league quotas.
                goal=Counter()
                for pos in range(21):
                    desired=opener_depth[team][pos]*cfg['target_position_counts'][pos]/max(1,league_depth[pos])
                    goal[pos]=floor(desired)+(rng.random()<desired-floor(desired))
                    if rng.random()<.20: goal[pos]=max(0,goal[pos]+rng.choice([-1,1]))
            else:
                goal=empirical.depth[team][rng.randrange(len(empirical.depth[team]))].copy()
                # One observed club/year depth sample, drifting with individual team preferences.
                for pos in range(21):
                    if rng.random()<.12: goal[pos]=max(0,goal[pos]+rng.choice([-1,1]))
            goals[team]=goal
        room_counts={i:group_counts(rosters[i]) for i in range(32)}
        pos_counts={i:Counter(p.pos for p in rosters[i]) for i in range(32)}
        def need(team,pos):
            return (room_counts[team][ROOM[pos]]<cfg['minimum_positions'].get(ROOM[pos],0),
                    pos_counts[team][pos]<goals[team][pos])
        def sign(p,team,deal):
            p.team=team; p.deal=deal; rosters[team].append(p); costs[team]+=deal.hit(y)
            pos_counts[team][p.pos]+=1; room_counts[team][ROOM[p.pos]]+=1
        def cut(p,team):
            hit=p.deal.hit(y); acceleration=p.deal.remaining_bonus(y)
            costs[team]+=acceleration-hit; dead[team]+=acceleration
            rosters[team].remove(p); pos_counts[team][p.pos]-=1; room_counts[team][ROOM[p.pos]]-=1
            p.team=-1; p.deal=None; counters['cuts']+=1
        # Cuts are based on depth, age/rating and current cap; no future cap knowledge.
        for team,pool in rosters.items():
            for p in sorted(pool.copy(),key=lambda q:(q.ovr,-q.deal.hit(y))):
                extra=not any(need(team,p.pos)) and pos_counts[team][p.pos]>goals[team][p.pos]
                pressure=costs[team]>cap
                probability=cut_rate[tier(p)]
                if room_counts[team][ROOM[p.pos]]>cfg['minimum_positions'].get(ROOM[p.pos],0) and (pressure or (extra and rng.random()<probability)):
                    if p.deal.hit(y)>p.deal.remaining_bonus(y) or not pressure: cut(p,team)
        # Teams have heterogeneous draft picks each round and prioritize positions.
        strength={i:mean([p.ovr for p in sorted(rosters[i],key=lambda p:-p.ovr)[:22]] or [60]) for i in range(32)}
        order=sorted(range(32),key=lambda i:strength[i]+draft_rng.gauss(0,4))
        prospects=[]
        for slot in range(257):
            r=min(8,slot//32+1)
            pos,ovr,age=draft_rng.choice(empirical.rookies[r] or empirical.rookies[7])
            k=('draft',y,slot)
            p=Player(k,pos,max(40,min(85,ovr+draft_rng.choice([-2,-1,0,0,1,2]))),0,age)
            people[k]=p; prospects.append(p)
        # Veteran renewals occur before draft. Reserve a bounded fraction for imminent picks.
        renewal_reserve=cap*cpu['draft_reserve_fraction']
        for p in sorted(expired,key=lambda q:(-q.ovr,str(q.id))):
            probability=renewal_rate[tier(p)]
            t=p.previous; deal=empirical.new_deal(p,y,rules,market)
            if market.random()<probability and len(rosters[t])<cfg['maximum_roster'] and costs[t]+deal.hit(y)<=cap-renewal_reserve:
                sign(p,t,deal); counters['renewals']+=1
        for index in range(224):
            t=order[index%32]
            # No perfect knowledge: noisy evaluation and need weights.
            p=max(prospects,key=lambda q:q.ovr+cpu['draft_minimum_weight']*need(t,q.pos)[0]+cpu['draft_depth_weight']*need(t,q.pos)[1]+draft_rng.random()*6)
            prospects.remove(p); p.drafted=index+1
            deal=empirical.draft_deal(index+1,y,rules,draft_rng)
            if len(rosters[t])<cfg['maximum_roster'] and costs[t]+deal.hit(y)<=cap:
                sign(p,t,deal); counters['draft_signed']+=1
            else: counters['draft_unsigned']+=1
        # Market: evaluate one signed price draw per candidate. Team interest declines
        # with roster saturation, not with league-wide CAP-05 utilization.
        pool=[p for p in people.values() if p.team<0]
        options=defaultdict(list)
        for p in pool:
            if p.drafted and p.id[1]==y:
                continue  # unresolved drafted rights; not treated as immediate UDFAs
            deal=empirical.new_deal(p,y,rules,market)
            options[ROOM[p.pos]].append((p,deal))
        for opts in options.values():
            opts.sort(key=lambda x:-x[0].ovr)
        team_order=list(range(32)); market.shuffle(team_order)
        # Give every team a minimum-fill pass before any team shops for extra
        # depth. An explicit affordable reserve cut is a transaction, never an
        # implicit roster correction. Failure remains visible at Week 1.
        for required in (True,False):
            for t in team_order:
                while required or len(rosters[t])<cfg['maximum_roster']:
                    needs=[pos for pos in range(21) if need(t,pos)[0 if required else 1]]
                    if required and not needs and len(rosters[t])<cfg['minimum_roster']:
                        needs=[pos for pos in range(21) if need(t,pos)[1]] or list(range(21))
                    if not needs: break
                    full=len(rosters[t])>=cfg['maximum_roster']
                    reserve=None
                    if required and cpu['allow_minimum_repair_cuts']:
                        available=[q for q in rosters[t] if room_counts[t][ROOM[q.pos]]>cfg['minimum_positions'].get(ROOM[q.pos],0)
                                   and q.pos not in needs]
                        if available:
                            reserve=min(available,key=lambda q:(q.ovr,-q.deal.hit(y)))
                    saving=(reserve.deal.hit(y)-reserve.deal.remaining_bonus(y)) if reserve else 0
                    best=None; bestscore=-1e9
                    for group in sorted({ROOM[pos] for pos in needs}):
                        for p,d in options[group]:
                            if p.team>=0 or p.pos not in needs and not required: continue
                            needs_cut=full or costs[t]+d.hit(y)>cap
                            if needs_cut and (reserve is None or costs[t]+d.hit(y)-saving>cap): continue
                            # Signed-demand price can exceed role willingness even when affordable.
                            room=rosters[t]; peers=[q.ovr for q in room if ROOM[q.pos]==group]
                            role=max(peers,default=65)
                            if not required and p.ovr<cpu['minimum_depth_ovr']: continue
                            if not required and p.ovr+cpu['depth_quality_gap']<role and d.hit(y)>rules.minimum(p.exp,y)*cpu['depth_price_multiple']: continue
                            score=p.ovr-cpu['price_weight']*d.hit(y)/cap*100
                            if needs_cut: score-=cpu['repair_cut_cost']
                            if score>bestscore: best=(p,d,needs_cut); bestscore=score
                            # lists sorted by rating; bounded scan is still enough to see cheap alternatives
                            if best and score<bestscore-12: break
                    if best is None: break
                    p,d,needs_cut=best
                    if needs_cut:
                        cut(reserve,t); counters['minimum_repair_cuts']+=1
                    sign(p,t,d); counters['free_agent_signings']+=1
        # Keep potential blocking visible, with no artificial post-hoc legalization.
        result.append(describe(y,rules,people,dead,labels,events=dict(counters)))
    return result
