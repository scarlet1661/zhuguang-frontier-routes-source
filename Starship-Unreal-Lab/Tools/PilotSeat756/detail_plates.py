"""Lay out comparison photographs without painting or relighting their contents."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw
import plates

lab=Path(__file__).resolve().parents[2]
base=lab/"Automation/Evidence/K01PilotSeatStudy/open-frame-b"
out=base.parent/"open-frame-b2"
plates.out=out


def stacked(frames):
    canvas=Image.new("RGB",(max(i.width for i in frames),sum(i.height for i in frames)),(28,35,40))
    y=0
    for frame in frames:
        canvas.paste(frame,(0,y))
        y+=frame.height
    return canvas


def row(frames):
    canvas=Image.new("RGB",(sum(i.width for i in frames),max(i.height for i in frames)),(28,35,40))
    x=0
    for frame in frames:
        canvas.paste(frame,(x,0))
        x+=frame.width
    return canvas


def comparison(name,height,destination):
    frames=[]
    for source,label in ((base,"B　初版"),(out,"B2　精修")):
        p=plates.openimg(source/"shipping/after"/str(height)/(name+".png"))
        if height==1080:
            # Same 960 px crop within both FULL 1920x1080 captures, original scale.
            p=p.crop((540,205,1500,985))
        frames.append(plates.tagged(p,label+"　·　普通客户端"))
    stacked(frames).save(out/destination,quality=95,subsampling=0)


def close_details():
    # Both sides use the same pixels from the real 1080p photographs, at original scale.
    pairs=[]
    for tag,box in (("肩部轴套与软包包边",(712,218,1232,446)),
                    ("侧梁压槽与靠背边缘",(712,435,1232,663)),
                    ("下端叉耳与底座",(714,680,1234,908))):
        frames=[]
        for folder,label in ((base,"B"),(out,"B2")):
            img=plates.openimg(folder/"shipping/after/1080/rear-quarter.png").crop(box)
            frames.append(plates.tagged(img,label+"　"+tag,plates.small))
        pairs.append(row(frames))
    stacked(pairs).save(out/"b-to-b2-details.jpg",quality=96,subsampling=0)


def stats():
    results={}
    for h in (720,1080):
        folder=Path("shipping/after")/str(h)
        row={}
        for name in ("aisle","rear-quarter","pilot-eye"):
            a=np.asarray(plates.openimg(base/folder/(name+".png")),dtype=np.int16)
            b=np.asarray(plates.openimg(out/folder/(name+".png")),dtype=np.int16)
            assert a.shape==b.shape==(h,h*16//9,3)
            diff=np.abs(a-b).max(axis=2)
            row[name]=dict(over12=int((diff>12).sum()),median=float(np.median(diff)))
            if name=="pilot-eye":
                glass=diff[:round(h*.86)]
                row[name].update(panelsAndGlassMedian=float(np.median(glass)),
                                 panelsAndGlassOver12=int((glass>12).sum()))
        results[str(h)]=row
    (out/"photograph-comparison.json").write_text(json.dumps(results,indent=2),encoding="utf8")
    print(json.dumps(results),flush=True)


if __name__=="__main__":
    import sys
    if sys.argv[1]=="grey":
        plates.grey()
    else:
        stats()
        comparison("aisle",720,"b-to-b2-aisle.jpg")
        comparison("rear-quarter",1080,"b-to-b2-rear-quarter.jpg")
        close_details()
