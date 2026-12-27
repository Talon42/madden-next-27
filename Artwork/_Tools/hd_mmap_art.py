"""Resize-safe raw TERF indexed artwork for one archive owner across UI sections."""
import collections,struct,sys,re
from io import BytesIO
from PIL import Image
import artwork_pipeline as api
import committed_art as committed
sys.path.insert(0,str(api.REPO/'Rosters/Portraits'))
import portrait_archive as native

def member(data,i):
    at,n=api.members(data)[i]
    return data[at:at+n]

def palette_preserving(img,mode):
    vals=list(api.pixel_data(img));counts=collections.Counter(vals)
    if mode=='exact-rgba':
        api.need(len(counts)<=256,'Exact seam RGBA palette exceeded; use <=256 colors')
        colors=sorted(counts)
    elif mode=='seam-preserving':
        if len(counts)<=256:colors=sorted(counts)
        else:
            w,h=img.size
            keep={vals[y*w+x] for y in range(h) for x in range(w) if x>=39 or y<=3}
            keep.update(p for p in counts if p[3]==0)
            for group in (lambda p:p[3]==255,lambda p:0<p[3]<255):
                options=[p for p in counts if group(p)]
                if options:keep.add(max(options,key=lambda p:(counts[p],p)))
            api.need(len(keep)<=256,'Seam colors exceed palette')
            colors=sorted(keep|set(sorted(set(counts)-keep,key=lambda p:(-counts[p],p))[:256-len(keep)]))
    else:raise ValueError('Unknown palette mode')
    lut={v:i for i,v in enumerate(colors)}
    cls=lambda p:0 if p[3]==0 else 2 if p[3]==255 else 1
    for v in counts:
        if v not in lut:
            options=[(i,p)for i,p in enumerate(colors)if cls(p)==cls(v)]
            lut[v]=min(options,key=lambda q:sum((v[j]-q[1][j])**2 for j in range(4)))[0]
    idx=bytes(lut[v] for v in vals);pal=bytes(c for p in colors for c in p).ljust(1024,b'\0')
    return idx,pal,[colors[i]for i in idx]

def encode(stock,image,row):
    w,h,off,n,ph,po,fh=native.layout(stock)
    W,H=image.size;mode=row['palette']
    api.need((w,h)==(row['width'],row['height']) and (W,H)==(row['replacementWidth'],row['replacementHeight']) and
             W<=1024 and H<=1024 and W*h==H*w and W>=w,'Unexpected HD dimensions')
    if mode=='fixed':
        api.need((w,h)==(W,H),'Fixed bank cannot resize')
        if api.canonical(image)==api.canonical(api.native_pixels(stock)):
            return stock,False
        return api.replace(stock,image)
    if mode=='native-alpha':idx,pal,expected=native.indexed(image)
    else:idx,pal,expected=palette_preserving(image,mode)
    newph=off+W*H;newpo=newph+32;newfh=newpo+1024
    head=bytearray(stock[:off]);struct.pack_into('<IIII',head,20,newfh+16,40,newph,newfh)
    struct.pack_into('<HHIII',head,40,W,H,9,W*H,64)
    pd=bytearray(stock[ph:po]);struct.pack_into('<I',pd,8,newpo)
    out=bytes(head)+idx+bytes(pd)+pal+stock[fh:]
    api.need(len(out)==newfh+28 and api.info(out)==(W,H,off,W*H,newpo),'HD MMAP metadata mismatch')
    api.need(list(api.pixel_data(api.native_pixels(out)))==expected,'HD palette readback mismatch')
    api.need(all((a[3]==0)==(b[3]==0) and(a[3]==255)==(b[3]==255) for a,b in zip(api.pixel_data(image),expected,strict=True)),'HD alpha class changed')
    api.need(out[:20]==stock[:20] and out[36:40]==stock[36:40] and out[56:64]==stock[56:64] and out[newfh:]==stock[fh:] and out[newph:newph+8]==stock[ph:ph+8] and out[newph+12:newpo]==stock[ph+12:po],'Unrelated MMAP header changed')
    return out,list(api.pixel_data(image))!=expected

