from pathlib import Path
from hashlib import sha256
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont

ev=Path(__file__).resolve().parents[2]/'Automation/Evidence'
root=ev/'K01LouvreSeat990';out=root/'review';out.mkdir(exist_ok=True)
sel=Path(json.loads((root/'selected-assets.json').read_bytes())['directory'])
before=ev/'K01GrilleSeat988/study-zone06/shoulder-camera'
after=root/'shipping'/sel.name
def read(p):return json.loads(p.read_bytes())
def png(folder):
    assert read(folder/'phase-110.json')['actualPackagedClient']
    return Image.open(folder/'ground.png').convert('RGB')
photos=[png(before),png(after)]
diff=np.abs(np.asarray(photos[1],int)-np.asarray(photos[0],int)).max(2)
def block(box):
    x,y,r,b=box;v=diff[y:b,x:r]
    return dict(median=float(np.median(v)),changedOver12=int((v>12).sum()),pixels=v.size)
report=dict(camera=read(after/'capture_summary.json')['samples'][0]['camera'],baseline=str(before),after=str(after),
            baselineSha256=sha256((before/'ground.png').read_bytes()).hexdigest(),afterSha256=sha256((after/'ground.png').read_bytes()).hexdigest(),
            lowerSeat=block((689,612,1204,724)),pump=block((426,454,667,695)))
assert report['lowerSeat']['changedOver12']>2000
(out/'comparison.json').write_text(json.dumps(report,indent=2))
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',24)
def panel(items,path,width):
    scaled=[im.resize((width,round(width*im.height/im.width)),Image.Resampling.LANCZOS) for im,_ in items]
    img=Image.new('RGB',((width+8)*len(items)+8,scaled[0].height+52),(24,30,32));d=ImageDraw.Draw(img)
    for i,(im,(_,title)) in enumerate(zip(scaled,items)):
        x=8+(width+8)*i;d.text((x+4,3),title,font=font,fill='#f0e8dd');img.paste(im,(x,44))
    img.save(out/path,quality=95,subsampling=0)
titles=['改前 · 四段方脚','改后 · A 连续折板托座']
panel([(im.crop((360,359,1370,824)),t) for im,t in zip(photos,titles)],'boarding-seat-pair.jpg',970)
panel(list(zip(photos,titles)),'boarding-full-pair.jpg',960)
panel([(Image.open(out/(s+'.png')),t) for s,t in [('mounted','装船斜视'),('detail','四处叶根开口'),('underside','折边与底部支承')]],'grey-views.jpg',570)
print(report)
