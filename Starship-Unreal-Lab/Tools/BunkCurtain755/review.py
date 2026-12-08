"""Make native-scale paired crops, keep the original full frames and the camera receipts."""
from pathlib import Path
import hashlib
import itertools
import json
import math
import re
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont


lab=Path(__file__).resolve().parents[2]
out=lab/"Automation/Evidence/K01BunkCurtainStudy/strap-a"
baseline=out/"shipping/before"
if sys.argv[1:]==["fit"]:
    out=out/"fit"
draped=sys.argv[1:] in (["drape"],["drape-r2"])
if draped:
    baseline=out/"fit/shipping/after"
    out=out/sys.argv[1]
centered=sys.argv[1:]==["mid-tie"]
if centered:
    baseline=out/"drape-r2/shipping/after"
    out=out/"mid-tie"
upper=sys.argv[1:]==["upper-fall"]
if upper:
    baseline=out/"mid-tie/shipping/after"
    out=out/"upper-fall"
review=out/"review"
review.mkdir(exist_ok=True)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",19)
small=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",16)
bg="#192329"
fg="#edf1ef"
def load(p):
    return json.loads(p.read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def labels(s):
    return list(map(float,re.findall(r"[-+]?\d+(?:\.\d+)?",s)))
def crop_box(row,h):
    eye=np.array(labels(row["cameraLocal"]))
    p,y,_=map(math.radians,labels(row["rotation"]))
    sp,cp,sy,cy=math.sin(p),math.cos(p),math.sin(y),math.cos(y)
    forward=np.array([cp*cy,cp*sy,sp])
    right=np.array([-sy,cy,0])
    up=np.cross(forward,right)
    w=h*16//9
    f=w/2/math.tan(math.radians(row["fov"]*.5))
    points=np.array(list(itertools.product((291.,344.),(-184.,-168.),(61.,243.))))-eye
    xy=np.array([w*.5+f*(points@right)/(points@forward),h*.5-f*(points@up)/(points@forward)])
    l,t=xy.min(1)
    r,b=xy.max(1)
    pad=max(40*h/720,(r-l)*.55)
    return (max(0,math.floor(l-pad)),max(0,math.floor(t-13*h/720)),
            min(w,math.ceil(r+pad)),min(h,math.ceil(b+17*h/720)))


measured={}
for h in (720,1080):
    dirs=[baseline/str(h),out/"shipping/after"/str(h)]
    receipts=[load(d/"captures.json") for d in dirs]
    assert receipts[0]["clientSha256"]==receipts[1]["clientSha256"]
    for idx,frame in enumerate(("aisle.png","bedside.png")):
        rows=[r["samples"][idx] for r in receipts]
        assert {k:v for k,v in rows[0].items() if k!="curtain"}=={k:v for k,v in rows[1].items() if k!="curtain"}
        files=[d/frame for d in dirs]
        frames=[Image.open(f).convert("RGB") for f in files]
        assert all(im.size==(h*16//9,h) for im in frames)
        rect=crop_box(rows[0],h)
        if upper and frame=="bedside.png":
            # Use the same real-pixel upper panel as the previous shape review.
            rect=tuple(round(v*h/1080) for v in (799,0,1104,553))
        cuts=[im.crop(rect) for im in frames]
        diff=np.max(np.abs(np.asarray(cuts[0],dtype=np.int16)-np.asarray(cuts[1],dtype=np.int16)),axis=2)
        w,y=cuts[0].size
        board=Image.new("RGB",(2*w+12,y+47),bg)
        draw=ImageDraw.Draw(board)
        captions=("上一版 A","修订 A · 束带收帘") if draped else ("现装","A  束带收帘")
        if centered:
            captions=("调整前","束带移至帘身中点")
        if upper:
            captions=("原上半幅","修订上半幅")
        for j,label in enumerate(captions):
            x=j*(w+12)
            draw.text((x+10,10),label,fill=fg,font=font)
            board.paste(cuts[j],(x,47))
        file=f"{Path(frame).stem}-{h}-pair.png"
        board.save(review/file)
        measured[f"{h}/{frame}"]={"cropXYXY":rect,"fullFrameSize":frames[0].size,"cropPixelsOver12":int((diff>12).sum()),
             "beforeSHA256":sha(files[0]),"afterSHA256":sha(files[1]),"pair":file}

panels=[("aisle-oblique","通道侧斜视"),("profile","侧面"),("bed-reverse","床内反看"),("web-and-slider","腰带与调节扣")]
cw,ch=322,451
sheet=Image.new("RGB",(cw*4+24,ch+44),bg)
draw=ImageDraw.Draw(sheet)
for i,(file,caption) in enumerate(panels):
    image=Image.open(out/"clay"/(file+".png")).convert("RGB")
    x=i*(cw+8)
    sheet.paste(image.resize((cw,ch),Image.Resampling.LANCZOS),(x,44))
    draw.text((x+9,11),caption,fill=fg,font=small)
sheet.save(review/"clay-four-views.jpg",quality=94,subsampling=0)
geometry=load(out/"geometry.json")
receipt=dict(design="A",baseline=754,scope="isolated Shipping review",seedSHA256=sha(lab/"Automation/Evidence/Circuit16/normal/shipping/720/crew-seed.json"),
             geometries=geometry["assets"],ringCenters=geometry["anchorCentersUE"],frames=measured,
             native=load(out/"native-ready.json"),overlay=load(out/"bundle/files.json"),
             observerSHA256=receipts[0]["clientSha256"])
if (out/"bed-clearance.json").is_file():
    receipt["bedspread"]=load(out/"bed-clearance.json")
    receipt["materialMapping"]="MI_mat_0023 cloth and MI_mat_0008 woven web use the second UV set; K-01 stock cloth density."
if draped:
    receipt["comparedWith"]="strap-a/fit, the preceding tied A candidate"
    receipt["fit"]=load(out/"fit.json")
    receipt["clothMaterial"]=load(out/"material-reopen.json")
    receipt["waistHardwareFBXUnchanged"]=sha(out/"fbx/batch_001_part_00161.fbx")==sha(out.parent/"fit/fbx/batch_001_part_00161.fbx")
    assert receipt["waistHardwareFBXUnchanged"]
if centered:
    receipt["comparedWith"]="strap-a/drape-r2, previous canvas"
    receipt["tiePlacement"]=geometry["tiePlacement"]
    receipt["fit"]=load(out/"fit.json")
    previous=load(out.parent/"drape-r2/native-ready.json")
    receipt["reusedClothMaterial"]={k:h for k,h in receipt["native"].items() if "/BunkCurtain755/" in k}
    assert len(receipt["reusedClothMaterial"])==3
    assert all(previous[k]==h for k,h in receipt["reusedClothMaterial"].items())
if upper:
    receipt["comparedWith"]="strap-a/mid-tie"
    receipt["fit"]=load(out/"fit.json")
    previous=load(out.parent/"mid-tie/native-ready.json")
    receipt["unchangedNative"]=[k for k,h in receipt["native"].items() if previous[k]==h]
    assert len(receipt["unchangedNative"])==4
    angles=(("aisle-oblique","斜视",(125,8,373,355)),("profile","侧面",(156,8,349,355)))
    board=Image.new("RGB",(2*sum(rect[2]-rect[0] for _,_,rect in angles)+24,390),bg)
    pen=ImageDraw.Draw(board)
    left=0
    for name,caption,rect in angles:
        for root,label in ((out.parent/"mid-tie","原版"),(out,"修订")):
            im=Image.open(root/"clay"/(name+".png")).convert("RGB").crop(rect)
            board.paste(im,(left,40))
            pen.text((left+8,8),caption+" · "+label,fill=fg,font=small)
            left+=im.width+8
    board.save(review/"upper-clay-pairs.png")
(review/"receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(measured,indent=2))
