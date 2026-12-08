"""Make review plates from original photographs and the actual model, without changing their lighting."""
from pathlib import Path
import json
import math
import hashlib
import re
import numpy as np
from PIL import Image,ImageDraw,ImageFont

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/"Automation/Evidence/K01CockpitSideCabinetStudy/paddle-a"
B2=LAB/"Automation/Evidence/K01PilotSeatStudy/open-frame-b2/shoulder-fit/shipping/after/720"
import sys
stock=OUT/"shipping/before/720"
if "stock-paint" in sys.argv:
    OUT=OUT/"paint-match"
candidate=OUT/"shipping/after/720"
plates=OUT/"review"
plates.mkdir(exist_ok=True)
title_font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",23)
def size_pair(items, filename):
    width,height=items[0][0].size
    assert len(items) in (2,4)
    sheet=Image.new("RGB",(2*width+4,(height+42)*(len(items)//2)),(30,36,39))
    draw=ImageDraw.Draw(sheet)
    for i,(img,label) in enumerate(items):
        x=(i%2)*(width+4)
        y=(i//2)*(height+42)
        assert img.size==(width,height)
        draw.text((x+13,y+5),label,font=title_font,fill=(235,237,236))
        sheet.paste(img,(x,y+42))
    sheet.save(plates/filename,quality=94,subsampling=0,optimize=True)
def opening(file):
    with Image.open(file) as im:
        return im.convert("RGB")
def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()
def read(file):
    return json.loads(file.read_bytes())
def projection(sample,center_x,center_z,half_w,half_h):
    values=lambda s:[float(p) for p in re.findall(r"[-+]?\d+(?:\.\d+)?",s)]
    eye=np.array(values(sample["cameraLocal"]))
    pitch,yaw,_=np.radians(values(sample["rotation"]))
    aim=np.array([math.cos(pitch)*math.cos(yaw),math.cos(pitch)*math.sin(yaw),math.sin(pitch)])
    right=np.array([-math.sin(yaw),math.cos(yaw),0])
    up=np.cross(aim,right)
    focal=640/math.tan(math.radians(sample["fov"]/2))
    pixels=[]
    for x in (center_x-half_w,center_x+half_w):
        for z in (center_z-half_h,center_z+half_h):
            v=np.array([x,170.5,z])-eye
            pixels.append((640+focal*np.dot(right,v)/np.dot(aim,v),360-focal*np.dot(up,v)/np.dot(aim,v)))
    return [math.floor(min(i[0] for i in pixels)),math.floor(min(i[1] for i in pixels)),
            math.ceil(max(i[0] for i in pixels)),math.ceil(max(i[1] for i in pixels))]
record={}
views=(("rear-quarter",B2),("locker-oblique",stock))
for name,base in views:
    a=base/(name+".png")
    b=candidate/(name+".png")
    before,after=opening(a),opening(b)
    assert before.size==after.size==(1280,720)
    meta=read(candidate/"captures.json")
    sample=next(s for s in meta["samples"] if s["file"]==name+".png")
    box=projection(sample,691,72.5,9,7.1)
    x1,y1,x2,y2=box
    assert 0<x1<x2<1280 and 0<y1<y2<720
    delta=np.max(np.abs(np.array(before,dtype=np.int16)-np.array(after,dtype=np.int16)),axis=2)
    changed=int((delta[y1:y2,x1:x2]>12).sum())
    assert changed>100,(name,box,changed)
    record[name]=dict(before=str(a),beforeSha256=sha(a),after=str(b),afterSha256=sha(b),
                      latchProjectedBounds=box,changedOver12WithinProjectedLatch=changed,
                      camera=sample)
    if name=="rear-quarter":
        size_pair([(before,"座后原机位　·　改前"),(after,"座后原机位　·　方案 A")],"seat-pair.jpg")
    else:
        # Matched 1:1 crop of the original frame, including the outside edge and the cabinet next to it.
        roi=(240,136,1080,666)
        size_pair([(before.crop(roi),"走近斜视　·　改前"),(after.crop(roi),"走近斜视　·　方案 A")],"close-pair.jpg")
        size_pair([(before,"走近斜视　·　改前"),(after,"走近斜视　·　方案 A")],"close-full-pair.jpg")
gray=[("door-quarter","整扇柜门"),("paddle","压柄与指窝"),("rear-hem","背面折边"),("exploded","拆开看　·　指窝、安装框、压柄")]
size_pair([(opening(OUT/"clay"/(fn+".png")),label) for fn,label in gray],"actual-mesh.jpg")
meta=read(OUT/"native-reopen.json")
checks=read(OUT/"geometry.json")
(OUT/"review.json").write_text(json.dumps(dict(stage="isolated Shipping 720p",
    desktopInstalled=False,openedGameplay=False,sourceMeshes=checks["assets"],
    nativeReopen=meta, protectedParts=checks["protected"], views=record,
    claySource=str(OUT/"K01-StarboardLocker-A.blend"),
    plates={p.name:sha(p) for p in sorted(plates.glob("*.jpg"))}),ensure_ascii=False,indent=2),encoding="utf8")
print({k:(v["latchProjectedBounds"],v["changedOver12WithinProjectedLatch"]) for k,v in record.items()})
