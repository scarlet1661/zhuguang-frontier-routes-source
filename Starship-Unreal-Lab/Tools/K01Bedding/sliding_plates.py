"""Mount photographs from the same bedside camera and the three model views."""
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from sliding_stage import OUT, BASE, game

def plate(items,target,w,h):
    sheet=Image.new("RGB",(len(items)*w,h+42),(26,31,34))
    draw=ImageDraw.Draw(sheet);font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
    for i,(p,title) in enumerate(items):
        with Image.open(p) as src:
            shot=src.convert("RGB");shot.thumbnail((w,h),Image.Resampling.LANCZOS)
            sheet.paste(shot,(i*w+(w-shot.width)//2,(h-shot.height)//2))
        draw.text((i*w+10,h+7),title,fill="white",font=font)
    sheet.save(target,quality=94,subsampling=0)

if __name__=="__main__":
    dest=OUT/"review";dest.mkdir(exist_ok=True)
    folder=OUT/"shipping/1080";prev=OUT.parent/"baseline/1080/bunk.png"
    plate([(prev,"原床柜 · 床边"),(folder/"closed.png","E 版 · 同机位关门")],dest/"closed.jpg",800,450)
    plate([(folder/"left-open.png","左柜打开 · 收纳袋"),(folder/"right-open.png","右柜打开 · 内侧滑轨")],dest/"open.jpg",800,450)
    plate([(BASE/"shipping/720/aisle-toward-bunk.png","原床柜 · 通道"),(OUT/"shipping/720/aisle.png","E 版 · 同机位")],dest/"aisle.jpg",800,450)
    plate([(OUT/"clay"/(n+".png"),t) for n,t in (("closed","灰模 · 关门"),("open","灰模 · 前扇滑开"),("track","斜视 · 滑轨和扣手"))],dest/"clay.jpg",550,290)
    out={str(p.relative_to(OUT)):game.digest(p) for p in sorted(dest.glob("*.jpg"))}
    game.write(OUT/"sample-receipt.json",dict(isolated=True,desktopInstalled=False,geometry=game.read(OUT/"geometry.json")["sweep"],copies=out,
               actual720=game.digest(OUT/"shipping/720/captures.json"),actual1080=game.digest(folder/"captures.json"),
               drive="isolated observer drives both door/pull assemblies; no player inventory or save binding"))
