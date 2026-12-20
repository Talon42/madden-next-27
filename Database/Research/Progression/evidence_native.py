"""Generate compact evidence indexes, local-only decoded parameters and three offline checks."""

from native import (
    Path,
    stock,
    stream,
    directory,
    read_table,
    rows,
    template,
    ins,
    b,
    u,
    exe,
    code,
    data,
    hashlib,
    root,
    archive_layout,
)
from replay import PT, fl, signed, POS, GROUP, pl, pw, py, package, tier, overall, game, AGE, annual
from itertools import product
import csv


def table(path, records):
    with open(path, "w", newline="", encoding="utf8") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


local = Path("Evidence Data/native")
local.mkdir(parents=True, exist_ok=True)
active = Path("../../../../MaddenNext27/data0")
active_stream = (active / "StreamedData.db").read_bytes()
baseline = (root / "Franchise/Schedule/Research Inputs/Week18-AWPL-test-DB_TEMPLATES.dat").read_bytes()
assert (
    hashlib.sha256(baseline).hexdigest()
    == "1920e0cb2107a175f60417e921c798505dc02858eef7149c2e148e2b2e641880"
)
assert (
    hashlib.sha256(active_stream).hexdigest()
    == "7f4d8f547df2ff494a1cf0d5cf6c9b422d0acbe5acfdf956759d794dae177c2b"
)
catalog = []
for name in PT + [
    "PLLO",
    "PWRA",
    "PYRA",
    "PRCP",
    "SCWE",
    "PORC",
    "PIRA",
    "PMRA",
    "PFOA",
    "SPAD",
    "SPAS",
    "SPAI",
]:
    member = {"SCWE": 3, "PRCP": 9, "PORC": 9, "PIRA": 9, "PMRA": 9, "PFOA": 9}.get(name)
    src = template(member) if member else stream
    other = template(member, active) if member else active_stream
    _, s, e = next(q for q in directory(src)[1] if q[0] == name)
    schema = read_table(src, s, e).fields
    raw = rows(name, src)
    if member:
        _, offset, size = archive_layout(baseline)[1][member]
        assert rows(name, baseline[offset : offset + size]) == raw
    decoded = [
        {
            k: (
                signed(v, schema[k][2])
                if schema[k][0] == 2
                else fl(v)
                if name == "PORC" and k != "PPOS"
                else v
            )
            for k, v in r.items()
        }
        for r in raw
    ]
    catalog.append(
        dict(
            archive="DB_TEMPLATES.dat" if member else "StreamedData.db",
            index=member if member else "",
            name=name,
            records=len(raw),
            same_active_rows=raw == rows(name, other),
            schema=" ".join(
                k
                + ":"
                + ("i" if t == 2 else "f" if name == "PORC" and k != "PPOS" else "u")
                + str(n)
                for k, (t, _, n) in schema.items()
            ),
        )
    )
    if name not in ["SPAD", "SPAS", "SPAI"]:
        table(local / (name + ".csv"), decoded)
table("native_tables.csv", catalog)
print("Different active data:", [r["name"] for r in catalog if not r["same_active_rows"]])


def drill_options():
    for d in range(9):
        for slot in range(8):
            g = u(0x8D5060 + 32 * d + 4 * slot)
            if g == 31:
                continue
            choices = [u(0x8ADFA8 + (8 * d + slot) * 12 + 4 * i) for i in range(3)]
            yield dict(
                DRTY=d,
                slot=slot,
                group=g,
                eligible=" ".join(p for p, x in zip(POS, GROUP) if x == g),
                fields=" ".join(
                    b[0x8AE3F8 + i * 4 : 0x8AE3FC + i * 4].decode() for i in choices if i < 17
                ),
            )


