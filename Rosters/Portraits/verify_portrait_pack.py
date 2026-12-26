"""Independent full portrait pack and alpha/palette verification; no game writes."""
from pathlib import Path
import argparse,hashlib,json,statistics,struct
import numpy as np
from PIL import Image
from portrait_archive import parse,pixels,layout,STOCK_SHA,raw_slot,FIRST_APPENDED_RAW

def h(b):return hashlib.sha256(b).hexdigest()
def main():
 p=argparse.ArgumentParser()
 for arg in ("stock","plan","archive","report","output"):p.add_argument("--"+arg,type=Path,required=True)
 a=p.parse_args()
 old=a.stock.read_bytes(); new=a.archive.read_bytes(); rawplan=a.plan.read_bytes();plan=json.loads(rawplan.decode("utf-8-sig"));receipt=json.loads(a.report.read_text(encoding="utf-8-sig"))
 assert h(old)==STOCK_SHA and h(new)==receipt["candidate_sha256"] and h(rawplan)==receipt["plan_sha256"]
 head,before=parse(old);head2,after=parse(new)
 repl={int(k):v for k,v in plan["replace"].items()};append={int(k):v for k,v in plan["append"].items()}
 assert set(repl)==set(receipt["replacements"]) and set(append)==set(receipt["appends"])
 assert not plan["reserved_missing"] and not receipt["reserved_missing"]
 assert receipt["logical_to_raw_offset"]==1
 assert receipt["logical_to_raw"]=={str(i):raw_slot(i) for i in sorted(set(repl)|set(append))}
 padding=[FIRST_APPENDED_RAW-1] if append else []
 assert receipt["unreferenced_raw_padding"]==padding and len(after)==len(before)+len(append)+len(padding)
 for i in padding:assert after[i]==before[1]
 assert after[0]==before[0] and after[1]==before[1]
 assert head[:14]==head2[:14]
 assert all(after[i]==x for i,x in enumerate(before) if i not in {raw_slot(v) for v in repl})
 stats=[];packed=set();pixelhashes=set()
 for i,src in sorted({**repl,**append}.items()):
  m=after[raw_slot(i)]; blob=m.decoded(); assert m.codec==0
  ph=layout(blob)[4]; assert struct.unpack_from("<H",blob,ph+2)[0]==34
  digest=h(blob);assert digest==receipt["packed_member_sha256"][str(i)] and digest not in packed;packed.add(digest)
  got=pixels(blob);assert got.size==(256,256);phash=h(got.tobytes());assert phash not in pixelhashes;pixelhashes.add(phash)
  src=Path(src);assert h(src.read_bytes())==plan["validated"][str(i)]["sha256"]
  with Image.open(src) as orig:
   assert orig.size==(256,256) and orig.mode=="RGBA";x=np.array(orig,dtype=np.int16)
  y=np.array(got,dtype=np.int16);delta=np.abs(x-y);vis=x[:,:,3]>0;opaque=x[:,:,3]==255;partial=vis&~opaque
  assert np.array_equal(x[:,:,3]==0,y[:,:,3]==0) and np.array_equal(opaque,y[:,:,3]==255)
  assert vis.any() and not vis.all()
  stats.append({"id":i,"visible_rgb_mae":float(delta[:,:,:3][vis].mean()),"full_alpha_mae":float(delta[:,:,3].mean()),"partial_alpha_mae":float(delta[:,:,3][partial].mean()) if partial.any() else 0,"visible_pixels":int(vis.sum())})
 result={"plan_sha256":h(rawplan),"archive_sha256":h(new),"archive_bytes":len(new),"parent_sha256":h(old),"parent_bytes":len(old),"members":len(after),"logical_to_raw_offset":1,"unreferenced_raw_padding":padding,"replaced":len(repl),"appended":len(append),"unchanged_original":len(before)-len(repl),"unique_packed_member_hashes":len(packed),"unique_decoded_rgba_hashes":len(pixelhashes),"all_dimensions":[256,256],"alpha_class_changes":0,"statistics":{},"portraits":stats}
 for key in ("visible_rgb_mae","full_alpha_mae","partial_alpha_mae","visible_pixels"):
  v=[x[key] for x in stats];result["statistics"][key]={"mean":statistics.mean(v),"median":statistics.median(v),"p95":float(np.percentile(v,95)),"max":max(v),"min":min(v)}
 assert not a.output.exists();a.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
 print(json.dumps({k:v for k,v in result.items() if k!="portraits"},indent=2))
if __name__=="__main__":main()
