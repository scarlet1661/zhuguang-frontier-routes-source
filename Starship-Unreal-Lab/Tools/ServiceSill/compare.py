"""Compare the real port-aisle captures at identical poses; keep crops at exact pixel scale."""
from pathlib import Path
from hashlib import sha256
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
lab=Path(__file__).resolve().parents[2]
out=lab/'Automation/Evidence/ServiceSill'
base=out.parent/'Circuit16/normal'
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
report={}
for height in (720,1080):
    ref=base/'shipping'/str(height)
    cur=out/'shipping'/str(height)
    files=[p/'aisle.png' for p in (ref,cur)]
    shots=[Image.open(p).convert('RGB') for p in files]
    rect=tuple(round(n*height/720) for n in (486,546,780,614))
    crops=[s.crop(rect) for s in shots]
    w,h=crops[0].size
    board=Image.new('RGB',(2*w+30,h+54),(26,32,35))
    draw=ImageDraw.Draw(board)
    for i,(im,title) in enumerate(zip(crops,('MAIN727 现装','隔离候选'))):
        x=8+i*(w+14)
        draw.text((x,5),title,font=font,fill='white')
        board.paste(im,(x,35))
    board.save(out/f'sill-pair-{height}.png')
    a,b=[np.asarray(s,dtype=np.int16) for s in shots]
    delta=np.abs(a-b).max(axis=2)
    x1,y1,x2,y2=rect
    roi=delta[y1:y2,x1:x2]
    safety=json.loads((cur/'client-safety.json').read_bytes())
    assert safety['windows']==safety['endpoints']==safety['exitCode']==0
    report[str(height)]=dict(source=str(files[0]),candidate=str(files[1]),frameSHA256=[sha256(p.read_bytes()).hexdigest() for p in files],
        rect=rect,changedOver12=int((roi>12).sum()),maxDifference=int(roi.max()),safety=safety)
(out/'comparison.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
