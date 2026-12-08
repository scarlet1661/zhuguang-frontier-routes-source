"""Put the same untouched crop from both Shipping frames next to the exported-mesh review."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont

lab=Path(__file__).resolve().parents[2]
out=lab/"Automation/Evidence/K01Mast955"
rev=out/"review"
crop=json.loads((out/"crop.json").read_bytes())
dest=Path(json.loads((out/"selected-assets.json").read_bytes())["directory"])
after=out/"shipping"/dest.name/"1080/stair.png"
before=Path(crop["baseline"])
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",22)
small=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
bg=(23,30,33)
ink=(233,234,228)

def pic(p):return Image.open(p).convert("RGB")
def verified(path):
    return json.loads((path.parent/"capture_summary.json").read_bytes())
ref,cur=verified(before),verified(after)
for k in ("camera","rotation","fov","exposure","vpWidth","vpHeight","extension"):
    assert ref["samples"][0][k]==cur["samples"][0][k],k
assert Path(cur["mountDir"])==dest/"mounted"
l,t,r,b=crop["region"]
rect=(l-20,t-42,r+8,b+4)
a,b=pic(before).crop(rect),pic(after).crop(rect)
w,h=a.size
board=Image.new("RGB",(2*w+30,h+55),bg)
d=ImageDraw.Draw(board)
for i,(im,label) in enumerate([(a,"改前 · MAIN954"),(b,"改后 · MAIN955")]):
    pos=10+i*(w+10)
    d.text((pos,8),label,font=font,fill=ink)
    board.paste(im,(pos,45))
board.save(rev/"mast-pair.jpg",quality=95,subsampling=0)
whole=pic(rev/"grey-platform.png");fl=pic(rev/"grey-fork.png");sl=pic(rev/"grey-saddle.png")
board=Image.new("RGB",(999,552),bg)
d=ImageDraw.Draw(board)
d.text((10,6),"平台斜视 · 两侧桅架与折叠护栏",font=small,fill=ink)
board.paste(whole.resize((620,487),Image.Resampling.LANCZOS),(8,40))
for im,title,y in [(fl,"上端 · 叉耳与横销",3),(sl,"下端 · 托座与安装脚",275)]:
    d.text((643,y+4),title,font=small,fill=ink)
    board.paste(im.resize((345,239),Image.Resampling.LANCZOS),(643,y+32))
board.save(rev/"mast-grey.jpg",quality=94,subsampling=0)
print(rev)
