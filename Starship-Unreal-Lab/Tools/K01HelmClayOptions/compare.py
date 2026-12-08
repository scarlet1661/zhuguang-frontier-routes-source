"""Register Blender design passes on the same dock view. Check the original glass aperture."""
from pathlib import Path
import hashlib
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/"Automation/Evidence/K01HelmClayOptions"
CAP=LAB/"Automation/Evidence/K01PilotSeatStudy/open-frame-b2/shipping/after/1080"
ref=CAP/"pilot-eye.png"
record=json.loads((CAP/"captures.json").read_bytes())
assert hashlib.sha256(ref.read_bytes()).hexdigest()==record["images"][ref.name]
versions={"stock":"现状","A":"A　双耳轴座","B":"B　环抱前围","C":"C　分层作业台"}
passes={key:Image.open(OUT/(key+"-foreground.png")).convert("RGBA") for key in versions}
w,h=passes["stock"].size
assert (w,h)==(1440,810)
plate=np.array(Image.open(ref).convert("L").resize((w,h),Image.Resampling.LANCZOS))

# Strip HUD from this neutral comparison. The original port, glass and mullions
# stay registered. Reconstruct only previously hidden pixels when a console is lower.
plate[16:99,:302]=plate[16:99,-302:][:,::-1]
for lo,hi,a,b in [(491,528,670,770),(399,410,715,726),(748,800,554,859)]:
    for row in range(lo,hi):
        plate[row,a:b]=np.linspace(float(plate[row,a-3:a].mean()),float(plate[row,b:b+3].mean()),b-a)
stock_mask=passes["stock"].getchannel("A")
template=plate.copy()
cols=np.arange(w)
for row in range(516,h):
    if row<574:
        # Continue the photographed window posts for the few newly exposed
        # rows above the fixed sill. The two post slopes are measured in the same frame.
        dis=row-515
        centre=template[515].copy()
        for start,stop,delta in [(0,425,int(round(.75*dis))),(1000,w,-int(round(.72*dis)))]:
            centre[start:stop]=np.interp(np.arange(start,stop)-delta,cols,template[515]).astype("uint8")
        gain=float(template[row,80:112].mean()-template[515,80:112].mean())
        fill=np.clip(centre.astype(float)+gain*.6,0,255)
    else:
        fill=np.interp(cols,[0,w-1],[np.mean(template[row,85:120]),np.mean(template[row,1340:1375])])
    plate[row]=fill
plate=Image.fromarray(plate).convert("RGBA")
finished={}
opening_row=np.minimum(np.where(np.asarray(stock_mask).max(axis=0)>127,
                                (np.asarray(stock_mask)>127).argmax(axis=0),h),574)
review={}
for k,fg in passes.items():
    silhouette=np.asarray(fg.getchannel("A"))>127
    lost=silhouette & (np.arange(h)[:,None]<opening_row)
    review[k]=int(lost.sum())
    assert not lost.any(), (k,review[k])
    finished[k]=Image.alpha_composite(plate,fg).convert("RGB")
    finished[k].save(OUT/(k+".jpg"),quality=96,subsampling=0)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",30)
for k in ("A","B","C"):
    board=Image.new("RGB",(2172,656),(30,33,35))
    draw=ImageDraw.Draw(board)
    for x,name in [(0,"stock"),(1092,k)]:
        draw.text((x+16,7),versions[name],font=font,fill=(235,235,230))
        board.paste(finished[name].resize((1080,608),Image.Resampling.LANCZOS),(x,48))
    board.save(OUT/(k+"-pair.jpg"),quality=95,subsampling=0)
details=Image.new("RGB",(1932,554),(30,33,35))
for i,(k,title) in enumerate(versions.items()):
    x,y=(i%2)*972,(i//2)*279
    ImageDraw.Draw(details).text((x+14,y+2),title,font=font,fill=(235,235,230))
    details.paste(finished[k].crop((0,464,1440,810)).resize((960,231),Image.Resampling.LANCZOS),(x,y+43))
details.save(OUT/"dash-details.jpg",quality=96,subsampling=0)
(OUT/"comparison.json").write_text(json.dumps(dict(camera=next(x for x in record["samples"] if x["file"]==ref.name),
    input=record["images"][ref.name],size=[w,h],additionalOpaquePixelsAboveStockAperture=review,
    description="Original dock photograph with unchanged view, neutralised and masked. Offline clay for stock and each concept. No client installation."),indent=2))
print(review)
