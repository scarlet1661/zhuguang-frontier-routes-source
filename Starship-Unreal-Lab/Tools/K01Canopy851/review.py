"""Matched camera crops of the original design, predecessor and the real shipping frames."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate

case=plate.EVIDENCE/HERE.name
old=plate.EVIDENCE/'K01Access850'
plate.OUT=case/'review'
box=(1200,435,1560,700)
def area(im):return im.crop(box).resize((540,398),Image.Resampling.LANCZOS)
a,b=[area(plate.original(p/'shipping'/version/'1080/haven-glass.png')) for p,version in [(old,'after'),(case,'after-final')]]
ref=area(plate.original(plate.REFERENCE).resize((1920,1080),Image.Resampling.LANCZOS))
plate.board('boarding.jpg',[('选定设计原图',ref),('MAIN850　登船侧实拍',a),('MAIN851　登船侧实拍',b)],(480,354),3)
# The same two rigid hull landmarks register the concept to both client crops.
r0,r1=111+95j,341+302j
c0,c1=117+92j,328+294j
scale=(c1-c0)/(r1-r0)
target=[scale*(p-r0)+c0 for p in (211+138j,216+182j,335+262j)]
marked=[]
for name,img in [('MAIN850',a),('MAIN851',b)]:
    img=img.copy()
    draw=ImageDraw.Draw(img)
    pts=[(round(p.real),round(p.imag)) for p in target]
    draw.line(pts,fill=(41,230,220),width=2)
    for x,y in pts: draw.ellipse((x-2,y-2,x+2,y+2),fill=(41,230,220))
    marked.append((name+'　青线为原图后边与下沿',img))
plate.board('overlay.jpg',marked,(540,398),2)
grey=[('隔离灰模　登船侧',plate.original(plate.OUT/'wind-side.png')),
      ('隔离灰模　斜前方',plate.original(plate.OUT/'wind-fore.png'))]
plate.board('grey.jpg',grey,(570,327),2)
for shot,title in [('windshield-close','斜前近景'),('pilot-eye','驾驶座')]:
    pair=[(name+'　'+title,plate.original(p/'detail'/v/(shot+'.png'))) for p,v,name in [(old,'after','MAIN850'),(case,'after-final','MAIN851')]]
    plate.board(shot+'.jpg',pair,(660,371),2)

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

selected=Path(plate.read(case/'selected-assets.json')['directory'])
native=plate.read(selected/'reopen.json')
release=plate.read(case/'playable.json')
assert plate.read(selected/'import.json')==native
assert release['bundleSha256']==digest(selected/'mounted/files.json') and not release['installedOnDesktop']
evidence={}
for name,group in [('haven-glass.png','shipping'),('windshield-close.png','detail'),('pilot-eye.png','detail')]:
    extra='1080' if group=='shipping' else ''
    parents=[p/group/v/extra for p,v in [(old,'after'),(case,'after-final')]]
    metrics=[plate.read(p/'captures.json') for p in parents]
    frames=[next(s for s in m['samples'] if s['file']==name) for m in metrics]
    for field in ('camera','rotation','fov','exposure','vpWidth','vpHeight'):
        assert frames[0][field]==frames[1][field]
    for p,m in zip(parents,metrics):
        assert digest(p/name)==m['images'][name]
    evidence[name]=dict(before=metrics[0]['images'][name],after=metrics[1]['images'][name],
                        camera=frames[1]['camera'],rotation=frames[1]['rotation'],size=[1920,1080])
formed=plate.read(case/'assets/c7302c26e136/reopen.json')
report=dict(isolated=True,bundle=release['bundleSha256'],nativeMeshes=len(formed|native),
            shots=evidence,geometry=plate.read(plate.OUT/'aperture.json'))
(plate.OUT/'review.json').write_text(json.dumps(report,indent=2),encoding='utf8')
