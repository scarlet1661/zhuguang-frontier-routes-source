"""Review the existing rail in native pixels and the wide stern panel from the two game cameras."""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from review_photos import EVIDENCE, FONT, LAB

sys.path.insert(0, str(LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-port-section-p0/source'))
import k1_fbx


def original_rail_mask(sample):
    parts = json.loads((LAB / 'SourceData/import-manifest.json').read_bytes())['parts']
    rail = next(p for p in parts if p['id'] == 'part_02507')
    mesh = k1_fbx.batch_models(LAB/'SourceData/FBX'/rail['fbx'], {rail['id']})[rail['id']]
    xyz = mesh['V'] * [100, -100, 100] + rail['origin']
    eye = np.array([float(n) for n in re.findall(r'=([-0-9.]+)', sample['camera'])])
    pitch, yaw, _ = np.deg2rad([float(n) for n in re.findall(r'=([-0-9.]+)', sample['rotation'])])
    forward = np.array([np.cos(pitch)*np.cos(yaw), np.cos(pitch)*np.sin(yaw), np.sin(pitch)])
    right = np.array([-np.sin(yaw), np.cos(yaw), 0])
    camera = (xyz-eye) @ np.array([forward, right, np.cross(forward, right)]).T
    focal = 960 / np.tan(np.deg2rad(sample['fov']) / 2)
    xy = camera[:, 1:] / camera[:, :1] * [focal, -focal] + [960, 540]
    mask = Image.new('1', (1920, 1080))
    draw = ImageDraw.Draw(mask)
    for indices in mesh['corners'][k1_fbx.triangles(mesh)]:
        draw.polygon([tuple(point) for point in xy[indices]], fill=1)
    return np.asarray(mask)


def main(revision):
    out = EVIDENCE/f'review-{revision}'
    views = json.loads((out/'native-comparison.json').read_bytes())
    labels = ['原船壳', '上轮 A1', '本轮 A1']
    regions = [('side', '侧面 · 导轨', (815, 384, 1320, 554)),
               ('stern', '尾斜 · 格栅至尾板', (455, 421, 960, 591))]
    w, h = 505, 170
    sheet = Image.new('RGB', (3*w+16, 2*(h+40)+8), '#202528')
    draw = ImageDraw.Draw(sheet)
    rail_readings = {}
    for i, (view, title, box) in enumerate(regions):
        paths = [row['path'] for row in views[view]['originals']]
        old, new = map(Path, paths)
        original = EVIDENCE/'photography/before/1080'/new.name
        if view == 'side':
            samples = json.loads((original.parent/'captures.json').read_bytes())['samples']
            mask = original_rail_mask(next(s for s in samples if s['file'] == new.name))
        for j, p in enumerate((original, old, new)):
            x, y = j*(w+8), i*(h+48)
            draw.text((x+7, y+4), labels[j]+'    '+title, font=FONT, fill='#f1ede7')
            with Image.open(p) as image:
                sheet.paste(image.convert('RGB').crop(box), (x, y+40))
                if view == 'side':
                    rail_readings[labels[j]] = round(float(np.median(np.asarray(image.convert('L'))[mask])), 2)
    sheet.save(out/'rail-stern-detail.jpg', quality=96, subsampling=0)
    (out/'rail-photometry.json').write_text(json.dumps({
        'part': 'part_02507', 'camera': 'haven-glass', 'projectedMaskPixels': int(mask.sum()),
        'median8bitLumaOnSameProjectedMask': rail_readings
    }, indent=2, ensure_ascii=False), encoding='utf8')
    print(rail_readings)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision', choices=('r3', 'r3b', 'r3c', 'r3d'), default='r3')
    main(parser.parse_args().revision)
