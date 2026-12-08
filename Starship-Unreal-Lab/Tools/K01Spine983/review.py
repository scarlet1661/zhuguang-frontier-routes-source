"""Pair actual Shipping frames and label the separately rendered model views."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Spine983.client import base, reference, out, art, game
from Workflow.shared_markdown import insert_before
dest=Path(game.read(out/"selected-assets.json")["directory"])
review=out/"review"
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",22)

def pair(path,left,right,labels,box=None,width=800):
    imgs=[]
    for file in (left,right):
        with Image.open(file) as sample: pic=sample.convert("RGB")
        if box:pic=pic.crop(box)
        imgs.append(pic.resize((width,round(width*pic.height/pic.width)),Image.Resampling.LANCZOS))
    board=Image.new("RGB",(2*width+6,40+imgs[0].height),(28,33,34))
    pen=ImageDraw.Draw(board)
    for i,(pic,label) in enumerate(zip(imgs,labels)):
        x=i*(width+6);board.paste(pic,(x,40));pen.text((x+11,3),label,font=font,fill=(240,239,232))
    board.save(path,quality=95,subsampling=0)

def main():
    roof_a=reference/"roof-service.png"
    roof_b=out/"shipping"/dest.name/"1080/roof-service.png"
    labels=["MAIN982  改前 · 机顶原机位","MAIN983  改后 · 同机位同曝光"]
    pair(review/"roof-pair.jpg",roof_a,roof_b,labels,(460,240,1480,633),900)
    pair(review/"grey-pair.jpg",review/"grey-oblique.png",review/"grey-detail.png",
         ["灰模 · 两盖和纵轨独立显示","灰模 · 反向近看折边和锁窝"],width=650)
    a=out/"landing"/base.name; b=out/"landing"/dest.name
    sa,sb=(game.read(d/"capture_summary.json") for d in (a,b))
    for field in ("binarySha256","seedSha256","localEye","localAim","fov","height"):assert sa[field]==sb[field]
    pa,pb=(s["samples"][0] for s in (sa,sb))
    for k in ("camera","rotation","exposure","fov","extension","vpHeight","vpWidth"):assert pa[k]==pb[k]
    pair(review/"landing-pair.jpg",a/"ground.png",b/"ground.png",
         ["MAIN982  改前 · 梯顶眼高","MAIN983  改后 · 梯顶眼高"],width=860)
    diff=np.abs(np.array(Image.open(roof_a).convert("RGB"),int)-np.array(Image.open(roof_b).convert("RGB"),int))
    face=game.read(out/"model/hatch-scope.json")
    game.write(review/"check.json",dict(roofPixelDiffAbove12=int((diff.max(axis=2)>12).sum()),landingView={k:pb[k] for k in ("camera","rotation","exposure","fov")},
              shipping1080=game.digest(roof_b),shipping720=game.digest(out/"shipping"/dest.name/"720/roof-service.png"),
              **face,playable=game.read(out/"playable.json")["launcher"]))
    insert_before(art.LAB.parent/"Starship-Interior/docs/并行开发.md","## MAIN982 ·",
        """## MAIN983 · 红隼机顶三段线槽盖与两侧米白盖板（隔离）

- 纵轨沿原包络做成三个齐平盖、两道 1.5 cm 搭接缝和三个沉入式工具锁。两侧原盖拉手之间各压出一处同材质浅加强面，顺平原折边的转角高光。沿用两侧原有拉手、喷口及天线避让。
- MAIN982 原机顶与当前 1080p 同曝光对照，另验 720p。梯顶用固定站位的眼高和相同视线拍摄两版。实拍、分离灰模及碰撞范围见 Automation/Evidence/K01Spine983/review，隔离入口在同级 playable.json。""".replace("碰撞范围","改动范围"),identity="## MAIN983 ·")
if __name__=="__main__":main()
