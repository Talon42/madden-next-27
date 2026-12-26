"""Rebind face-framed portraits to the verified historical-safe logical database pair.
No roster/database rebuild, installer, game or live runtime changes.
"""
from pathlib import Path
from collections import Counter
from PIL import Image
from portrait_paths import resolve_artifact
import argparse,json
from build_portrait_db import (HERE,WORK,ART,ROOT,STAGE,PINS,H,byteshash,inside,need,js,serial,index,load,verify_packed_mapping,verify_native_pair)
PARENT=WORK/'Historical Safe Full Candidate/Plan.json'
PARENT_SHA='b7faf33fbddbc64ae2895999ded5fe49860bcd1941718e926b126516820413a0'
DB_RECEIPT=WORK/'Historical Safe Full Candidate/Database/Receipt.json'
DB_SHA='cfe2561b29bb717e664604b5c335fe15e69032dab68a8f6b46a6ee865e9e2513'
SOURCE='c6f3c5a06b53ebca8c5d72919bde1dbf936a527e65c3e3f23aa9d570e19d9cce'

def framed_plan(receipt,allow_held=False):
    receipt=inside(receipt,ART);need(H(PARENT)==PARENT_SHA and H(DB_RECEIPT)==DB_SHA,'Historical-safe parent drift');parent=js(PARENT);framing=js(receipt);need(framing['source_receipt_sha256']==SOURCE and SOURCE in [x['download_sha256']for x in parent['inputs']],'Framing source acquisition receipt mismatch');photos=index(framing['photos'],'portrait_id');registry=index(load(Path(parent['registry'])),'portrait_id');need(len(photos)==len(parent['validated'])==2381,'Framing receipt incomplete');source_ids=set();unique=set();pixel_unique=set();statuses=Counter();replace={};append={}
    for i,v in parent['validated'].items():
        source=Path(v['png']);old_id=source.stem;need(old_id not in source_ids,'Duplicate prior acquisition ID');source_ids.add(old_id);photo=photos.get(old_id);need(photo is not None and photo['name']==registry[i]['name'],f'Framing receipt player identity mismatch {i}/{old_id}');png=inside(receipt.parent/(old_id+'.png'),ART);need(H(png)==photo['sha256'],f'Framed PNG hash changed {i}');need(photo['sha256']not in unique,f'Duplicate framed photo digest {i}');unique.add(photo['sha256']);status=photo['status'];statuses[status]+=1
        if status=='held previous':need(allow_held and photo.get('reason') and H(source)==H(png),'Held previous image requires explicit allowance and exact original PNG')
        elif status=='reference preserved':need(H(source)==H(png),'Reference image changed')
        else:need(status in ('normalized','normalized reviewed','manual normalized','manual reviewed','manual override','manual landmark override','normalized manually','reviewed fallback'),f'Unrecognized framing result {status}')
        with Image.open(resolve_artifact(png)) as im:
            need(im.size==(256,256) and im.mode=='RGBA' and im.getchannel('A').getextrema()[0]==0 and im.getchannel('A').getbbox() is not None,f'Invalid framed PNG {i}');pixel=byteshash(im.tobytes());need(pixel not in pixel_unique,f'Duplicate decoded framed pixels {i}');pixel_unique.add(pixel)
        v['prior_normalized_sha256']=v['sha256'];v['framing_source_id']=old_id;v['framing_status']=status;v['png']=str(png);v['sha256']=photo['sha256']
        (replace if i in parent['replace'] else append)[i]=str(png)
    need(source_ids==set(photos),'Framing receipt includes unrelated IDs');need(set(replace)==set(parent['replace']) and set(append)==set(parent['append']),'Logical pack IDs changed');parent['replace']=replace;parent['append']=append
    # assignments are separately stored JSON records, so rebind the same validated image fields.
    parent['assignments']={i:parent['validated'][i] for i in parent['assignments']};need(len(parent['assignments'])==738,'Logical database assignment count changed')
    parent['framing_parent_plan']=str(PARENT);parent['framing_parent_plan_sha256']=PARENT_SHA;parent['framing_receipt']=str(receipt);parent['framing_receipt_sha256']=H(receipt);parent['framing_statuses']=dict(statuses);parent['framing_allow_held']=allow_held;return parent

def bind(plan_path,archive,report,stock,output):
    plan_path=inside(plan_path,WORK);proposal=js(plan_path);need(proposal==framed_plan(Path(proposal['framing_receipt']),proposal['framing_allow_held']),'Framed plan differs from recomputed source/photo evidence')
    archive=inside(archive,ART);report=inside(report,WORK);mapping=verify_packed_mapping(proposal,plan_path,archive,report,inside(stock,ROOT));old=js(DB_RECEIPT);blobs={n:(DB_RECEIPT.parent/n).read_bytes()for n in PINS};need(all(byteshash(blobs[n])==old['archives'][n]['candidate_sha256'] and H(STAGE/n)==PINS[n]for n in PINS),'Database source or candidate changed');readback=verify_native_pair(blobs,proposal);need(readback==old['native_readback'],'Native logical portrait identities differ from verified database')
    result={'status':'Face-framed archive rebound to the unchanged historical-safe database pair; no DB rebuild','previous_database_receipt_sha256':DB_SHA,'framing_parent_plan_sha256':PARENT_SHA,'framing_receipt_sha256':proposal['framing_receipt_sha256'],'framing_statuses':proposal['framing_statuses'],'plan_sha256':H(plan_path),'archive_sha256':H(archive),'pack_report_sha256':H(report),'database_paths':{n:str(DB_RECEIPT.parent/n)for n in PINS},'database_sha256':{n:byteshash(blobs[n])for n in PINS},'native_readback':readback,'native_archive_mapping':mapping};out=inside(output,WORK);need(not out.exists(),'Output exists');out.parent.mkdir(parents=True,exist_ok=True);out.write_text(serial(result),encoding='utf8');print('REBOUND',H(out),serial(result))

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='mode',required=True);plan=sub.add_parser('plan');plan.add_argument('--framing-receipt',required=True,type=Path);plan.add_argument('--output',required=True,type=Path);plan.add_argument('--allow-held',action='store_true');b=sub.add_parser('bind');
    for k in ('plan','archive','report','stock','output'):b.add_argument('--'+k,required=True,type=Path)
    a=p.parse_args();out=inside(a.output,WORK);need(not out.exists(),'Output already exists')
    if a.mode=='plan':
        s=framed_plan(a.framing_receipt,a.allow_held);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(serial(s),encoding='utf8');print('PLAN',H(out),'validated',len(s['validated']),'assignments',len(s['assignments']),'status',s['framing_statuses'])
    else:bind(a.plan,a.archive,a.report,a.stock,out)
if __name__=='__main__':main()


