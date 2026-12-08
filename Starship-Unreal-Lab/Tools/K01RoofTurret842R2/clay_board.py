"""Assemble the final R2 clay views and verify the photographed model identity."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Nozzle832 import review as photo

photo.OUT = photo.EVIDENCE / 'K01RoofTurret842R2/review/clay'
rows = [
    ('屋顶实拍机位 · 灰模', '01-inspection'),
    ('反侧 · 装配灰模', '02-reverse-cheek'),
    ('反侧 · 单独支臂', '03-reverse-arm-alone'),
]
assert photo.read(photo.OUT / 'sources.json')['meshes']['SM_K01Def_arm'] == photo.read(
    HERE / 'model/manifest.json')['parts']['SM_K01Def_arm']['sha256']
photo.board('clay-views.jpg', [(caption, photo.picture(photo.OUT / (name + '.png'))) for caption, name in rows], 450, 333, 3)
