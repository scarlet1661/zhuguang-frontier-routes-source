"""Compare original Shipping pixels in each pose and resolutions; assemble native and actual mesh views."""
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

LAB=Path(__file__).resolve().parents[2]
EV=LAB/"Automation/Evidence"
BASE=EV/"K01GalleyDrinkStudy/cradles-b/detail-r1"
FIRST=EV/"K01GalleySinkStudy/fixed-a"
OUT=FIRST/"fit-r2"
REVIEW=OUT/"review"
REVIEW.mkdir(exist_ok=True)
FONT=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
PAPER=(28,35,38)
INK=(237,240,239)


def read_json(p):
    return json.loads(p.read_bytes())


def rgb(p):
    with Image.open(p) as im:
        return im.convert("RGB")


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def board(pictures,columns,name):
    w,h=pictures[0][1].size
    title=40
    rows=(len(pictures)+columns-1)//columns
    out=Image.new("RGB",(columns*w,rows*(h+title)),PAPER)
    drawer=ImageDraw.Draw(out)
    for i,(label,pic) in enumerate(pictures):
        assert pic.size==(w,h)
        x=(i%columns)*w;y=(i//columns)*(h+title)
        drawer.text((x+12,y+4),label,font=FONT,fill=INK)
        out.paste(pic,(x,y+title))
    out.save(REVIEW/name)


def main():
    native=read_json(OUT/"native-reopen.json")
    assert native==read_json(OUT/"native-import.json")
    evidence=[]
    for height in (720,1080):
        for name in ["galley","galley-close"]:
            before=BASE/"shipping/after"/str(height)/(name+".png")
            after=OUT/"shipping"/str(height)/(name+".png")
            a,b=rgb(before),rgb(after); assert a.size==b.size==(height*16//9,height)
            diff=np.abs(np.asarray(a).astype(int)-np.asarray(b).astype(int)).max(axis=-1)
            scale=height/720
            zone=(650,240,850,390) if name=="galley" else (871,206,1280,710)
            x0,y0,x1,y1=(round(t*scale) for t in zone)
            count=int(np.count_nonzero(diff[y0:y1,x0:x1]>16))
            assert count>100,(height,name,count)
            first=rgb(FIRST/"shipping"/str(height)/(name+".png"))
            fit_diff=np.max(np.abs(np.asarray(b,dtype=int)-np.asarray(first,dtype=int)),axis=-1)
            fit_count=int(np.count_nonzero(fit_diff[y0:y1,x0:x1]>16))
            assert fit_count>30,(height,name,"second fit",fit_count)
            changed=diff>16; changed[y0:y1,x0:x1]=False
            evidence.append(dict(height=height,pose=name,before=str(before),after=str(after),
                                beforeSHA256=digest(before),afterSHA256=digest(after),zonePixelsAbove16=count,
                                firstToFinalZonePixelsAbove16=fit_count,
                                outsideZonePixelsAbove16=int(changed.sum())))
            if height==720 and name=="galley":
                board([("通道原位  |  原洗槽",a),("同一机位  |  A 固定弯管",b)],1,"720-aisle.png")
                crop=(329,172,913,429)
                board([("原洗槽  ·  720p 通道机位",a.crop(crop)),("固定弯管 A  ·  同机位原大裁切",b.crop(crop))],2,"720-counter-crop.png")
            if height==1080 and name=="galley-close":
                box=(1250,278,1920,1060)
                board([("走近  |  原画幅裁切",a.crop(box)),("同机位  |  固定弯管 A",b.crop(box))],2,"1080-close.png")
    if (OUT/"clay/outlet.png").is_file():
        labels=[("installed","装配斜视  ·  盆体和落水口"),("side","左侧  ·  两次连续弯管"),
                ("back","后侧  ·  压盖、立管和侧拨柄"),("outlet","出水口仰视  ·  端环和内凹孔板")]
        board([(s,rgb(OUT/"clay"/(n+".png"))) for n,s in labels],2,"actual-mesh.png")
    geo=read_json(OUT/"geometry.json")
    (OUT/"review.json").write_text(json.dumps(dict(status="isolated Shipping",captures=evidence,
        geometrySHA256=digest(OUT/"geometry.json"),editableSourceSHA256=digest(OUT/"K01-Galley-Fixed-Tap-A.blend"),
        nativeReopenSHA256=digest(OUT/"native-reopen.json"),retainedFirstFitReopenSHA256=digest(FIRST/"native-reopen.json"),
        retainedAssets=geo["reused"],fit=geo["clearance"],
        retainedGalleyReview=digest(BASE/"review.json")),ensure_ascii=False,indent=2),encoding="utf8")
    for e in evidence:print(e["height"],e["pose"],e["zonePixelsAbove16"],e["outsideZonePixelsAbove16"])


if __name__=="__main__":
    main()
