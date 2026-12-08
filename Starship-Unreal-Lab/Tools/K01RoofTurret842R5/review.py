from pathlib import Path
import json
import sys
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01RoofTurret842R1 import review as cameras

p=cameras.photo
case=p.EVIDENCE/HERE.name
selected=p.read(case/'selected-assets.json')
old_dir=p.EVIDENCE/'K01RoofTurret842R4/shipping'/Path(selected['previous']).name/'1080'
new_dir=case/'shipping'/Path(selected['directory']).name/'1080'
old,cam,a=p.shipping(old_dir,'roof-service.png')
new,cam2,b=p.shipping(new_dir,'roof-service.png')
assert cam==cam2 and old.size==new.size==(1920,1080)
p.OUT=case/'review'
panels=[('上一版 · 实拍',old.crop(cameras.ROOF)),('本版 · 实拍',new.crop(cameras.ROOF))]
p.board('roof-pair.jpg',panels,650,480,2)
reference=p.picture(cameras.CONCEPT).resize((650,480),Image.Resampling.LANCZOS)
area=(123,167,309,367)
p.board('arm-detail.jpg',[(t,img.crop(area)) for t,img in [('选定概念',reference),*panels]],305,328,3)
p.board('clay.jpg',[(t,p.picture(p.OUT/'clay'/(key+'.png'))) for t,key in
        [('装配 · 灰模','mounted'),('同侧 · 取下外罩','arm'),('反侧 · 灰模','reverse')]],440,318,3)
playable=p.read(case/'playable.json')
assert Path(playable['launcher']).is_file() and Path(selected['directory']).name in playable['launcher']
(p.OUT/'comparison.json').write_text(json.dumps(dict(before=a,after=b,camera=cam,
    nearCrop=area,sourceCrop=cameras.ROOF,meshes=selected['meshes'],launcher=playable['launcher']),
    indent=2),encoding='utf8')
