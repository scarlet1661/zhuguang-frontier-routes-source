"""Read both Shipping camera receipts before cropping the base for review."""
from pathlib import Path
import json
import sys
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01RoofTurret842R1 import review as cameras

p = cameras.photo
case = p.EVIDENCE/HERE.name
prior = p.EVIDENCE/'K01RoofTurret842R3'
selection = p.read(case/'selected-assets.json')
new = case/'shipping'/Path(selection['directory']).name/'1080'
old = prior/'shipping'/Path(selection['previous']).name/'1080'
first, cam, old_file = p.shipping(old, 'roof-service.png')
last, cam2, new_file = p.shipping(new, 'roof-service.png')
assert cam == cam2 and first.size == last.size == (1920,1080)
p.OUT = case/'review'
p.OUT.mkdir(parents=True, exist_ok=True)
both = [('上一版 · 实拍', first.crop(cameras.ROOF)), ('本版 · 实拍', last.crop(cameras.ROOF))]
p.board('roof-pair.jpg', both, 650, 480, 2)
detail = (118,261,414,416)
concept = p.picture(cameras.CONCEPT).resize((650,480),Image.Resampling.LANCZOS)
p.board('plinth-three.jpg', [(label, im.crop(detail)) for label,im in
        [('选定概念', concept), *both]], 450,236,3)
p.board('clay.jpg', [(label,p.picture(p.OUT/'clay'/(name+'.png'))) for label,name in
        [('装配灰模','assembly'), ('同侧 · 单独底座','cover'), ('反侧 · 单独底座','reverse')]],430,312,3)
doc = p.read(case/'playable.json')
assert Path(doc['launcher']).is_file() and Path(selection['directory']).name in doc['launcher']
receipt = dict(before=old_file, after=new_file, camera=cam, roofCrop=cameras.ROOF,
               detailCropInRoof=detail, changedMeshes=selection['meshes'], launcher=doc['launcher'])
(p.OUT/'comparison.json').write_text(json.dumps(receipt,indent=2), encoding='utf8')
