"""Repair seven held framing cases using reviewed alternate detector scales."""
import json, math, shutil
import cv2
import numpy as np
from PIL import Image, ImageDraw
from frame_portraits import MODEL, MODEL_SHA, PREVIOUS, LOCAL, face, digest, atomic, BOTTOM
import io

# Source/verification detector widths selected by deterministic minimum landmark
# deviation among 320,448,512,640,768,960 source and 256,320,448,512 output.
REVIEWED={"1095":(960,448),"1538":(512,448),"559":(512,512),
          "875":(768,448),"1815":(640,320),"1266":(640,512),"2554":(448,448)}

def detect(im,width,det):
    sm=im.resize((width,round(im.height*width/im.width)))
    bg=Image.new("RGB",sm.size,(128,128,128));bg.paste(sm,mask=sm.getchannel("A"))
    det.setInputSize(sm.size)
    _, rows=det.detect(cv2.cvtColor(np.asarray(bg),cv2.COLOR_RGB2BGR))
    if rows is None:raise ValueError("No face")
    a=max(rows,key=lambda d:d[-1]).astype(float)
    if a[-1]<.8:raise ValueError("Low confidence")
    a[:14:2]*=im.width/sm.width;a[1:14:2]*=im.height/sm.height
    return a,(a[4:6]+a[6:8])/2,math.dist(a[4:6],a[6:8])

def main():
    if digest(MODEL.read_bytes())!=MODEL_SHA:raise ValueError("Model hash")
    cv2.setNumThreads(1)
    det=cv2.FaceDetectorYN.create(str(MODEL),"",(256,256),.65)
    td,te,ti=face(Image.open(PREVIOUS/"936.png").convert("RGBA"),det)
    src=LOCAL/"Face Framing Full"
    out=LOCAL/"Face Framing Final"
    if out.exists():raise ValueError("Refuse overwrite final")
    receipt=json.loads((src/"receipt.json").read_text())
    sources={r["portrait_id"]:r for r in json.loads((LOCAL/"downloads.json").read_text())["photos"]}
    held={r["portrait_id"] for r in receipt["photos"] if r["status"]=="held previous"}
    if held!=set(REVIEWED):raise ValueError("Unexpected held set")
    out.mkdir()
    sheet=Image.new("RGB",(512,288*len(held)),(65,65,65));draw=ImageDraw.Draw(sheet)
    y=0
    for row in receipt["photos"]:
        pid=row["portrait_id"]
        before=(src/f"{pid}.png").read_bytes()
        if digest(before)!=row["sha256"]:raise ValueError("Prior PNG hash")
        if pid not in held:
            atomic(out/f"{pid}.png",before);continue
        s=sources[pid]["selected"];data=(LOCAL/"Download Cache"/s["cache_file"]).read_bytes()
        if digest(data)!=s["sha256"]:raise ValueError("Source hash")
        im=Image.open(io.BytesIO(data)).convert("RGBA")
        w,ww=REVIEWED[pid];a,e,i=detect(im,w,det)
        scale=math.exp(.6*math.log(ti/i)+.2*math.log(td[2]/a[2])+.2*math.log(td[3]/a[3]))
        if scale>1:raise ValueError("Upscale")
        new=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS)
        canvas=Image.new("RGBA",(256,256));canvas.paste(new,(round(te[0]-e[0]*scale),round(te[1]-e[1]*scale)))
        canvas.paste((0,0,0,0),(0,BOTTOM,256,256))
        bounds=canvas.getchannel("A").point(lambda a:255 if a>=16 else 0).getbbox()
        aa,ee,ii=detect(canvas,ww,det)
        if math.dist(te,ee)>3 or abs(ti-ii)>3 or bounds[1]<12:raise ValueError("Bad final geometry")
        if bounds[3]<BOTTOM and pid!="2554":raise ValueError("Unexpected shorter crop")
        oldreason=row.pop("reason")
        buf=io.BytesIO();canvas.save(buf,format="PNG")
        atomic(out/f"{pid}.png",buf.getvalue())
        row.update(status="normalized reviewed",sha256=digest(buf.getvalue()),previous_hold=oldreason,
                   source_detector_width=w,verify_detector_width=ww,face_score=float(a[-1]),
                   eye_center=ee.tolist(),eye_distance=ii,face_width=float(aa[2]),
                   face_height=float(aa[3]),alpha_bounds=bounds,scale=scale)
        if pid=="2554":
            row["crop_note"]="Original source terminates at y193 after eye/face alignment; preserve exact face scale, do not fabricate shoulders."
        old=Image.open(io.BytesIO(before));sheet.paste(old,(0,y*288),old);sheet.paste(canvas,(256,y*288),canvas)
        draw.text((8,y*288+260),row["name"]+" - before",fill="white");draw.text((264,y*288+260),"Reviewed geometry",fill="white");y+=1
    receipt["prior_framing_receipt_sha256"]=digest((src/"receipt.json").read_bytes())
    receipt["reviewed_held_count"]=len(held)
    atomic(out/"receipt.json",(json.dumps(receipt,indent=2)+"\n").encode())
    sheet.save(out/"Reviewed Comparison.png")
    print("receipt",digest((out/"receipt.json").read_bytes()),"portraits",len(receipt["photos"]))

if __name__=="__main__":main()
