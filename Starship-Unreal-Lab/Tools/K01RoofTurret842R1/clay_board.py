"""Present the two assembled FBX views and the reverse-side support without the turntable."""
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
from K01Nozzle832 import review as photo


def main():
    photo.OUT = photo.EVIDENCE / 'K01RoofTurret842R1/review/clay'
    rows = [
        ('屋顶实拍机位 · 灰模', '01-inspection'),
        ('反侧 · 装配灰模', '02-reverse-cheek'),
        ('反侧 · 单独支臂', '03-reverse-arm-alone'),
    ]
    panels = [(caption, photo.picture(photo.OUT / (name + '.png'))) for caption, name in rows]
    assert photo.read(photo.OUT / 'sources.json')['meshes']['SM_K01Def_arm'] == photo.read(
        TOOLS / 'K01RoofTurret842R1/model/manifest.json')['parts']['SM_K01Def_arm']['sha256']
    photo.board('clay-views.jpg', panels, 450, 333, 3)


if __name__ == '__main__':
    main()
