"""Local face-landmark framing using an approved Amon-Ra portrait as anchor."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw
from fetch_portraits import LOCAL, digest, atomic
from portrait_paths import ART, PROVENANCE

MODEL = Path(__file__).parent/"Research Inputs/Face Detector/face_detection_yunet_2023mar.onnx"
MODEL_SHA = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"
PREVIOUS = LOCAL/"Normalized/c6f3c5a06b53-06415b60b737-256px"
ANCHOR = "936"
BOTTOM = 213


def face(im, det):
    prepared=im.copy()
    prepared.thumbnail((640,640),Image.Resampling.LANCZOS)
    bg=Image.new("RGB",prepared.size,(128,128,128))
    bg.paste(prepared,mask=prepared.getchannel("A"))
    det.setInputSize(prepared.size)
    _, detections=det.detect(cv2.cvtColor(np.asarray(bg),cv2.COLOR_RGB2BGR))
    if detections is None or len(detections)!=1:
        raise ValueError("missing or multiple faces")
    d=detections[0].astype(float)
    d[:14:2]*=im.width/prepared.width
    d[1:14:2]*=im.height/prepared.height
    eyes=(d[4:6]+d[6:8])/2
    iod=math.dist(d[4:6],d[6:8])
    if d[-1]<0.80 or not 0.25<iod/d[2]<0.8 or abs(d[5]-d[7])>iod*.28:
        raise ValueError("low confidence or implausible eye geometry")
    return d,eyes,iod


def frame(im, detector, target):
    d,eyes,iod=face(im,detector)
    td,teyes,tiod=target
    scale=math.exp(0.6*math.log(tiod/iod)+0.2*math.log(td[2]/d[2])+0.2*math.log(td[3]/d[3]))
    if scale>1:
        raise ValueError("source would need upscale")
    new=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS)
    x=round(teyes[0]-eyes[0]*scale); y=round(teyes[1]-eyes[1]*scale)
    canvas=Image.new("RGBA",(256,256))
    canvas.paste(new,(x,y))
    canvas.paste((0,0,0,0),(0,BOTTOM,256,256))
    mask=canvas.getchannel("A")
    bounds=mask.point(lambda a:255 if a>=16 else 0).getbbox()
    if not bounds or bounds[1]<12 or bounds[3]<BOTTOM-20:
        raise ValueError("head clipped or insufficient shoulder coverage")
    nd,neyes,niod=face(canvas,detector)
    if math.dist(teyes,neyes)>9 or abs(niod-tiod)>7:
        raise ValueError("post-render landmarks deviate")
    return canvas, dict(face_score=float(d[-1]),eye_center=neyes.tolist(),eye_distance=niod,
                        face_width=float(nd[2]),face_height=float(nd[3]),
                        alpha_bounds=bounds,scale=scale)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ids",nargs="+")
    p.add_argument("--receipt",type=Path,default=LOCAL/"downloads.json")
    p.add_argument("--previous",type=Path,default=(PREVIOUS if (PREVIOUS/f"{ANCHOR}.png").is_file() else ART/"Replacements"))
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    if digest(MODEL.read_bytes())!=MODEL_SHA: raise ValueError("Model hash mismatch")
    cv2.setNumThreads(1)
    det=cv2.FaceDetectorYN.create(str(MODEL),"",(256,256),0.65)
    reference=Image.open(a.previous/f"{ANCHOR}.png").convert("RGBA")
    target=face(reference,det)
    receipt=json.loads(a.receipt.read_text())
    output=(a.output or LOCAL/("Face Framing Sample" if a.ids else "Face Framing Full")).resolve()
    if not output.is_relative_to(PROVENANCE.resolve()) or output.exists():
        raise ValueError("Choose a new output folder inside Asset Provenance; never overwrite a sealed receipt")
    output.mkdir(parents=True)
    result=[]
    names={}
    for row in receipt["photos"]:
        pid=row["portrait_id"]
        if a.ids and pid not in a.ids: continue
        old=Image.open(a.previous/f"{pid}.png").convert("RGBA")
        src=row["selected"]
        data=(LOCAL/"Download Cache"/src["cache_file"]).read_bytes()
        if digest(data)!=src["sha256"]:raise ValueError("Cache hash")
        try:
            new, metrics = frame(Image.open(io.BytesIO(data)).convert("RGBA"),det,target)
            if pid==ANCHOR:
                new=old
                d,eyes,iod=target
                metrics=dict(face_score=float(d[-1]),eye_center=eyes.tolist(),eye_distance=iod,
                             face_width=float(d[2]),face_height=float(d[3]),scale=0.0)
            status="normalized" if pid!=ANCHOR else "reference preserved"
        except ValueError as exc:
            new=old;metrics={"reason":str(exc)};status="held previous"
        image=io.BytesIO();new.save(image,format="PNG")
        atomic(output/f"{pid}.png",image.getvalue())
        name=row.get("name") or pid
        result.append(dict(portrait_id=pid,name=name,status=status,sha256=digest(image.getvalue()),**metrics))
    atomic(output/"receipt.json", (json.dumps({"model_sha256":MODEL_SHA,"opencv":cv2.__version__,
           "source_receipt_sha256":digest(a.receipt.read_bytes()),
           "anchor":ANCHOR,"target_eye":target[1].tolist(),"target_eye_distance":target[2],
           "target_face":target[0][:4].tolist(),"photos":result},indent=2)+"\n").encode())
    if a.ids:
        sheet=Image.new("RGB",(512,288*len(result)),(65,65,65));draw=ImageDraw.Draw(sheet)
        for y,r in enumerate(result):
            pid=r["portrait_id"]; before=Image.open(a.previous/f"{pid}.png"); after=Image.open(output/f"{pid}.png")
            sheet.paste(before,(0,y*288),before);sheet.paste(after,(256,y*288),after)
            draw.text((12,y*288+260),r["name"]+" - before",fill="white")
            draw.text((268,y*288+260),r["status"],fill="white")
        sheet.save(output/"Comparison.png")
    from collections import Counter
    print(Counter(r["status"] for r in result),output)


if __name__=="__main__":main()
