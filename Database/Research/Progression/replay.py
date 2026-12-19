"""Offline model of normal-range Patch 6 inputs. No game execution or save access."""

from native import rows, template, struct, b, u, stream, f
from bisect import bisect_right
from math import floor


POS = "QB HB FB WR TE LT LG C RG RT LE RE DT LOLB MLB ROLB CB FS SS K P".split()
GROUP = [u(0x8D69B0 + 40 * i) for i in range(21)]
PT = [b[i : i + 4].decode() for i in range(0x8D8EF0, 0x8D8F80, 8)]
DEV = dict(
    zip(
        "PGAW PGCT PGCA PGTA PGKA PGBT PGTK PGPB PGRB PGKR PGSA".split(),
        "PAWR PCTH PCAR PTHA PKAC PBTK PTAK PPBK PRBK PKRT PSTA".split(),
    )
)
AGE = dict(
    zip(
        "PGST PGAG PGSP PGAC PGTP PGKP PGJU PGSM PGIN".split(),
        "PSTR PAGI PSPD PACC PTHP PKPR PJMP PSTA PINJ".split(),
    )
)
OVR = dict(
    zip(
        "PSTW PAGW PSEW PACW PAWW PCAW PCRW PTPW PTAW PKPW PKAW PBTW PTCW PPBW PRBW PJUW PKRW".split(),
        "PSTR PAGI PSPD PACC PAWR PCTH PCAR PTHP PTHA PKPR PKAC PBTK PTAK PPBK PRBK PJMP PKRT".split(),
    )
)


def idx(name, keys, db=stream):
    data = rows(name, db)
    lookup = {tuple(r[k] for k in keys.split()): r for r in data}
    assert len(lookup) == len(data)
    return lookup


pl = idx("PLLO", "PDRP PRGR PCPH")
pw = idx("PWRA", "PDRP PLEV PRGR")
py = idx("PYRA", "PDRP PRGR PYRP")
ph = idx("PRCP", "PDRP", template(9))
porc = idx("PORC", "PPOS", template(9))


def signed(n, bits):
    return (n ^ (1 << (bits - 1))) - (1 << (bits - 1))


pt = [{k: signed(v["PSTP"], 6) for k, v in idx(t, "PSIT PPRD PSTT").items()} for t in PT]


def fl(n):
    return struct.unpack("<f", struct.pack("<I", n))[0]


