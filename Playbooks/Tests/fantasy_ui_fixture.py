"""Validate and extract the stock Fantasy Draft scene for native UI replay."""
from hashlib import sha256
from pathlib import Path
import runpy
import struct
import sys
root=Path(__file__).resolve().parents[2]
reader=runpy.run_path(str(root/"Franchise/Edit Player/Tools/verify-menu-routes.py"))
for archive in (
    root/"Borderless Window/Game/data0/UIS_GRP_ALL.dat",
    root.parent/"MaddenNext27/data0/UIS_GRP_ALL.dat",
):
    if not archive.is_file():
        continue
    scene=reader["member"](reader["member"](archive.read_bytes(),3),30)
    if sha256(scene).hexdigest()=="1a0f67b1a9a03ea2ee741b7e2adfcbd1d51397ee111d41df6b05d20c58a7c88a":
        break
else:
    raise ValueError("Fantasy Draft 3/30 scene signature mismatch")
start=0xAF002
end=0xAF2B2
assert scene[start]==0x41 and scene[end-1]==0x44
assert scene[0xC9E8D:0xC9E92]==b"\x43"+struct.pack("<I",start)
assert scene[0x9D600:0x9D603]==b"FB\0"
# The clone has one conditional branch and one unconditional branch. Both
# destinations remain within the cloned function, so displacements stay valid.
for at,kind,expected in ((0xAF090,0x3F,0xAF1A6),(0xAF1A0,0x40,0xAF2B0)):
    assert scene[at]==0x10 and scene[at+5]==kind
    assert struct.unpack_from("<i",scene,at+1)[0]+at+6==expected
Path(sys.argv[1]).write_bytes(scene)
payload=archive.read_bytes()
aliases=[reader["member"](reader["member"](payload,g),i) for g,i in ((3,18),(4,10),(7,4))]
breakdown=aliases[0]
assert all(s==breakdown for s in aliases)
assert len(breakdown)==123844
assert sha256(breakdown).hexdigest()=="fd5a6a92156f0d39a8a9df5bb2b99a35a48dd52abaa9c38448abfaec18cbd282"
for slot in range(18):
    site=0x1dd3c+13*slot
    assert breakdown[site-7:site+1]==bytes((0x41,0x10,slot,0,0,0,0x36,0x10))
    assert breakdown[site+5]==0x3e
    assert site+6+struct.unpack_from("<i",breakdown,site+1)[0]==0x1de25+0x38*slot
assert breakdown[0x1de1f]==0x10 and breakdown[0x1de24]==0x40
assert 0x1de25+struct.unpack_from("<i",breakdown,0x1de20)[0]==0x1e20f
assert breakdown[0x1e215]==0x44
Path(sys.argv[2]).write_bytes(breakdown)
print("Roster Breakdown aliases and all 18 native row destinations match.")
print("Fantasy Draft fixture matches the pinned 3/30 scene and both internal branches.")


