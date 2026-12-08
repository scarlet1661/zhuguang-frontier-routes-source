"""Prepare labelled review boards from the original full-size inspection photographs."""
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

lab=Path(__file__).resolve().parents[2]
out=lab/"Automation/Evidence/K01PilotSeatStudy/open-frame-b"
before_aisle=lab/"Automation/Evidence/K01BunkCurtainStudy/strap-a/upper-fall/shipping/after"
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
small=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",16)
def tagged(img,caption,font=font):
    img=img.convert("RGB")
    dst=Image.new("RGB",(img.width,img.height+39),(28,35,40))
    dst.paste(img,(0,39))
    ImageDraw.Draw(dst).text((15,5),caption,font=font,fill=(236,237,235))
    return dst
def openimg(path):
    with Image.open(path) as img:return img.convert("RGB")
def pair(old,new,name):
    assert old.size==new.size
    # Keep the seat tall enough to inspect at 1:1. Headers are outside the photographs.
    size=1280
    if old.width>size:
        scaled=(size,round(old.height*size/old.width))
        old=old.resize(scaled,Image.Resampling.LANCZOS)
        new=new.resize(scaled,Image.Resampling.LANCZOS)
    a=tagged(old,"现装 MAIN755")
    b=tagged(new,"隔离样件 B")
    dst=Image.new("RGB",(a.width,2*a.height))
    dst.paste(a,(0,0))
    dst.paste(b,(0,a.height))
    dst.save(out/(name+".jpg"),quality=94,subsampling=0)
def grey():
    frames=[tagged(openimg(out/"clay"/(key+".png")),caption,small) for key,caption in
            (("rear","正后方"),("rear-quarter","后侧斜看"),("side","侧面与座柱"),("joint","下横梁与座盘连接"))]
    w,h=frames[0].size
    img=Image.new("RGB",(2*w,2*h))
    for i,frm in enumerate(frames):img.paste(frm,(i%2*w,i//2*h))
    img.save(out/"actual-mesh-four-views.jpg",quality=93,subsampling=0)
def photos():
    measurements={}
    for h in (720,1080):
        root=out/"shipping"
        before=root/"before"/str(h)
        after=root/"after"/str(h)
        measured={}
        for name,source in (("aisle",before_aisle/str(h)),("rear-quarter",before),("pilot-eye",before)):
            old=openimg(source/(name+".png"))
            new=openimg(after/(name+".png"))
            delta=np.abs(np.asarray(old,dtype=np.int16)-np.asarray(new,dtype=np.int16)).max(axis=2)
            changed=delta>12
            if name=="pilot-eye":
                # Exclude only the bottom notification strip; include all instruments and glass.
                interior=delta[:int(h*.86)]
                measured[name]={"wholeFrameMax":int(delta.max()),"wholeFrameExact":bool(not delta.any()),
                                "glassAndPanelsChangedOver12":int((interior>12).sum()),
                                "glassAndPanelsMedian":float(np.median(interior))}
            else:
                measured[name]={"changedOver12":int(changed.sum())}
            if (h,name) in ((720,"aisle"),(1080,"rear-quarter"),(720,"pilot-eye")):
                pair(old,new,name+"-pair")
        measurements[str(h)]=measured
    (out/"photograph-comparison.json").write_text(json.dumps(measurements,indent=2),encoding="utf8")
    print(json.dumps(measurements),flush=True)
if __name__=="__main__":
    if sys.argv[1]=="grey":grey()
    else:photos()
