"""The two source frames and the exact same crops, without contrast enhancement."""
from pathlib import Path
import hashlib,json
import numpy as np
from PIL import Image,ImageDraw,ImageFont

e=Path(__file__).resolve().parents[2]/"Automation/Evidence"
out=e/"K01HullSkin950/review"
out.mkdir(parents=True,exist_ok=True)
pics=[];cams=[];contrast={}
for rev in (949,950):
    root=e/f"K01HullSkin{rev}"
    key=Path(json.loads((root/"selected-assets.json").read_bytes())["directory"]).name
    directory=root/"shipping"/key/"1080"
    records=json.loads((directory/"captures.json").read_bytes())
    frame=directory/"haven-glass.png"
    assert hashlib.sha256(frame.read_bytes()).hexdigest()==records["images"][frame.name]
    cam=next(s for s in records["samples"] if s["file"]==frame.name)
    cams.append([cam[k] for k in ("camera","rotation","fov","exposure","vpWidth","vpHeight")])
    pic=Image.open(frame).convert("RGB")
    pics.append(pic)
    gray=np.asarray(pic,dtype=float).mean(axis=2)
    # The diagonal press crosses these rows before it reaches the frame.
    dip=[]
    for y in range(485,492):
        x=round(986-(y-485)*.96)
        left,right=gray[y,x-4:x-2].mean(),gray[y,x+3:x+5].mean()
        dip.append(max(0.,min(left,right)-gray[y,x-1:x+2].min()))
    contrast[str(rev)]=dict(medianDarkDip=round(float(np.median(dip)),2),peakDarkDip=round(float(max(dip)),2))
assert cams[0]==cams[1]
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
for filename,rect,factor in [("corner.png",(952,466,1029,516),5),("boarding.png",(815,425,1323,627),1)]:
    width,height=(rect[2]-rect[0])*factor,(rect[3]-rect[1])*factor
    board=Image.new("RGB",(width*2+6,height+36),(24,29,30))
    draw=ImageDraw.Draw(board)
    for i,pic in enumerate(pics):
        x=(width+6)*i
        draw.text((x+8,5),("改前  MAIN949","改后  MAIN950")[i],font=font,fill="white")
        board.paste(pic.crop(rect).resize((width,height),Image.Resampling.LANCZOS),(x,36))
    board.save(out/filename)
(out/"review.json").write_text(json.dumps(dict(camera=cams[0],diagonal=contrast),indent=2))
print(contrast)
