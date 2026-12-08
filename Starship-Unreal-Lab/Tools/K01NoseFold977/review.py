"""Measure the lit bevel in the original boarding photograph and assemble the review plates."""
from pathlib import Path
import json
import math
import re
import sys

import numpy as np
from PIL import Image,ImageDraw

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01NoseSkid976.review import panel, font, read
from Workflow.shared_markdown import insert_before

ev=here.parents[1]/"Automation/Evidence"
out=ev/here.name
review=out/"review"

def project(points,s):
    eye=np.array([float(v) for v in re.findall(r"=([-0-9.]+)",s["camera"])])
    pitch,yaw,roll=np.deg2rad([float(v) for v in re.findall(r"=([-0-9.]+)",s["rotation"])])
    assert abs(roll)<1.e-5
    forward=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    right=np.array([-np.sin(yaw),np.cos(yaw),0])
    up=np.cross(forward,right)
    delta=np.asarray(points)-eye
    w,h=s["vpWidth"],s["vpHeight"]
    focal=(w/2)/np.tan(np.deg2rad(s["fov"]/2))
    return np.column_stack([w/2+focal*(delta@right)/(delta@forward),
                            h/2-focal*(delta@up)/(delta@forward)])

def width(image,pixel):
    # Median of 3 adjacent columns through the model station. Count the connected
    # highlight at half contrast above the adjacent broad painted face.
    x=int(round(pixel[:,0].mean()))
    y0=math.floor(pixel[:,1].min())
    y1=math.ceil(pixel[:,1].max())
    y=np.arange(y0-6,y1+6)
    luma=image[y,x-1:x+2,:]@[.2126,.7152,.0722]
    v=np.median(luma,axis=1)
    inner=(y>=y0-1)&(y<=y1+1)
    side=float(np.median(v[y<y0-2]))
    peak=int(np.argmax(np.where(inner,v,-1.)))
    contrast=float(v[peak]-side)
    assert contrast>8.,(x,y,v)
    lit=v>side+contrast*.5
    a=b=peak
    while a and lit[a-1]:
        a-=1
    while b<len(y)-1 and lit[b+1]:
        b+=1
    return dict(column=x,first=int(y[a]),last=int(y[b]),widthPx=b-a+1,
                sideLuma=round(side,1),peakLuma=round(float(v[peak]),1))

def full_pair(images,labels):
    w=1120
    h=w*images[0].height//images[0].width
    plate=Image.new("RGB",(w,2*(h+35)+4),(24,31,34))
    draw=ImageDraw.Draw(plate)
    for i,(img,label) in enumerate(zip(images,labels)):
        y=i*(h+39)
        draw.text((12,y+4),label,font=font,fill="white")
        plate.paste(img.resize((w,h),Image.Resampling.LANCZOS),(0,y+35))
    plate.save(review/"boarding-full.jpg", quality=94)

def main():
    mount=read(out/"selected-assets.json")
    base,sel=map(Path,(mount["base"],mount["directory"]))
    manifest=read(out/"model/manifest.json")["parts"]["SM_K01_ForwardShell829"]
    recipe=read(sel/"recipe.json")
    assert recipe["rows"]["SM_K01_ForwardShell829"]["sha256"]==manifest["sha256"]
    assert read(sel/"create.json")==read(sel/"reopen.json")
    section=manifest["sectionAt953"][1]
    labels=["MAIN976 · 改前","MAIN977 · 放宽折面"]
    stats={}
    for h in (720,1080):
        dirs=[ev/"K01NoseSkid976/shipping"/base.name/str(h),out/"shipping"/sel.name/str(h)]
        reports=[read(d/"captures.json") for d in dirs]
        assert reports[0]["clientSha256"]==reports[1]["clientSha256"]
        for d in dirs:
            phase=read(d/"phase-110.json")
            assert phase["actualPackagedClient"] and phase["passed"]
            assert not any(phase[k] for k in ("nativeWindow","osInput","personalSaveAccessed"))
        a,b=[next(s for s in r["samples"] if s["file"]=="haven-glass.png") for r in reports]
        assert all(a[k]==b[k] for k in ("vpWidth","vpHeight","camera","rotation","fov","exposure","meshParts"))
        pics=[p/"haven-glass.png" for p in dirs]
        imgs=[Image.open(p).convert("RGB") for p in pics]
        stats[h]=[width(np.asarray(img),project(section[key],b)) for img,key in zip(imgs,("worldBefore","worldAfter"))]
        assert stats[h][1]["widthPx"]>stats[h][0]["widthPx"]+1
        if h==1080:
            full_pair(imgs,labels)
            panel(review/"nose-pair.png",[(l,p,(1260,515,1605,758)) for l,p in zip(labels,pics)],520)
    panel(review/"clay-views.jpg",[(l,review/("clay-"+k+".png"),None) for l,k in
          [("斜侧","side"),("从下方看折面","under"),("护板拆视","separate")]],360)
    (review/"verification.json").write_text(json.dumps(dict(stationXcm=953,source=base.name,selected=sel.name,
         section=section,captureWidths=stats),ensure_ascii=False,indent=2),encoding="utf8")
    if "--record" in sys.argv:
        assert Path(read(out/"playable.json")["launcher"]).is_file()
        insert_before(ev.parents[2]/"Starship-Interior/docs/并行开发.md","## MAIN976 ·",
            "## MAIN977 · 红隼 A 版机鼻护板放宽下折面（隔离）\n\n"
            "- 两舷沿 MAIN976 的板身拓宽下沿受光折面，在 X 953 cm 截面由 3.31 cm 增至 11.02 cm，沿船长方向顺光，收回原两端。沿用原网格拓扑、材质与沉头位。\n"
            +f"- 普通 Shipping 原登船侧机位复用 MAIN976 两档改前。1080p 同一截面亮面 {stats[1080][0]['widthPx']} → {stats[1080][1]['widthPx']} px，720p 为 {stats[720][0]['widthPx']} → {stats[720][1]['widthPx']} px。整船、局部与灰模见 Automation/Evidence/K01NoseFold977/review。",
            identity="## MAIN977 ·")
    print(stats)

if __name__=="__main__":
    main()
