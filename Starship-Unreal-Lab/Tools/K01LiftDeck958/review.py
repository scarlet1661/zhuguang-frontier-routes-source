"""Show the native previous and current crops; retain the full camera frame next to them."""
import json
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw

ev=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01LiftDeck958"
selection=json.loads((ev/"review-capture.json").read_bytes())
out=ev/"review"
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
def pair(paths,labels,name,box=None):
    ims=[Image.open(p).convert("RGB") for p in paths]
    if box:ims=[i.crop(box) for i in ims]
    w,h=ims[0].size
    sheet=Image.new("RGB",(2*w+24,h+43),"#171e20")
    draw=ImageDraw.Draw(sheet)
    for k,(frame,label) in enumerate(zip(ims,labels,strict=True)):
        x=8+(w+8)*k
        draw.text((x,4),label,font=font,fill="#eeeae0")
        sheet.paste(frame,(x,35))
    sheet.save(out/name,quality=97,subsampling=0)
paths=[Path(selection[k]) for k in ("baseline","folder")]
pair([p/"raising.png" for p in paths],["改前 · MAIN957","改后 · MAIN958"],"raising-pair.jpg",(119,326,537,488))
pair([out/"grey-top.png",out/"grey-underside.png"],["斜上 · 承载面与进货口","斜下 · 整块板底与侧壁"],"grey-pair.jpg")
