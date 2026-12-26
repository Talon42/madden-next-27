"""Seal the identity registry after independent review of the two official NFL profile exceptions.
No roster or game edits; acquisition and normalization still gate any PSXP change.
"""
from pathlib import Path
import csv,json,hashlib
from portrait_paths import resolve_artifact
HERE=Path(__file__).resolve().parent;MODS=HERE.parents[1]; ART=MODS/'Artwork/Roster/Portraits/Local'
IDENTITY=HERE/'Research Inputs/Identity Provenance'
H=lambda p:hashlib.sha256(resolve_artifact(p).read_bytes()).hexdigest()
def load(p):
    with resolve_artifact(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
primary=IDENTITY/'Portrait Matches.csv';supp=IDENTITY/'Supplemental Portrait Matches.csv';review=IDENTITY/'Reviewed NFL Profiles.json';sharp=ART/'supplemental-sharp.csv';receipt=ART/'supplemental-sharp-downloads.json'
primary_rows=load(primary);extra=load(supp);review_rows=json.loads(resolve_artifact(review).read_text());r=json.loads(resolve_artifact(receipt).read_text()); assert r['input_sha256']==H(sharp);photos={x['portrait_id']:x['selected'] for x in r['photos']};assert set(photos)=={'2645','2646'} and all(photos.values());assert len({x['pixel_sha256'] for x in photos.values()})==2
for x in extra:
    e=review_rows[x['pgid']];photo=photos[x['portrait_id']];assert str(e['portrait_id'])==x['portrait_id'];assert e['image_url']==x['nfl_url'];assert photo['width']==1024 and photo['height']==738;assert x['nfl_url'].rsplit('/',1)[-1]==photo['final_url'].rsplit('/',1)[-1];assert H(ART/'Download Cache'/photo['cache_file'])==photo['sha256'];x['status']='matched';e['status']='independently reviewed actual official NFL cutout portrait';e['validated_image_sha256']=photo['sha256'];e['validated_pixel_sha256']=photo['pixel_sha256'];e['accepted_asset_url']=photo['final_url'];
for x in primary_rows:x['identity_key']='gsis:'+x['gsis_id'];x['official_profile_url']=''
for x in extra:x['identity_key']=review_rows[x['pgid']]['identity_key'];x['official_profile_url']=review_rows[x['pgid']]['profile']
allrows=sorted(primary_rows+extra,key=lambda x:int(x['pgid']));assert len(allrows)==2381;assert all(len({v[k]for v in allrows})==2381 for k in ('pgid','poid','portrait_id','identity_key'));assert sum(int(x['portrait_id'])>=1916 for x in allrows)==731;assert {int(x['portrait_id'])for x in allrows if int(x['portrait_id'])>=1916}==set(range(1916,2647));
out=IDENTITY/'Complete Portrait Matches.csv';
with out.open('w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(allrows[0]));w.writeheader();w.writerows(allrows)
# Preserve original review/input and acquisition receipts for provenance. This is a new identity seal, not an applied assignment list.
seal={'status':'identity verified / proposed IDs only; bulk acquisition and normalization still required','rows':len(allrows),'preserved_ids':1650,'append_ids':731,'new_range':[1916,2646],'primary_manifest_sha256':H(primary),'supplement_sha256':H(supp),'official_review_input_sha256':H(review),'sharp_input_sha256':H(sharp),'sharp_download_receipt_sha256':H(receipt),'complete_manifest_sha256':H(out),'reviewed_official_profiles':review_rows}
(IDENTITY/'Complete Portrait Match Receipt.json').write_text(json.dumps(seal,indent=2)+'\n');print(json.dumps(seal,indent=2))

