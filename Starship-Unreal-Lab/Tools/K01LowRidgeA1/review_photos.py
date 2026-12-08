"""Compare the A1 native frames in the original, unwarped reference crops."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


LAB = Path(__file__).resolve().parents[2]
EVIDENCE = LAB / 'Automation/Evidence/K01LowRidgeA1'
FONT = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)
VIEWS = {
    'side': {
        'crop': (322, 326, 1662, 786),
        'name': '右舷整船',
        'anchors': {
            'windshield': (1044, 167, 1116, 241),
            'stairs': (604, 303, 737, 399),
        },
    },
    'stern': {
        'crop': (308, 348, 1316, 892),
        'name': '尾斜望向船首',
        'anchors': {
            'far_nozzle': (91, 250, 150, 323),
            'near_nozzle': (447, 343, 503, 416),
            'stairs': (849, 271, 922, 325),
        },
    },
}


def anchor_alignment(before, after, box):
    """Search the native pixel grid without registering or warping either photo."""
    x0, y0, x1, y1 = box
    source = before[y0:y1, x0:x1]
    assert np.ptp(source) > 20, 'An anchor has too little photographic contrast.'
    offsets = []
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            sample = after[y0+dy:y1+dy, x0+dx:x1+dx]
            offsets.append((float(np.abs(sample - source).mean()), dx, dy))
    residual, dx, dy = min(offsets)
    return dict(box=list(box), dx=dx, dy=dy, meanRgbError=round(residual, 4))


def compare(view, paths, revision='r2'):
    setup = VIEWS[view]
    photos = []
    samples = []
    for path in paths:
        receipt = json.loads((path.parent / 'captures.json').read_bytes())
        assert hashlib.sha256(path.read_bytes()).hexdigest() == receipt['images'][path.name]
        samples.append(next(s for s in receipt['samples'] if s['file'] == path.name))
        with Image.open(path) as image:
            assert image.size == (1920, 1080), f'Unexpected native frame size at {path}'
            photos.append(image.convert('RGB').crop(setup['crop']))
    for key in ('camera', 'rotation', 'fov', 'exposure'):
        assert samples[0][key] == samples[1][key], f'{view} changed {key}'
    native = json.loads((EVIDENCE / f'client-{revision}/reopen.json').read_bytes())['part_02484']
    actual = [s['meshParts']['part_02484']['triangles'] for s in samples]
    assert actual[1] == sum(native['lods'][0]['triangles']) and actual[0] != actual[1], actual
    a, b = (np.asarray(image, dtype=np.int16) for image in photos)
    anchors = {key: anchor_alignment(a, b, box) for key, box in setup['anchors'].items()}
    records = [dict(path=str(p.resolve()), sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in paths]
    w, h = photos[0].size
    sheet = Image.new('RGB', (w, 2 * (h + 42) + 4), '#202528')
    pen = ImageDraw.Draw(sheet)
    labels = ('MAIN828 船壳 + D2 肩尾', 'A1 低脊贴肩') if revision == 'r2' else ('上轮 A1', '本轮 A1 · 折脊与导轨')
    for i, (label, photo) in enumerate(zip(labels, photos, strict=True)):
        y = i * (h + 46)
        pen.text((12, y+5), f'{setup["name"]}  ·  {label}', font=FONT, fill='#f2efe7')
        sheet.paste(photo, (0, y + 42))
    folder = EVIDENCE / ('review' if revision == 'r2' else f'review-{revision}')
    folder.mkdir(exist_ok=True)
    sheet.save(folder / f'{view}-pair.jpg', quality=96, subsampling=0)
    return dict(fullSize=[1920, 1080], crop=setup['crop'], originals=records, anchors=anchors,
                changedPixelsOver12=int((np.abs(a-b).max(2)>12).sum()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision', choices=('r2', 'r3', 'r3b', 'r3c', 'r3d'), default='r2')
    for key in VIEWS:
        parser.add_argument('--' + key, nargs=2, type=Path, required=True, metavar=('BEFORE', 'AFTER'))
    args = parser.parse_args()
    results = {key: compare(key, getattr(args, key), args.revision) for key in VIEWS}
    folder = EVIDENCE / ('review' if args.revision == 'r2' else f'review-{args.revision}')
    (folder / 'native-comparison.json').write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding='utf8')
    print(json.dumps({key: {'anchors': rec['anchors'], 'changed': rec['changedPixelsOver12']}
                      for key, rec in results.items()}, ensure_ascii=False))
