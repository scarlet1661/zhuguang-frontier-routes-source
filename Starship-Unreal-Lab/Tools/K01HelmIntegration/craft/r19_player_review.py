"""Pair the original player photographs with final captures and measure the same painted lands."""
from argparse import ArgumentParser
from collections import defaultdict
import hashlib
import json
from pathlib import Path

from PIL import Image,ImageDraw,ImageFont
import numpy as np

ev=Path(__file__).resolve().parents[3]/"Automation/Evidence/K01HelmIntegration"
parser=ArgumentParser()
parser.add_argument("final",type=Path)
parser.add_argument("--partial", action="store_true", help="Only include camera frames actually recaptured in this package")
args=parser.parse_args()
final=args.final.resolve()
regular=ev/"craft-r18/r17/haven/1080"
roof=ev/"craft-r18/r17-hatch-full/haven/1080"
out=final.parents[2]/"player-review";out.mkdir(parents=True,exist_ok=True)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",25)
small=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
def load(p):return json.loads(p.read_bytes())
def shot(path,stem):
    im=path/(stem+".png")
    manifest=load(path/"installation.json")
    if hashlib.sha256(im.read_bytes()).hexdigest()!=manifest["views"][im.name]:
        raise ValueError("Image does not match installation record")
    check=load(path/"phase-108.json")
    if not (check["passed"] and check["actualPackagedClient"] and not check["personalSaveAccessed"]):
        raise ValueError("Not an accepted player-view capture")
    run=next(s for s in check["presentationMetrics"]["samples"] if s["view"]==stem)
    return Image.open(im).convert("RGB"),[run[k] for k in ("eye","rotation","fov")]

def pairs(file,records,baseline=None,labels=("改前 · 原桌面版","改后 · 本轮完成版")):
    width=900
    panels=[]
    for shot_name,title,crop in records:
        if args.partial and not (final/(shot_name+".png")).is_file():continue
        source=baseline or (roof if shot_name=="roof-hatch-clean" else regular)
        a,c1=shot(source,shot_name);b,c2=shot(final,shot_name)
        if c1!=c2 or a.size!=b.size:raise ValueError(("Camera mismatch",shot_name,c1,c2))
        if crop:a,b=a.crop(crop),b.crop(crop)
        size=(width,round(width*a.height/a.width))
        panels.append((title,a.resize(size,Image.Resampling.LANCZOS),b.resize(size,Image.Resampling.LANCZOS)))
    if not panels:return
    canvas=Image.new("RGB",(2*width+24,54+sum(a.height+39 for _,a,_ in panels)),(23,28,31))
    draw=ImageDraw.Draw(canvas)
    for i,label in enumerate(labels):
        draw.text((8+i*(width+8),6),label,font=font,fill="#eff2f0")
    y=49
    for label,a,b in panels:
        draw.text((8,y),label,font=small,fill="#b9c7c4");y+=32
        canvas.paste(a,(8,y));canvas.paste(b,(16+width,y));y+=a.height+7
    canvas.save(out/file,quality=93,subsampling=0)

pairs("驾驶位与右台.jpg",[
    ("pilot-workspace-clean","驾驶座原眼点",None),
    ("starboard-hand-clean","右侧工作台与腕托",None)])
pairs("窗柱与顶盖.jpg",[
    ("starboard-screen-pillar","右副屏后侧、窗柱与舱壁的接头",None),
    ("roof-hatch-clean","进舱回身抬头看完整顶盖",None)])
pairs("座椅与脚舱.jpg",[
    ("seat-back-clean","从驾驶台回望座椅与入口",(300,200,1660,1035)),
    ("heels-clean","脚跟托、踏板和下横梁",None)])
if final.parents[2].name in ("craft-r20","craft-r21","craft-r22"):
    previous=ev/"craft-r19/shipping/haven/1080"
    captions=("上一次实拍","本次实拍 · 同机位、同曝光")
    pairs("窗柱与航单近看.jpg",[
        ("starboard-screen-pillar","右窗柱脚、工作台后侧及风箱检修口",(680,210,1780,940)),
        ("starboard-hand-clean","从右台操作位看弹簧夹内的航单",(870,370,1320,670))],previous,captions)
    pairs("风口下方.jpg",[("starboard-gaspers","风口下方的检修盖和两端工具锁",None)],
          ev/"craft-r20/reference-r19/haven/1080",captions)
if final.parents[2].name == "craft-r22":
    pairs("脚边凹口与板厚.jpg",[
        ("starboard-screen-pillar","右侧台下方 · 同一张玩家视角原片局部",(220,810,735,1080))],
        ev/"craft-r21/shipping/haven/1080",("上一版实拍","本次实拍 · 同机位、同曝光"))
rows=load(ev/"craft-r19/inspection/console-optical-samples.json")
stats=defaultdict(list)
for cam in {r[0] for r in rows}:
    if args.partial and not (final/(cam+".png")).is_file():continue
    a,ca=shot(regular,cam);b,cb=shot(final,cam)
    if ca!=cb:raise ValueError(cam)
    a,b=np.asarray(a),np.asarray(b)
    for c,x,y,depth,obj,mat in rows:
        if c==cam and obj.startswith("Console | uninterrupted top skin outside service recess"):
            stats[cam].append([float(np.dot(im[y,x],[.2126,.7152,.0722])) for im in (a,b)])
summary={k:dict(samples=len(v),medianDisplayLuma255=np.round(np.median(v,axis=0),2).tolist())
         for k,v in stats.items()}
(out/"same-pixel-worktops.json").write_text(json.dumps(summary,indent=2),encoding="utf8")
print(summary)
