"""Show the same projected deck area at source resolution and compare both mesh faces."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
import numpy as np

lab=Path(__file__).resolve().parents[2]
out=lab/"Automation/Evidence/K01LiftDeck956"
prev=out.parent/"K01Mast955"
rev=out/"review"
rev.mkdir(exist_ok=True)
dest=Path(json.loads((out/"selected-assets.json").read_bytes())["directory"])
base=Path(json.loads((prev/"selected-assets.json").read_bytes())["directory"])
case=out/"shipping"/dest.name/"1080"
old=prev/"shipping"/base.name/"1080"
read=lambda p:json.loads(p.read_bytes())
a=read(old/"capture_summary.json")
b=read(case/"capture_summary.json")
for k in ("camera","rotation","exposure","fov","vpWidth","vpHeight","extension"):
    assert a["samples"][0][k]==b["samples"][0][k],k
o=np.array(a["localEye"]);f=np.array(a["localAim"])-o;f/=np.linalg.norm(f)
r=np.cross((0,0,1),f);r/=np.linalg.norm(r);u=np.cross(f,r)
def project(p):
    d=p-o
    scale=960/(np.tan(np.radians(a["fov"]/2))*(d@f))
    return (round(960+scale*(d@r)),round(540-scale*(d@u)))
poly=[project(np.array([x,y,-162.5])) for x,y in [(-95,562),(95,562),(95,726),(-95,726)]]
x,y=np.array(poly).T
region=(int(x.min()-53),int(y.min()-74),int(x.max()+65),int(y.max()+36))
ims=[Image.open(p/"stair.png").convert("RGB") for p in (old,case)]
mask=Image.new("L",ims[0].size);ImageDraw.Draw(mask).polygon(poly,fill=255)
delta=np.max(np.abs(np.asarray(ims[0],dtype=int)-np.asarray(ims[1],dtype=int)),axis=2)
values=delta[np.asarray(mask)>0]
stat=dict(sourceRect=region,projectedPixels=len(values),changedOver8=int((values>8).sum()),
          medianRGBChannelDelta=float(np.median(values)))
print(stat)
(rev/"image-check.json").write_text(json.dumps(stat,indent=2))

font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",22)
def pair(images,titles,name):
    w,h=images[0].size
    board=Image.new("RGB",(2*w+30,h+54),(23,30,33))
    d=ImageDraw.Draw(board)
    for j,(im,title) in enumerate(zip(images,titles)):
        px=10+j*(w+10)
        d.text((px,7),title,font=font,fill=(232,234,230))
        board.paste(im,(px,45))
    board.save(rev/name,quality=95,subsampling=0)
pair([im.crop(region) for im in ims],["改前 · MAIN955","改后 · MAIN956"],"deck-pair.jpg")
pair([Image.open(rev/("grey-"+n+".png")).convert("RGB") for n in ("top","underside")],
     ["承载面 · 防滑区与托座间的横梁","底面 · 周边折边与横向支承"],"deck-grey.jpg")
