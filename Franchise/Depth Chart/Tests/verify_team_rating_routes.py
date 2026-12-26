#!/usr/bin/env python3
"""Verify Patch 6 presentation route signatures without starting Madden.

Run using python -B from any working directory. The shared pinned native image
reader checks its own capture/input hashes before exposing data.
"""
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
source = (HERE / "Source" / "TeamRatingTrial.cpp").read_text()
native_dir = HERE.parent / "Player Progression" / "Native Research"
os.chdir(native_dir)
sys.path.insert(0, str(native_dir))
from native import b, calls, refs, sql, u

routes = (
    (0x631245, 0x63126A, "vector1", 0x834020, "teamVectorSql", 0x631210, 0x6319CB),
    (0x6312BF, 0x6312E0, "vector2", 0x834020, "teamVectorSql", 0x6312A0, 0x631A03),
    (0x649CAA, 0x649CCB, "vector3", 0x83A058, "unitRbWrSql", 0x649BB0, 0x649562),
    (0x67E854, 0x67E871, "vector4", 0x846CA8, "unitWrRbSql", 0x67E830, 0x68028A),
)
for start, call, guard, data, literal, helper, only_caller in routes:
    code = re.search(r"unsigned char " + guard + r"\[\]=\{([^}]+)\}", source)[1]
    expected = bytes(int(x.strip(), 16) for x in code.split(","))
    assert b[start:start+len(expected)] == expected, guard
    assert b[call] == 0xe8 and (call + 5 + u(call+1)) % 2**32 == 0x6b5eb0
    statement = re.search(r'char ' + literal + r'\[\]="([^"]+)";', source)[1]
    expected_sql = statement.encode().decode("unicode_escape").encode("latin1") + b"\0"
    assert b[data:data+len(expected_sql)] == expected_sql, literal
    assert "TROV into" in sql(data)
    assert calls(helper) == [only_caller]
    assert f"{{0x{call-0x400000:x}," in source

# UI dispatcher attachment and the exact callbacks leading to the helpers.
assert refs(0x67F7E0) == [0x575DE1]
assert b[0x575DE0] == 0x68 and u(0x575DE1) == 0x67F7E0
assert calls(0x631650) == [0x62F795] and calls(0x62F770) == [0x67F841]
assert calls(0x649540) == [0x67F87A]
assert u(0x682078) == 0x68027D
assert u(0x631C80) == 0x6319B0 and u(0x631C98) == 0x6319DC
assert u(0x649CE0) == 0x649C9F
assert "query(ctx,sql,id,overall,offense,defense,qb,wr,rb,team)" in source
assert "query(ctx,sql,overall,offense,defense,qb,slot4,slot5,team)" in source
assert "Adjust(Route,team,OverallTag,overall,rc)" in source
assert "route+(e.valid?0:8)" in source
print("Team rating: four additional UI calls, dispatcher chain and SQL guards validated.")
