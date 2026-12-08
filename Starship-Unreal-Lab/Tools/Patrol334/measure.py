"""Measure local on/dark display contrast on native Shipping PNGs at identical poses."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from flight_audit import OUT, read, sha, write

def view(frame):
    return np.asarray(Image.open(frame).convert("RGB")) / 255.

def lightness(rgb):
    linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    return linear@np.array([.2126,.7152,.0722])

def measure(height):
    folder=OUT/str(height)
    report=read(folder/"phase-80.json")["presentationMetrics"]
    byfile={s["file"]:s for s in report["samples"]}
    rows=[]
    for t in (0,1):
        for camera in ("seat","chase"):
            name=f"patrol-{t}-{camera}-C.png"
            on=lightness(view(folder/name))
            off=lightness(view(folder/name.replace("-C","-D")))
            refs=byfile[name]["lights"]
            for i,ref in enumerate(refs):
                assert on.shape==(height,height*16//9) and ref["lod"]==2
                radius=8
                x,y=round(ref["x"]),round(ref["y"])
                assert ref["front"] and radius<x<on.shape[1]-radius and radius<y<height-radius
                yy,xx=np.mgrid[-radius:radius+1,-radius:radius+1]
                rr=(xx+x-ref["x"])**2+(yy+y-ref["y"])**2
                a=on[y-radius:y+radius+1,x-radius:x+radius+1]
                b=off[y-radius:y+radius+1,x-radius:x+radius+1]
                delta=a-b
                # Only this lamp's half of the crop counts, even at 720p.
                valid=np.ones_like(rr,dtype=bool)
                for j,other in enumerate(refs):
                    if i!=j:valid &= rr < (xx+x-other["x"])**2+(yy+y-other["y"])**2
                core=valid&(rr<=4.5**2)
                noise=np.percentile(abs(delta[valid&(rr>=6**2)]),95)
                mask=core&(delta>max(.04,float(noise)*3))
                ys,xs=np.where(mask)
                rows.append(dict(resolution=height,view=camera,epoch=t,ref=("left","right","top")[i],
                    rangeM=round(ref["rangeM"],1),cardPx=round(ref["meshCardPx"],2),
                    peakOn=round(float(a[core].max()),4),peakDelta=round(float(delta[core].max()),4),
                    noise95=round(float(noise),4),pixels=int(mask.sum()),
                    width=0 if not len(xs) else int(xs.max()-xs.min()+1),
                    height=0 if not len(ys) else int(ys.max()-ys.min()+1)))
    return rows

def sheet():
    folder=OUT/"1080"
    rows=read(folder/"phase-80.json")["presentationMetrics"]["samples"]
    byfile={s["file"]:s for s in rows}
    result=Image.new("RGB",(1280,822),(12,19,23))
    draw=ImageDraw.Draw(result)
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
    labels=[("0-seat-C","驾驶座 · 约 3 km"),("0-chase-C","提案追尾 · 约 3 km"),("2-chase-C","提案追尾 · 距边界约 110 m"),("3-chase-C","提案追尾 · 进入接应区")]
    for i,(key,label) in enumerate(labels):
        f="patrol-"+key+".png"
        im=Image.open(folder/f).convert("RGB");x=i%2*640;y=i//2*410
        result.paste(im.resize((640,360),Image.Resampling.LANCZOS),(x,y+36))
        draw.text((x+12,y+4),label,font=font,fill="#e4eff2")
        if i<2:
            pts=byfile[f]["lights"];cx=round(sum(p["x"] for p in pts)/3);cy=round(sum(p["y"] for p in pts)/3)
            cut=im.crop((cx-50,cy-30,cx+50,cy+30)).resize((200,120),Image.Resampling.NEAREST)
            result.paste(cut,(x+426,y+261))
            draw.rectangle((x+425,y+260,x+626,y+381),outline="#a8b5ba")
            draw.text((x+426,y+236),"灯区 · 原像素 2×",font=font,fill="white",stroke_width=2,stroke_fill="#17222a")
    result.save(OUT/"巡逻接应区实拍.jpg",quality=93)

if __name__=="__main__":
    rows=measure(720)+measure(1080)
    write(OUT/"photometry.json",dict(units="display-linear relative luminance from sRGB PNG",threshold="max(0.04, 3 times local 95th percentile absolute difference); width and height of pixels above threshold inside 4.5 px disk",samples=rows))
    sheet()
