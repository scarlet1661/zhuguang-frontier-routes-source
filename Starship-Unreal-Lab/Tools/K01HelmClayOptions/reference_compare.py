"""Match the optical opening scale in the author's repository screenshot and the model."""
from pathlib import Path
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

root=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01HelmClayOptions"
out=root/"reference-bank/r1"
meta=json.loads((out/"framing.json").read_bytes())
original=Image.open(root/"imagegen/HALCYON-VII-cockpit-reference-crop.png").convert("RGB")
front=Image.open(out/"front.png").convert("RGB")
left,right,top,bottom=meta["frontGlass"]
factor=272/(right[0]-left[0])
cx=(right[0]+left[0])/2
cy=(top[1]+bottom[1])/2
# Framing only: same isotropic magnification along both axes. No perspective warp.
box=(cx-600/factor,cy-151.5/factor,cx+600/factor,cy+(272-151.5)/factor)
assert 0<=box[0]<box[2]<=front.width and 0<=box[1]<box[3]<=front.height,box
crop=front.resize(original.size,Image.Resampling.LANCZOS,box=box)
crop.save(out/"matched-front.png")
board=Image.new("RGB",(2412,320),(30,34,35))
d=ImageDraw.Draw(board)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",25)
for x,title,img in [(0,"作者仓库游戏截图 · 局部",original),(1212,"红隼 · 代码灰模 / 熄屏",crop)]:
    d.text((x+14,6),title,font=font,fill=(235,237,234))
    board.paste(img,(x,46))
board.save(out/"reference-vs-model.jpg",quality=96,subsampling=0)
stock=np.asarray(Image.open(root/"stock-foreground.png").getchannel("A"))>127
candidate=np.asarray(Image.open(out/"aperture-mask.png").getchannel("A"))>127
limit=np.minimum(np.where(stock.any(axis=0),stock.argmax(axis=0),stock.shape[0]),574)
intrusion=int((candidate & (np.arange(stock.shape[0])[:,None]<limit)).sum())
report={"registration":{"referenceOpticalWidthPx":272,"uniformScale":factor,"sourceCrop":box},
        "loggedPilotCamera":{"size":[1440,810],"extraPixelsAboveOriginalAperture":intrusion},
        "glassSight":{name:{"primaryBlocked":len(view["blocked"]),
            "secondaryBlocked":[len(x["blocked"]) for x in view["wingGlass"].values()]}
            for name,view in meta["sight"].items()}}
(out/"review.json").write_text(json.dumps(report,indent=2))
print(report)
