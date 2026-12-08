"""Pair identical pixel windows from the original and installed detail-client shots."""
from pathlib import Path
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

out=Path(__file__).resolve().parents[3]/"Automation/Evidence/K01HelmIntegration"
before=out/"shipping/haven/1080"
detail_before=out/"craft-r7-before/shipping/haven/1080"
after=out/"craft-r7/shipping/haven/1080"
dest=out/"craft-r7/comparisons"
dest.mkdir(parents=True,exist_ok=True)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",23)
small=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)


def frame(base,name):
    im=Image.open(base/(name+"-clean.png")).convert("RGB")
    if im.size!=(1920,1080):
        raise ValueError((name,im.size))
    return im


def board(name,rows,width):
    height=54
    images=[]
    for title,shot,crop in rows:
        base=detail_before if shot in ("brow-detail","seat-binding") else before
        a,b=(frame(root,shot).crop(crop) for root in (base,after))
        scale=width/a.width
        size=(width,round(a.height*scale))
        images.append((title,a.resize(size,Image.Resampling.LANCZOS),b.resize(size,Image.Resampling.LANCZOS)))
        height+=size[1]+43
    sheet=Image.new("RGB",(width*2+24,height),(23,28,31))
    draw=ImageDraw.Draw(sheet)
    draw.text((10,8),"改前 · 已装船的驾驶舱",font=font,fill=(229,233,232))
    draw.text((width+16,8),"改后 · 隔离版实拍",font=font,fill=(229,233,232))
    y=48
    for title,a,b in images:
        draw.text((10,y),title,font=small,fill=(204,212,214))
        y+=32
        sheet.paste(a,(8,y)); sheet.paste(b,(width+16,y))
        y+=a.height+11
    sheet.save(dest/(name+".jpg"),quality=95,subsampling=0)


board("glare-and-foot",[("驾驶座前上方 · 主屏遮光罩与风挡下沿","brow-detail",(30,260,1700,705)),
                        ("风挡右下角 · 除雾口、板缝与斜撑脚座","demist-service",(85,220,1830,728))],830)
board("hands-and-seat",[("左手 · 推力导槽和掌根支承","pilot-workspace",(28,624,300,968)),
                       ("右手 · 选择器和导唇","over-shoulder",(1585,818,1915,1080)),
                       ("站在椅后 · 肩带绕回侧面锚座","seat-binding",(1060,441,1730,1080))],500)
board("seated",[("启明港 · 同一驾驶座、同一焦距，四块仪表实时显示","pilot-workspace",(0,0,1920,1080))],850)
board("walk-in",[("从舱内走到座椅后方","walk-in",(0,0,1920,1080))],850)
notes={}
for key,root in (("before",detail_before),("after",after)):
    im=np.asarray(frame(root,"brow-detail"),dtype=float)
    roi=im[438:568,790:990]
    Y=roi@[.2126,.7152,.0722]
    notes[key]={"p99":round(float(np.percentile(Y,99)),2),"median":round(float(np.median(Y)),2),
                "pixelsAbove180":int((Y>180).sum())}
(dest/"highlight.json").write_text(json.dumps({"rectXYXY":[790,438,990,568],"luminanceEncoded0to255":notes},indent=2))
