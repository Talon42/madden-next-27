"""Check a single appearance trial against its exact pre-test save."""
import runpy
import sys
from pathlib import Path

read = runpy.run_path(str(Path(__file__).with_name("check-gear.py")))["read"]
before, after = map(read, sys.argv[1:3])
player = int(sys.argv[3])
allowed = set(sys.argv[4:])
if not allowed or not allowed <= {"PFEx", "PFGE", "PSKI"}:
    raise ValueError("Specify the appearance fields expected to change")
expected = before["PLAY"][player]
actual = after["PLAY"][player]
changed = {key for key in expected if expected[key] != actual[key]}
if changed != allowed:
    raise ValueError(f"Expected {sorted(allowed)}, changed {sorted(changed)}")
for key in sorted(changed):
    print(f"{key} {expected[key]} -> {actual[key]}")
after["PLAY"][player] = expected
if before != after:
    raise ValueError("Unrelated player or league records changed")
