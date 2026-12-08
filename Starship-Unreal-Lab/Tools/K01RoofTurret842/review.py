"""Present registered client frames at ship and component scale."""
from pathlib import Path
import sys

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
from K01Nozzle832 import review as photo

OUT = photo.EVIDENCE / 'K01RoofTurret842'
REFERENCE = photo.EVIDENCE / 'K01RoofTurret841Scope/shipping/after/1080'


def review(candidate):
    photo.OUT = OUT / 'review'
    photo.OUT.mkdir(exist_ok=True)
    shots = [
        ('roof-service.png', 'roof-close.jpg', (70, 260, 720, 740), 650, 480, 2),
        ('haven-glass.png', 'boarding-whole.jpg', (245, 295, 1650, 830), 1000, 381, 1),
        ('stern-whole.png', 'stern-whole.jpg', (265, 275, 1345, 930), 720, 437, 2),
    ]
    for name, board, crop, width, height, columns in shots:
        original, camera, _ = photo.shipping(REFERENCE, name)
        changed, repeat_camera, _ = photo.shipping(candidate, name)
        assert camera == repeat_camera and original.size == changed.size == (1920, 1080)
        panels = [('原炮台  ·  客户端实拍', original.crop(crop)),
                  ('C 偏置支臂  ·  隔离客户端实拍', changed.crop(crop))]
        photo.board(board, panels, width, height, columns)


def clay():
    photo.OUT = OUT / 'review'
    folder = photo.OUT / 'clay'
    native = photo.read(TOOLS / 'K01RoofTurret842/model/manifest.json')['parts']
    assert photo.read(folder / 'sources.json')['replacement'] == {
        name: row['sha256'] for name, row in native.items()}
    panels = [(label, photo.picture(folder / (name + '.png'))) for label, name in [
        ('宽臂侧  ·  装配灰模', '01-broad-arm'), ('反侧  ·  装配灰模', '02-reverse-cheek'),
        ('同角度  ·  支臂单件', '03-arm-alone')]]
    photo.board('clay-views.jpg', panels, 480, 320, 3)


if __name__ == '__main__':
    if sys.argv[1] == 'clay':
        clay()
    else:
        review(Path(sys.argv[1]).resolve(strict=True))
