"""Pair the furnished K-01 wall and the folded shelf from their Shipping capture receipts."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont
from berth_postcard_review import read_view, STUDY, FONT

OUT = STUDY / "berth-shelf-fold-a"
BASE = STUDY / "berth-postcard-c/shipping"
VIEW = "aisle.png"


def sheet(images, labels, path):
    width, height = images[0].size
    out = Image.new("RGB",(width+24,2*(height+41)+12),"#182125")
    draw=ImageDraw.Draw(out)
    font=ImageFont.truetype(FONT,20)
    for index,(image,label) in enumerate(zip(images,labels,strict=True)):
        y=7+index*(height+41)
        draw.text((12,y),label,font=font,fill="#f4f5f2")
        out.paste(image,(12,y+30))
    out.save(path,quality=95,subsampling=0)


def review():
    target=OUT/"review"
    target.mkdir(exist_ok=True)
    info={}
    for height in (720,1080):
        for file in (VIEW,"pillow-lamp.png"):
            old,a=read_view(BASE/str(height),file,height)
            new,b=read_view(OUT/"shipping-r2"/str(height),file,height)
            assert a["camera"]==b["camera"] and a["client"]==b["client"] and a["sha256"]!=b["sha256"]
            info[f"{height}/{file}"]={"before":a,"after":b}
            if file==VIEW and height==1080:
                box=(368,67,1274,554)
                sheet([im.crop(box) for im in (old,new)],["原版 · 独立书架和悬臂屏","A 版 · 明信片下沿、书架和日志屏"],
                      target/"wall-before-after.jpg")
            elif file=="pillow-lamp.png" and height==720:
                sheet([im.resize((768,432),Image.Resampling.LANCZOS) for im in (old,new)],
                      ["原版 · 枕边视角","A 版 · 同一枕边视角"],target/"pillow-before-after.jpg")
    (target/"matched.json").write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding="utf8")


if __name__=="__main__":
    review()
