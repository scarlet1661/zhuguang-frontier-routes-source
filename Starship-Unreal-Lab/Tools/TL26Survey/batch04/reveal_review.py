"""Lay out actual Shipping captures and retain native resolution in each original."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from reveal_revision import OUT, read, write

def pair(srcs,out,w=780):
    down=Image.Resampling.LANCZOS
    h=w*9//16
    board=Image.new("RGB",(w*2,h+43),(29,33,36)); draw=ImageDraw.Draw(board)
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",21)
    for i,(p,text) in enumerate(srcs):
        with Image.open(p) as im: board.paste(im.convert("RGB").resize((w,h),down),(w*i,0))
        draw.text((w*i+14,h+7),text,font=font,fill="#f2f3ee")
    board.save(out,quality=94,subsampling=0)

def run():
    photos=read(OUT/"originals.json")
    review=OUT/"review";review.mkdir(exist_ok=True)
    names={"closed-inside":"舱内站位","closed-outside":"舱外站位","sill_inside":"舱内门槛","head_inside":"舱内门楣","sill_outside":"舱外门槛","head_outside":"舱外门楣"}
    stats={}
    for key,p in photos.items():
        res,name=key.split("/")
        a,b=Path(p["before"]["path"]),Path(p["after"]["path"])
        with Image.open(a) as ia,Image.open(b) as ib:
            x=np.asarray(ia.convert("RGB"),dtype=np.int16);y=np.asarray(ib.convert("RGB"),dtype=np.int16)
            mask=np.max(np.abs(x-y),axis=2)>16
            yy,xx=np.where(mask)
            stats[key]={"changedAbove16":int(mask.sum()),"box":list(map(int,(xx.min(),yy.min(),xx.max(),yy.max()))) if len(xx) else None}
            if name == "sill_inside.png":
                # Follow the lower diagonal joint between the two visible panel corners.
                # Use only its central half to avoid either end touching the image edge.
                h,w=mask.shape
                columns=np.arange(w//4,3*w//4)
                centre=h*(.30+.43*columns/(w-1))
                band=np.abs(np.arange(h)[:,None]-centre[None,:]) < .025*h
                rise=np.max(y[:,columns]-x[:,columns],axis=2)>16
                widths=(rise & band).sum(axis=0)
                stats[key]["sillLightLine"]={"thresholdRGBRise":16,"sampleColumns":len(columns),
                    "visibleColumns":int(np.count_nonzero(widths)),
                    "medianVerticalWidthPx":float(np.median(widths)),"p95VerticalWidthPx":float(np.percentile(widths,95))}
        if res=="1080":
            n=Path(name).stem
            pair([(a,"返修前 · "+names[n]),(b,"返修后 · "+names[n])],review/(n+".jpg"))
    for n,left,right in (("closed","closed-inside","closed-outside"),("sill","sill_inside","sill_outside"),("head","head_inside","head_outside")):
        pair([(photos["1080/"+v+".png"]["after"]["path"],names[v]+" · 返修后") for v in (left,right)],review/(n+".jpg"))
    write(review/"raster-difference.json",stats)

if __name__=="__main__":run()