def assemble(stock,edits):
    entries=api.members(stock);h=struct.unpack_from('<I',stock,4)[0]
    base=h+struct.unpack_from('<I',stock,h+4)[0];align=struct.unpack_from('<H',stock,12)[0]
    api.need(align in (64,2048) and entries[0][0]==base+align and base%align==0,'Unsupported archive alignment')
    out=bytearray(stock[:entries[0][0]])
    for i,(at,n) in enumerate(entries):
        nextat=entries[i+1][0] if i+1<len(entries) else len(stock)
        api.need(at%align==0 and nextat-at==((n+align-1)//align)*align and not any(stock[at+n:nextat]),'Unexpected native padding')
        blob=edits.get(i,stock[at:at+n])
        struct.pack_into('<II',out,h+8+i*8,len(out)-base,len(blob));out.extend(blob);out.extend(bytes((-len(out))%align))
    struct.pack_into('<I',out,base+4,len(out)-base)
    result=bytes(out);new=api.members(result)
    api.need(len(new)==len(entries) and all(result[b:b+m]==edits.get(i,stock[a:a+n])for i,((a,n),(b,m))in enumerate(zip(entries,new,strict=True))),'Unrelated archive member changed')
    api.need(result[:h+8]==stock[:h+8] and result[h+8+8*len(entries):base+4]==stock[h+8+8*len(entries):base+4] and result[base+8:entries[0][0]]==stock[base+8:entries[0][0]],'Unrelated archive metadata changed')
    return result

def prepare(root,mid,index,fingerprint,lookup,observed,prior_folder,prior_receipt,reset):
    stock={};rows={};stock_path=api.stock_dir(root,mid)
    if not observed and not stock_path.exists() and mid not in prior_receipt.get('packs',{}):return None
    for name,pin in index['archiveSha256'].items():
        target='data0/'+name;data=api.read(api.safe(stock_path,name))
        api.need(api.digest(data)==pin and assemble(data,{})==data,'Invalid stock archive '+target)
        stock[target]=data
    for name,row in lookup.items():
        target,i=row['archive'],row['member'];api.need(target in stock and type(i)==int and 0<=i<len(api.members(stock[target])),'Unknown native slot')
        api.need((target,i) not in rows,'Duplicate native slot ownership');rows[target,i]=row
        api.need(api.digest(member(stock[target],i))==row['nativeMemberSha256'],'Native texture pin changed: '+name)
    before,ledger,old=committed.previous_pack(mid,stock,index,lookup,prior_folder,prior_receipt,api)
    if reset:before,ledger,observed={},{},{}
    # Validate the committed data globally before editing. Directories may have
    # shifted, but protected stock payloads and registered member bounds cannot.
    for target,data in before.items():
        api.need(len(api.members(data))==len(api.members(stock[target])) and assemble(data,{})==data,'Invalid prior HD archive')
        for i in range(len(api.members(data))):
            a,b=member(stock[target],i),member(data,i)
            if a!=b:
                row=rows.get((target,i));api.need(row is not None and (row['replacementWidth'],row['replacementHeight'])==api.info(b)[:2],'Committed unrelated or malformed member')
    updates=collections.defaultdict(dict);notes=[]
    for key,src in sorted(observed.items()):
        row=lookup[key];target,i=row['archive'],row['member']
        raw=api.read(src);h=api.digest(raw);relative=api.input_label(root,src)
        if ledger.get(key,{}).get('sha256')==h:continue
        with Image.open(BytesIO(raw)) as im:
            expected=(row['replacementWidth'],row['replacementHeight'])
            api.need(im.format=='PNG' and im.size==expected and not getattr(im,'is_animated',False),f'{relative} must be a still PNG {expected}')
            img=im.convert('RGBA')
        original=member(stock[target],i);current=member(before.get(target,stock[target]),i)
        edited,quantized=encode(original,img,row)
        ledger[key]={'sha256':h,'source':relative}
        if edited!=current:
            updates[target][i]=edited;notes.append((target,i,relative,quantized))
    archives={}
    for target,base in stock.items():
        current=before.get(target,base)
        edited=assemble(current,updates[target])if updates[target]else current
        if edited!=base:archives[target]=edited
    return dict(name=index['name'],inputs=fingerprint,stock=stock,archives=archives,notes=notes,textures=ledger,old=old,prior_folder=prior_folder)


def release_dependencies(root,pack,dependencies):
    """Scoped header artwork requires its exact verified runtime and FRONT_END."""
    path=api.safe(root,api.BUILD_DATA+"/UI Runtime Compatibility.json")
    api.need(path.is_file() and isinstance(dependencies,dict),"HD UI artwork requires verified runtime compatibility policy")
    policy=api.read_json(path)
    front=pack["archives"].get("data0/UIS_LIB_FRONT_END.dat")
    common=pack["archives"].get("data0/UIS_LIB_COMMON.dat")
    if "commonSha256" in policy:
        api.need(common is not None and policy["commonSha256"]==api.digest(common),
                 "Native scrollbar artwork requires exact approved COMMON archive")
    owner=dependencies.get("runtimeOwner")
    api.need(policy.get("schema")==1 and policy.get("status")=="approved-runtime-static-native-predecessor" and
             policy.get("current_visual_test") is False and front is not None and
             policy.get("frontEndSha256")==api.digest(front) and
             isinstance(policy.get("runtimeSha256"),str) and re.fullmatch(r"[0-9a-f]{64}",policy["runtimeSha256"]) and
             policy["runtimeSha256"]==dependencies.get("runtimeSha256") and
             isinstance(owner,dict) and len(owner)==1 and all(isinstance(x,str) and x for x in owner.values()),
             "HD UI artwork requires matching verified FRONT_END and resolved runtime")
    evidence=policy.get("evidence",{})
    api.need(isinstance(evidence,dict) and bool(evidence),"HD UI compatibility evidence required")
    for rel,pin in evidence.items():
        api.need(api.digest(api.read(api.safe(api.REPO,rel)))==pin,"HD UI compatibility evidence changed")
    return [{"id":mid,"version":"="+version} for mid,version in sorted(owner.items())]
