"""Match ordinary-client frames, retain both full frames and player-scale detail crops."""
import json,hashlib,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
out=Path(__file__).resolve().parents[2]/'Automation/Evidence/ServiceSillR2'
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
def load(p):return json.loads(p.read_bytes())
folders=[out/'before',out/'after']
titles=['第一版','第二版']
if '--edge-r3' in sys.argv:
    old=out/'after'
    out=out.parent/'ServiceSillR3'
    folders=[old,out/'after']
    titles=['第二版','第三版 · 嵌条收边']
records=[load(f/'captures.json') for f in folders]
assert records[0]['samples']==records[1]['samples'] and records[0]['clientSha256']==records[1]['clientSha256']
for f in folders:
    s=load(f/'client-safety.json')
    assert s['exitCode']==s['windows']==s['endpoints']==0
review={}
for name in ('aisle','service'):
    pics=[];hashes=[]
    for i,f in enumerate(folders):
        path=f/(name+'.png');sha=hashlib.sha256(path.read_bytes()).hexdigest();hashes.append(sha)
        assert sha==records[i]['images'][path.name]
        image=Image.open(path).convert('RGB');assert image.size==(1280,720)
        pics.append(image)
    delta=np.abs(np.asarray(pics[0],dtype='int16')-np.asarray(pics[1],dtype='int16')).max(axis=2)
    if name=='aisle': rect=(472,541,794,617)
    else:
        ys,xs=np.where(delta[90:605,65:1215]>16)
        assert len(xs)>200
        rect=(max(0,int(np.quantile(xs,.001))+65-32),max(0,int(np.quantile(ys,.001))+90-36),min(1280,int(np.quantile(xs,.999))+65+32),min(720,int(np.quantile(ys,.999))+90+36))
    crops=[p.crop(rect) for p in pics];w,h=crops[0].size
    board=Image.new('RGB',(2*w+26,h+48),(26,32,36));draw=ImageDraw.Draw(board)
    for i,p in enumerate(crops):
        left=8+i*(w+10)
        draw.text((left,3),titles[i],font=font,fill='white');board.paste(p,(left,36))
    board.save(out/(name+'-pair.png'))
    x,y,X,Y=rect;review[name]={'frameSHA256':hashes,'crop':rect,'pixelsOver12InCrop':int((delta[y:Y,x:X]>12).sum()),'pose':next(s for s in records[0]['samples'] if s['file']==name+'.png')}
(out/'review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2),'utf8')
