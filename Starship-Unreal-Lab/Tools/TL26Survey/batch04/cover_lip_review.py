"""Compare actual pixels against G1b and its previously measured illumination reference."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from cover_lips import ART, BASE, OUT, PACKS, read, sha, write
from reveal_review import pair


def rgb(path):
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB"),dtype=np.int16)


def old_strip_width(image, original):
    h,w=image.shape[:2]
    columns=np.arange(w//4,3*w//4)
    centre=h*(.30+.43*columns/(w-1))
    band=np.abs(np.arange(h)[:,None]-centre[None,:])<.025*h
    raised=(image[:,columns]-original[:,columns]).max(axis=2)>16
    widths=(raised & band).sum(axis=0)
    return dict(columns=len(columns),columnsWithBrightening=int((widths>0).sum()),
                medianWidthPx=float(np.median(widths)),p95WidthPx=float(np.percentile(widths,95)))


def native_crop_pair(p,rect,dest,captions):
    x1,y1,x2,y2=rect
    w,h=x2-x1,y2-y1
    out=Image.new("RGB",(2*w+6,h+42),(29,33,36))
    draw=ImageDraw.Draw(out)
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",19)
    for col,(state,title) in enumerate(zip(("before","after"),captions)):
        x=col*(w+6)
        with Image.open(p[state]["path"]) as im:
            out.paste(im.convert("RGB").crop(rect),(x,42))
        draw.text((x+12,7),title,fill="#edf0eb",font=font)
    out.save(dest)


def run():
    pairs=read(OUT/"originals.json")
    root=OUT/"review"
    root.mkdir(exist_ok=True)
    sill=read(BASE/"originals.json")
    prev=read(BASE/"review/raster-difference.json")
    masks={}
    for name in PACKS:
        with np.load(ART/PACKS[name][0]/"data/see-out-pixels.npz", allow_pickle=False) as coords:
            masks.update({k:coords[k].copy() for k in coords.files if k.endswith("_before")})
    stats={}
    for key,p in pairs.items():
        height,filename=key.split("/")
        name=Path(filename).stem
        assert all(sha(Path(p[s]["path"]))==p[s]["sha256"] for s in ("before","after"))
        b,a=(rgb(p[s]["path"]) for s in ("before","after"))
        delta=abs(a-b)
        yy,xx=np.nonzero(delta.max(axis=2)>16)
        r=dict(maxRGBDelta=int(delta.max()),meanAbsoluteRGB=float(delta.mean()),pixelsAbove16=len(xx),
               regionAbove16=[int(xx.min()),int(yy.min()),int(xx.max()),int(yy.max())] if len(xx) else None)
        mask=masks.get(name.replace("-","_")+"_"+height+"p_before")
        if mask is not None:
            y,x=mask.T
            r["formerThroughPixelCentres"]=dict(count=len(mask),beforeMedianRGB=np.median(b[y,x],axis=0).tolist(),
                afterMedianRGB=np.median(a[y,x],axis=0).tolist(),darkerAbove16=int(((b[y,x]-a[y,x]).max(axis=1)>16).sum()))
        if name=="sill_inside":
            old=rgb(sill[key]["before"]["path"])
            measure_before,measure_after=old_strip_width(b,old),old_strip_width(a,old)
            assert measure_before["columnsWithBrightening"]==prev[key]["sillLightLine"]["visibleColumns"]
            r["centralStripVsOriginalPreG1b"]={"before":measure_before,"after":measure_after,"thresholdRGBRise":16}
        stats[key]=r
    write(root/"photometry.json",stats)
    native_crop_pair(pairs["1080/sill_inside.png"],(567,370,1353,699),root/"sill-detail.png",
                     ("G1b  舱内门槛","G1c + G1d  舱内门槛"))
    native_crop_pair(pairs["1080/head_inside.png"],(567,346,1353,694),root/"head-detail.png",
                     ("G1b  舱内门楣","G1c + G1d  舱内门楣"))
    for cam,title in (("standing-sill","站位低头"),("standing-head","站位抬头"),("sill_outside","舱外门槛"),("head_outside","舱外门楣")):
        p=pairs["1080/"+cam+".png"]
        pair([(p["before"]["path"],"G1b · "+title),(p["after"]["path"],"G1c + G1d · "+title)],root/(cam+".jpg"))
    print({k:r for k,r in stats.items() if "sill_inside" in k or k.startswith("1080/")},flush=True)

if __name__=="__main__":
    run()