def div(n, d):
    return (1 if n >= 0 else -1) * (abs(n) // d)


def clip(n):
    return max(0, min(n, 99))


def tier(v):
    return 5 - bisect_right([60, 70, 76, 82, 90], v)


def overall(pos, r):
    # Stock zero weights coincide with skipped terms. Do not generalize to new weights.
    p = porc[pos,]
    lo, hi = fl(p["PRDL"]), fl(p["PRDH"])
    total = sum(fl(p[k]) for k in OVR)
    score = sum(fl(p[k]) * r[v] for k, v in OVR.items() if p[k])
    return max(12, clip(int((score - lo * total) / ((hi - lo) * total * f(0x80E998)) + 0.5)))


def annual(pos, ovr, age, years, ratings):
    g = GROUP[pos]
    x = max(age + 1 - 24, years + 1)
    phase = ph[g,]
    row = py[g, tier(ovr), min(17, x)]
    out = ratings.copy()
    for k, t in AGE.items():
        out[t] = clip(out[t] * row[k] // 100)
    out.update(
        PAGE=age + 1,
        PYRP=years + 1,
        PCPH=bisect_right([phase["PCIY"], phase["PCIY"] + phase["PCPY"]], x),
    )
    return out


def package(g, q, level):
    return {t: signed(pw[g, level, q][k], 5) for k, t in DEV.items()}


def game(pos, ovr, phase, week, plpl, ppsp, ppga, played, points, due, count):
    g = GROUP[pos]
    q = tier(ovr)
    a = pl[g, q, phase]
    s = points if played else a["PLSP"]
    plpl = (week * plpl + min(99, max(0, s) * 100 // a["PL2P"])) // (week + 1)
    ppsp += s
    ppga += 1
    if not due:
        return plpl, ppsp, ppga, None, {}
    score = div(ppsp + (count - ppga) * a["PLSP"], ppga)
    level = next(
        (i for i, k in enumerate(["PL3P", "PL2P", "PL1P"]) if score >= a[k]),
        4 if score < a["PLSP"] else 3,
    )
    return plpl, ppsp, ppga, level, package(g, q, level) if level != 3 else {}


def situation(g, o):
    # opponent TEAM. Only normal nonzero TRQB case here.
    qb, rb, wr, ol, dl = (o[k] for k in ["TRQB", "TRRB", "TWRR", "TROL", "TRDL"])
    assert qb
    if g == 0:
        return int(min(dl, o["TRDB"]) < 86)
    if g in (1, 2):
        return 2 if dl < 86 else int(o["TRLB"] < 86)
    if g == 3:
        return int(o["TRDB"] < 86)
    if g == 4:
        return 2 if min(o["TRDB"], o["TRLB"]) < 86 else int(dl < 86)
    if g <= 7:
        return int(dl < 86)
    if g <= 9:
        return 2 if min(qb, ol) < 88 else int(rb < 88)
    if g <= 11:
        return int(min(qb, rb) < 88)
    if g == 12:
        return int(min(qb, wr) < 88)
    if g <= 14:
        return int(min(qb, rb, wr) < 88)
    return 39 if g == 17 else 0


def points(g, period, sit, r, team, score, returns=39):
    """r is a flat game-stat dict. team/score refer to own side on offense, opponent on defense."""

    def w(i):
        return pt[g][sit, period, i]

    def term(i, x, cap=None):
        v = w(i) * x
        return min(v, cap) if cap is not None else v

    def band(start, x, bounds):
        return w(start + bisect_right(bounds, x))

    def avg(y, n):
        return div(y, n) if n else 0

    if g == 0:
        td, y, a, c, it = (r[k] for k in ["gatd", "gaya", "gaat", "gacm", "gain"])
        v = (
            term(0, td, 30)
            + term(1, div(r["guya"], 10), 12)
            + term(2, r["gutd"], 16)
            + term(3, div(y, 25), 20)
        )
        if a >= 12:
            v += term(4, div(div(100 * c, a) - 55, 5))
            # x87 intermediate precision can matter at a boundary
            s = sum(
                max(0, min(2.375, x))
                for x in [
                    5 * c / a - 1.5,
                    (y / a - 3) * 0.25,
                    f(0x854540) * td / a,
                    2.375 - 25 * it / a,
                ]
            )
            rating = int(floor((s * 100 * f(0x80CE64) + 0.05) * 10) * f(0x80D040) + 0.005)
            v += term(7, max(0, rating - 90) // 5) + term(8, max(0, 70 - rating) // 5)
        if c >= 8 and avg(y, c) >= 10:
            v += term(5, div(avg(y, c) - 8, 2))
        return v + term(6, r["gufu"]) + term(9, it) + band(10, team["ts1d"], [6, 10, 17, 25, 35])
    if g in (1, 2, 3, 4, 5, 6, 7):
        if g != 3:
            n = team["tsra"]
            y = team["tsor"]
            teamavg = div(div(y * 100 + 50, n), 100) if n else 0
        if g in (1, 2):
            a = r["guat"]
            v = term(0, r["gutd"], 30) + term(1, div(r["guya"], 10), 30) + term(2, div(a, 5), 8)
            if a >= (8 if g == 1 else 4):
                v += band(3, avg(r["guya"], a), range(2, 9))
            v += term(11, r["gufu"]) + term(12, r["gctd"], 30) + term(13, div(r["gcya"], 10), 30)
            if g == 2:
                v += (
                    term(14, team["tsrt"])
                    + term(15, div(y, 100))
                    + (band(16, teamavg, range(2, 9)) if n >= 8 else 0)
                )
        elif g in (3, 4):
            c = r["gcca"]
            z = avg(r["gcya"], c)
            catches = term(2, c, 16)
            v = term(0, r["gctd"], 30) + term(1, div(r["gcya"], 10), 30) + catches
            if c >= 3:
                bounds = [11, 14, 17, 20, 26, 27] if g == 3 else [10, 12, 14, 16, 20]
                i = bisect_right(bounds, z)
                # Low average or WR exactly 26 falls through with previous register intact
                v += catches if not i or (g == 3 and i == 5) else w(min(7, 2 + i))
            v += term(8, r["gufu"]) + term(9, r["gcdr"]) + term(10, r["gutd"], 30)
            if g == 4:
                v += term(11, div(y, 100)) + term(12, div(r["guya"], 10), 30)
        else:
            v = (
                term(0, team["tsrt"])
                + term(1, team["tsPt"])
                + term(2, div(y, 100))
                + term(3, r["gosa"])
            )
            if n >= 8:
                v += band(4, teamavg, range(2, 9))
            v += band(12, score, [8, 15, 22, 36]) + band(17, team["tsoy"], [51, 151, 251, 351])
            # 25..34 reuses previous yardage coefficient
            v += (
                band(22, team["ts1d"], [6, 10, 17, 25])
                if team["ts1d"] < 25
                else (w(26) if team["ts1d"] >= 35 else band(17, team["tsoy"], [51, 151, 251, 351]))
            )
    elif g <= 14:
        x = [r["glft"] + r["gsit"]] + [
            r[k] for k in "gdta gdtl glsk gsin glff glfr gdpd glsa glbl".split()
        ]
        v = sum(
            term(i, z, cap)
            for i, (z, cap) in enumerate(zip(x, [40, 25, 25, 25, 30, None, None, 10, None, 10]))
        )
        v += band(10, score, [1, 8, 15, 29, 36])
        yard = band(16, team["tsoy"], [51, 151, 251, 351])
        v += yard
        n = team["ts1d"]
        v += band(21, n, [6, 10, 17, 25]) if n < 25 else (w(25) if n >= 35 else yard)
        v += term(26, team["tsrt"]) + term(27, team["tsPt"])
    elif g == 15:
        made = [r["gkm" + x] for x in "acde"]
        miss = [r["gka" + x] - m for x, m in zip("acde", made)]
        return sum(
            term(i, z)
            for i, z in enumerate([r["gkem"], r["gkea"] - r["gkem"], *made, *miss, r["gktb"]])
        )
    elif g == 16:
        v = band(0, avg(r["gpya"], r["gpat"]), [25, 35, 40, 45]) if r["gpat"] > 0 else 0
        return (
            v
            + term(5, r["gktb"])
            + term(6, div(r["gpya"], 10))
            + term(7, r["gpbl"])
            + term(8, r["gppt"])
        )
    else:
        raise ValueError(g)
    if g in (1, 3, 12, 13, 14):
        for i, (z, limit) in enumerate(
            zip([r["grkt"], r["grpt"], div(r["grpy"], 10), div(r["grky"], 20)], [24, 24, 20, 12])
        ):
            v += min(limit, pt[17][returns, period, i] * z)
    return v