table("native_drills.csv", list(drill_options()))
sites = """
6b5eb0 SQL API
6b7c20 register
6b7cd0 descriptor query
6bf600 callback dispatcher
6bf7a3 row call
6bf7e3 conditional write
6bda90 store fields
6b7c80 unregister
707f80 game result
745280 schedule result
7755c0 finish game
76c4c0 setup
7683f0 schedule
768270 previous
768330 next
76c5c0 reset
76c660 season reset
76ca40 options
76c980 game driver
76c700 team context
76bca0 snapshot
76a0c0 descriptors
769d20 PRWE
769e04 scorer
769ead award score
769f10 add and clamp
767c70 PT loader
767ec0 PLLO loader
7680b0 PWRA loader
768730 opponent
768a60 QB
6fd9b0 passer rating
768ce0 HB
768e70 FB
7690d0 WR
769220 TE
7693b0 OL
7696c0 defense
769a30 kicker
769b30 punter
769c50 returns
778e20 phase callbacks
779230 phase 8
779a60 phase 9
749770 annual dispatcher
76c6a0 annual gate
76c430 annual snapshot
76c460 annual driver
768580 PYRA loader
76bfa0 annual descriptors
76bd80 PRYR
76be70 multiply
752ae0 PRCP loader
752c20 career phase
70b550 effective years
71da60 position mapping
70a400 PORC loader
70a750 OVR
70ac25 normalize
705c90 tendency
6f0b80 drill award
54fc00 camp state
54fe10 allocate
550000 camp commit
64b0a0 editor overall
64c5d0 editor commit
760070 generator tables
75fe70 generator draw
75fef0 SPAD
75ffb0 SPAS
7609e0 generator
761020 insert
6f7dc0 injury
752aa0 injury lookup
6f7160 injury transfer
70b350 morale vector
752db0 projected rating
"""
out = []
for line in sites.strip().splitlines():
    a, name = line.split(" ", 1)
    a = int(a, 16)
    out.append(
        dict(
            label=name,
            VA=f"{a:08X}",
            RVA=f"{a - 0x400000:08X}",
            first12=b[a : a + 12].hex(" "),
            instructions=" / ".join((i[2] + " " + i[3]).strip() for i in list(ins(a, 32))[:3]),
        )
    )
table("native_sites.csv", out)
for name, buf in [
    ("exe", exe),
    ("text", code),
    ("data", data),
    ("stream", stream),
    ("templates", (stock / "DB_TEMPLATES.dat").read_bytes()),
]:
    print(name, hashlib.sha256(buf).hexdigest())
assert len(pl) == 306 and len(pw) == 510 and len(py) == 1836
assert all(q["PLSP"] < q["PL1P"] < q["PL2P"] < q["PL3P"] for q in pl.values())
assert all(not any(package(g, q, 3).values()) for g, q in product(range(17), range(6)))
assert all(
    sum(r["SPAP"] for r in rows("SPAD") if r["PDRP"] == 0 and r["SPAI"] == k) == 10000
    for k in (34, 37, 38)
)


# Prior README observations, not claims about the unobserved games.
def changes(g, q, l):
    return {t: x for t, x in package(g, q, l).items() if x}


assert changes(16, tier(75), 0) == {"PAWR": 3, "PKAC": 2}
assert [
    p
    for p in range(100)
    if [overall(20, dict(PAWR=a, PKAC=k, PKPR=p)) for a, k in [(59, 77), (62, 79)]] == [75, 79]
] == [95]
assert changes(11, tier(86), 2) == {"PAWR": 2, "PTAK": 1}
assert changes(11, tier(88), 1) == {"PTAK": 2}
assert game(14, 86, 1, 4, 0, 48, 3, True, 0, True, 4)[3] == 2
assert game(14, 88, 1, 10, 0, 52, 3, True, 0, True, 4)[3] == 1
r = dict.fromkeys(AGE.values(), 70)
r.update(PKPR=94, PSTA=84, PINJ=45, PAWR=65, PKAC=85)
z = annual(19, 82, 34, 12, r)
assert {k: z[k] - v for k, v in r.items() if z[k] != v} == dict(PKPR=-2, PSTA=-1, PINJ=-1)
assert (overall(19, r), overall(19, z)) == (82, 80)
print("Three example checks passed")
