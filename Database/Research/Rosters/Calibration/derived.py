"""Legacy rating estimates. Model sources and limitations are in README.md."""

POSITIONS = 'QB HB FB WR TE LT LG C RG RT LE RE DT LOLB MLB ROLB CB FS SS K P'.split()
# MaddenAmp default (no height/weight adjustment). Preserve summation order.
WEIGHTS = {
    'QB': (28, dict(PTHP=4.9, PTHA=5.8, PBTK=.8, PAGI=.8, PAWR=4, PSPD=2)),
    'HB': (27, dict(PPBK=.33, PBTK=3.3, PCAR=2, PACC=1.8, PAGI=2.8, PAWR=2, PSTR=.6, PSPD=3.3, PCTH=1.4)),
    'FB': (39, dict(PPBK=1, PRBK=7.2, PBTK=1.8, PCAR=1.8, PACC=1.8, PAGI=1, PAWR=2.8, PSTR=1.8, PSPD=1.8, PCTH=5.2)),
    'WR': (26, dict(PBTK=.8, PACC=2.3, PAGI=2.3, PAWR=2.3, PSTR=.8, PSPD=2.3, PCTH=4.75, PJMP=1.4)),
    'TE': (35, dict(PSPD=2.65, PSTR=2.65, PAWR=2.65, PAGI=1.25, PACC=1.25, PCTH=5.4, PBTK=1.2, PPBK=1.2, PRBK=5.4)),
    'LT': (26, dict(PSPD=.8, PSTR=3.3, PAWR=3.3, PAGI=.8, PACC=.8, PPBK=4.75, PRBK=3.75)),
    'LG': (28, dict(PSPD=1.7, PSTR=3.25, PAWR=3.25, PAGI=.8, PACC=1.7, PPBK=3.25, PRBK=4.8)),
    'LE': (30, dict(PSPD=3.75, PSTR=3.75, PAWR=1.75, PAGI=1.75, PACC=3.8, PTAK=5.5)),
    'DT': (29, dict(PSPD=1.8, PSTR=5.5, PAWR=3.8, PAGI=1, PACC=2.8, PTAK=4.55)),
    'LOLB': (29, dict(PSPD=3.75, PSTR=2.4, PAWR=3.6, PAGI=2.4, PACC=1.3, PCTH=1.3, PTAK=4.8)),
    'MLB': (27, dict(PSPD=.75, PSTR=3.4, PAWR=5.2, PAGI=1.65, PACC=1.75, PTAK=5.2)),
    'CB': (28, dict(PSPD=3.85, PSTR=.9, PAWR=3.85, PAGI=1.55, PACC=2.35, PCTH=3, PJMP=1.55, PTAK=1.55)),
    'FS': (30, dict(PSPD=3, PSTR=.9, PAWR=4.85, PAGI=1.5, PACC=2.5, PCTH=3, PJMP=1.5, PTAK=2.5)),
    'SS': (30, dict(PSPD=3.2, PSTR=1.7, PAWR=4.75, PAGI=1.7, PACC=1.7, PCTH=3.2, PJMP=.9, PTAK=3.2)),
}
ALIASES = {'RT':'LT', 'RG':'LG', 'C':'LG', 'RE':'LE', 'ROLB':'LOLB'}
# procwin's Madden 05 model, indexed by legacy position code.
ADJUST = (0, -2.35, -13.77, -1.31, -15.28, -8.54, -11.71, -16.51, -12.12,
          -9.61, -7.97, -7.4, -5.36, -10.1, -10.24, -9.85, -3.07, -11.42,
          -11.9, -33.38, -38.43)


def overall(position, ratings):
    if not 0 <= position < len(POSITIONS):
        raise ValueError(f'Unsupported position {position}')
    pos = POSITIONS[position]
    if pos in ('K', 'P'):
        base, power, accuracy = (-177, 1.28, 1.47) if pos == 'K' else (-183, 1.5, 1.33)
        value = round(base + .218*ratings['PAWR'] + power*ratings['PKPR'] + accuracy*ratings['PKAC'])
    else:
        base, weights = WEIGHTS[ALIASES.get(pos, pos)]
        total = sum((ratings[field] - 50) / 10 * weight for field, weight in weights.items())
        value = base + round(total)
    return min(99, max(0, value))


def importance(position, ovr, depth):
    score = -68.56 + 1.75*ovr - 3.23*depth + ADJUST[position]
    return min(99, max(0, round(score)))
