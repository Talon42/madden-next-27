"""Verify Patch 6 UI routes against the project's game image capture."""
from pathlib import Path
import os
import sys

ROOT = Path(__file__).resolve().parents[2]
RESEARCH = ROOT / "Database/Research/Progression"
os.chdir(RESEARCH)
sys.path.insert(0, str(RESEARCH))
from native import b, u

EXPECTED = (
    ("depth", 0x658384, 0, {9:0x658138,13:0x65818F,14:0x6581B9,15:0x65819E}),
    ("scouting", 0x662B34, 0, {3:0x662929,5:0x66295F}),
    ("unrestricted FA", 0x6405FC, 0, {4:0x64015F,5:0x6401CC}),
    ("restricted FA", 0x63E410, 1, {15:0x63E25C,16:0x63E392,18:0x63E33B}),
    ("NFL Draft", 0x63B3E4, 1, {5:0x63B125,8:0x63AFCF,9:0x63AFDF,21:0x63B0EC}),
    ("sign draft picks", 0x6413A8, 1, {1:0x6410C2,4:0x641110,8:0x64119F,16:0x6410F5}),
    ("trade block", 0x564F54, 1, {2:0x564EBF,10:0x564E8A,11:0x564E98,12:0x564EDE,13:0x564EFB,14:0x564F26}),
    ("rosters", 0x65B50C, 0, {3:0x65B2FD,5:0x65B30D,25:0x65B32D}),
    ("combine", 0x6753B8, 1, {10:0x675259,12:0x67528D}),
)
for label, table, origin, commands in EXPECTED:
    assert all(u(table+4*(cmd-origin))==expected for cmd,expected in commands.items()),label
print("Pinned native UI dispatches match.")
assert b[0x64A12D:0x64A132] == bytes.fromhex("e8 5e 23 00 00")
for begin,size,expected_last in ((0x8C4798,26,b"3DRB"),(0x8C5ED8,23,b"Targets")):
    values=[]
    for i in range(size):
        pointer=u(begin+i*4)
        values.append(b[pointer:pointer+16].split(bytes([0]))[0])
    assert values[:5]==[b"QB",b"HB",b"FB",b"WR",b"TE"] and values[-1]==expected_last
    assert values[:2]+values[3:5]==[b"QB",b"HB",b"WR",b"TE"]
assert b[0x6436C2:0x6436C7] == bytes.fromhex("e8 39 bf f3 ff")
assert b[0x63E8B9:0x63E8BE] == bytes.fromhex("3d 03 00 00 80") and b[0x63E8BE]==0x74
assert u(0x63EAE4+4*(14-12))==0x63EA31
print("Verified native slot order, Draft/FA sentinel preservation and guarded call signatures.")

ARG_READS = {
    0x65819E:"8b4c240c", 0x6581B9:"8b44240c",  # one saved register
    0x66295F:"8b442408", 0x6401CC:"8b442430",
    0x63E392:"8b442410", 0x63E33B:"8b442410",
    0x63B125:"8b442414", 0x63AFDF:"8b4c2414", 0x63B0EC:"8b4c2414",
    0x6410C2:"8b442414", 0x64119F:"8b442414", 0x6410F5:"8b442414",
    0x564E98:"8b4c240c", 0x564EDE:"8b44240c", 0x564EFB:"8b44240c", 0x564F26:"8b54240c",
    0x65B30D:"8b4c2414", 0x65B32D:"8b4c2414",
    0x62AC98:"8b4c2414", 0x62ACB8:"8b442414", 0x62AE24:"8b442414",
    0x63E846:"8b54240c", 0x63E924:"8b44240c",
    0x675180:"8b44241c", 0x67528D:"8b44241c",
    0x659408:"8b4c240c", 0x6592D0:"8b4c240c", 0x659221:"8b44240c", 0x6592FE:"8b44240c",
    0x638A07:"8b4c2410", 0x638A43:"8b542410",
    0x63D520:"8b44241c", 0x63D68D:"8b44241c", 0x63D503:"8b44241c",
    0x55555F:"8b7c2414", 0x569F81:"8b7c241c",
}
for at, hx in ARG_READS.items():
    assert b[at:at+4]==bytes.fromhex(hx),hex(at)
source=(ROOT/"Playbooks/Source/FullbackUiTrial.cpp").read_text()
assert "static_cast<const std::uintptr_t*>(b)" not in source
assert "fn(cmd,translated,b,out)" in source
assert "depth(cmd,&native,b,out)" in source
print("Pinned VM argument-slot loads; arguments stay separate from call metadata.")
