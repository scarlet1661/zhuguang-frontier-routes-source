"""Make unretouched Shipping pairs and a separate three-angle FBX clay plate."""
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image


HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from K01Nozzle832 import review as photo

LAB = HERE.parents[1]
EV = LAB / 'Automation/Evidence/TL26HelmSeatB7'
OUT = EV / 'review'
SHIP = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1'
PKG = SHIP / 'candidate-b7-helm-seat-shell'
PART = 'SM_TL26_HelmSeat'
WALK = 'r2-helm-walk-in.png'
photo.OUT = OUT


def grey():
    source = photo.read(OUT / 'clay-source.json')
    assert photo.sha(Path(source['source'])) == source['sha256'] and source['triangles'] == 1598
    panels = []
    for direction, label in [('front', '前斜'), ('rear', '背斜'), ('side', '侧面')]:
        path = OUT / f'clay-{direction}.png'
        assert photo.sha(path) == source['images'][direction]
        panels.append((f'{label}  ·  FBX 灰模', photo.picture(path)))
    photo.board('grey.jpg', panels, 400, 447, 3)


def capture(state):
    folder = EV / 'shipping' / state / '720'
    receipt = photo.read(folder / 'capture.json')
    run = photo.read(folder / 'tl26-run.json')
    assert receipt['ordinaryShipping'] and receipt['engineRun'] == photo.sha(folder / 'tl26-run.json')
    assert receipt['inputs']['plan'] == photo.sha(EV / state / 'inspection-plan.json')
    images = {}
    for row in run['images']:
        name = row['file']
        assert photo.sha(folder / name) == receipt['images'][name]['sha256']
        picture = photo.picture(folder / name)
        assert picture.size == (1280, 720)
        images[name] = (picture, {k: row[k] for k in ('eye', 'measuredEye', 'target', 'hfov', 'forward')})
    return receipt, run, images


def seat_pixels(shot, picture):
    # Use the author's polygon IDs only to locate candidate features. Sample light from Shipping.
    sys.path.insert(0, str(PKG / 'source'))
    from b2_kit import Pieces
    from w1_view import Cam, raster
    scene = Pieces(PKG / 'data/pieces.npz')
    transforms = {name: np.asarray(values).reshape(3, 4) for name, values in shot['transforms'].items()}
    triangles, owners = scene.tris(scene.part != 'SM_TL26_Glass', transforms)
    camera = Cam(shot['eye'], shot['target'], shot['hfov'], 1280, 720)
    ids, _ = raster(camera, triangles, owners)
    seat = (ids >= 0) & (scene.part[ids] == PART)
    reference = photo.read(PKG / 'data/walkin-figures.json')['thisSeat']
    assert seat.sum() == reference['seatPixels']
    rgb = np.asarray(picture)
    y = np.asarray(picture.convert('L'))
    values = {}
    for name, expected in reference['byPiece'].items():
        area = seat & (scene.piece[ids] == name)
        assert int(area.sum()) == expected
        rows, cols = np.where(area)
        values[name] = dict(roi=[int(cols.min()), int(rows.min()), int(cols.max()+1), int(rows.max()+1)],
                            projectedPixels=expected, shippingMedianRGB=np.median(rgb[area], axis=0).tolist(),
                            shippingLumaP10P50P90=np.percentile(y[area], [10, 50, 90]).round(1).tolist())
    return values


def shipping():
    a, old, old_imgs = capture('before')
    b, new, new_imgs = capture('after')
    assert all(a['inputs'][k] == b['inputs'][k] for k in ('fixture','binary'))
    assert old['inspectionLightScale'] == new['inspectionLightScale'] == .065
    assert old_imgs.keys() == new_imgs.keys()
    cameras = {}
    for name in old_imgs:
        assert old_imgs[name][1] == new_imgs[name][1], name
        cameras[name] = dict(camera=new_imgs[name][1], before=a['images'][name]['sha256'],
                             after=b['images'][name]['sha256'])
    for run, count in ((old, 80), (new, 1598)):
        seat = next(row for row in run['meshes'] if row['id'] == PART)
        assert seat['triangles'] == count and seat['material'] == 'MI_TL26_Surface'
    current = photo.read(EV/'after/inspection-plan.json')
    shot = next(s for s in current['shots'] if s['name'] == WALK[:-4])
    old_img = old_imgs[WALK][0]
    new_img = new_imgs[WALK][0]
    panels = [('改前  ·  B6-R1 普通客户端', old_img), ('改后  ·  B7 普通客户端', new_img)]
    photo.board('walk-in.jpg', panels, 960, 540, 1)
    features = seat_pixels(shot, new_img)
    rois = [row['roi'] for row in features.values()]
    box = (max(0, min(r[0] for r in rois)-35), max(0, min(r[1] for r in rois)-22),
           min(1280, max(r[2] for r in rois)+35), min(720, max(r[3] for r in rois)+22))
    photo.board('seat-crop.jpg', [(label, im.crop(box)) for label, im in panels],
                box[2]-box[0], box[3]-box[1], 2)
    author = PKG/'views/C_r2-helm-walk-in_on_capture.png'
    assert photo.sha(author) == 'f339861562fcd5fba439f42af7d5406d3cf98fdf88baacbbf21a6096aca3dd0f'
    photo.board('author-reference.jpg', [('作者 CPU 合成',photo.picture(author).crop(box)),
                ('B7 普通客户端',new_img.crop(box))], box[2]-box[0], box[3]-box[1], 2)
    turns = [('正前', 'r2-helm-forward.png'), ('右舷采样区', 'pilot-starboard.png')]
    panels = []
    for label, name in turns:
        panels.extend([(f'{label}  ·  改前实拍', old_imgs[name][0]), (f'{label}  ·  改后实拍', new_imgs[name][0])])
    photo.board('seated-views.jpg', panels, 640, 360, 2)
    receipt = dict(cameras=cameras, baseline='cumulative B6-R1, old chair and current console',
                   crop=box, colors='unaltered; full game screenshot stored at 720p', 
                   featureLabelSource=str(PKG/'data/pieces.npz'), featureSamples=features,
                   authorComposite=str(author), authorCompositeSHA256=photo.sha(author),
                   authorCompositeKind='CPU overlay on a B4 scope reference, changes the console and the chair')
    (OUT/'visual.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False),encoding='utf8')


if __name__ == '__main__':
    if 'grey' in sys.argv:
        grey()
    else:
        shipping()
