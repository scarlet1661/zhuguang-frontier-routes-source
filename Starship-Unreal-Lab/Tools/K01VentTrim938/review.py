"""Registered native before/after and a separate grey model plate."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
import numpy as np
here=Path(__file__).resolve().parent;ev=here.parents[1]/'Automation/Evidence'
out=ev/here.name;previous=ev/'K01VentService937';review=out/'review'
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
def load(p):return Image.open(p).convert('RGB')
rect=(570,505,1236,1010)
sheet=Image.new('RGB',(1332,551),(29,34,36));draw=ImageDraw.Draw(sheet)
for i,(label,root) in enumerate([('MAIN937 · 改前',previous),('MAIN938 · 三件固定附件',out)]):
    a=load(root/'shipping/1080/walk-149.png');assert a.size==(1920,1080)
    sheet.paste(a.crop(rect),(i*666,46));draw.text((i*666+13,8),label,font=font,fill=(236,235,228))
sheet.save(review/'before-after.png')
sheet=Image.new('RGB',(1050,508),(32,35,38));draw=ImageDraw.Draw(sheet)
for col,(label,title) in enumerate([('CoolingBlock','散热片组'),('TerminalBank','三路接线排'),('CappedPort','带系索的检测口盖')]):
    draw.text((col*350+12,5),title,font=font,fill=(236,235,228))
    for row,view in enumerate(['front','reverse']):sheet.paste(load(review/(label+'-'+view+'.png')),(col*350,39+row*224))
sheet.save(review/'grey-two-angles.png')
def read(p):return json.loads(p.read_bytes())
pics={}
for h in (720,1080):
    game=read(out/f'shipping/{h}/capture_summary.json')
    assert game['binarySha256']==read(previous/'playable.json')['binarySha256']==read(out/'playable.json')['binarySha256']
    assert game['bundleManifestSha256']==read(out/'playable.json')['bundleSha256']
    a=load(previous/f'shipping/{h}/walk-149.png');b=load(out/f'shipping/{h}/walk-149.png')
    diff=np.max(abs(np.array(a,dtype=int)-np.array(b,dtype=int)),axis=2)
    pics[str(h)]=int((diff>12).sum())
    assert pics[str(h)]>100
print('changed pixels at open hatch >12/255',pics)

