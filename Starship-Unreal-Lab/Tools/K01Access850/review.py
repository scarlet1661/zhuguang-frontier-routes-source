import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate

case=plate.EVIDENCE/HERE.name
previous=plate.EVIDENCE/'K01Boarding849'
plate.OUT=case/'review'
a=plate.original(previous/'shipping/after-r2/1080/haven-glass.png')
b=plate.original(case/'shipping/after/1080/haven-glass.png')
r=plate.original(plate.REFERENCE).resize(a.size,Image.Resampling.LANCZOS)
for name,box in [('wind',(1270,456,1508,651)),('stair',(738,562,1076,779))]:
    v=[im.crop(box) for im in (r,a,b)]
    plate.board(name+'-compare.jpg',list(zip(['选定原图','MAIN849　改前实拍','MAIN850　改后实拍'],v)),
                (max(315,v[0].width),max(246,v[0].height)),3)
plate.board('grey.jpg',[(name,plate.original(plate.OUT/(f+'.png'))) for f,name in (
    ('stair-side','登船梯　·　装配灰模'),('stair-detail','登船梯　·　踏面与转轴'),
    ('wind-side','风挡　·　舷侧灰模'),('wind-fore','风挡　·　船首斜视'))],(432,248),2)
detail=case/'detail'
for file,title in [('stair-deployed','登船梯'),('windshield-close','风挡')]:
    items=[(title+label,plate.original(detail/v/(file+'.png'))) for v,label in [('before','　·　改前'),('after','　·　改后')]]
    # The unchanged close cameras frame each assembly at original exposure.
    plate.board(file+'-pair.jpg',items,(700,394),2)
plate.board('stair-travel.jpg',[(label,plate.original(detail/'after'/(f+'.png'))) for f,label in (
    ('stair-deployed','完全展开'),('stair-half','收至半程'),('stair-stowed','完全收回'))],(440,248),3)
def read(p):return json.loads(p.read_bytes())
eyes=[np.asarray(plate.original(detail/v/'pilot-eye.png'),dtype=np.int16) for v in ('before','after')]
h,w=eyes[0].shape[:2]
diff=np.abs(eyes[0]-eyes[1]).max(2)
forward=diff[int(.16*h):int(.60*h)]
model=read(HERE/'model/manifest.json')
native=Path(read(case/'selected-assets.json')['directory'])
shots=read(detail/'after/captures.json')
data=dict(parts=len(model['parts']),assetDirectory=str(native),reopened=list(read(native/'reopen.json')),
          cameraMatch=True,realStairPoses=[s['extension'] for s in shots['samples'][:4]],
          modeledInsideStockBoxes=len(model['movingEnvelope']),glassRays=read(HERE/'model/sightlines.json')['panes'],
          pilotForwardRegionChangedOver12=int((forward>12).sum()),pilotForwardRegionPixels=int(forward.size),
          wholeShip1080=read(case/'shipping/after/1080/captures.json')['images'],
          detail=shots['images'],installedOnDesktop=False)
lo=case/'shipping/after/720'
if (lo/'inputs.json').exists():
    assert read(lo/'inputs.json')==read(case/'shipping/after/1080/inputs.json')
    low=read(lo/'captures.json')
    old=read(previous/'shipping/after-r2/720/captures.json')
    for s,t in zip(old['samples'],low['samples'],strict=True):
        assert all(s[k]==t[k] for k in ('file','camera','rotation','fov','exposure','vpWidth','vpHeight'))
    data['wholeShip720']=low['images']
(plate.OUT/'acceptance.json').write_text(json.dumps(data,indent=2),encoding='utf8')
