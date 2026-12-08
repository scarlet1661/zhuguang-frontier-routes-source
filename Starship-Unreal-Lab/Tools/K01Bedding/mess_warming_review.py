"""Pair the C serving station with its actual A2 aisle frame at native scale."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


DINING = Path(__file__).resolve().parents[2] / 'Automation/Evidence/K01BeddingStudy/galley-dining-b'
OLD = DINING / 'mess-backwall-a2/shipping/after/720'
OUT = DINING / 'mess-warming-c'


def read(path):
    return json.loads(path.read_bytes())


def frame(folder, name):
    expected = read(folder / 'captures.json')['images'][name]
    file = folder / name
    assert hashlib.sha256(file.read_bytes()).hexdigest() == expected, file
    with Image.open(file) as img:
        assert img.size == (1280, 720)
        return img.convert('RGB')


def pair(path, cells):
    width, height = cells[0][1].size
    assert all(im.size == (width, height) for _, im in cells)
    out = Image.new('RGB', (width * 2 + 8, height + 46), '#22282a')
    draw = ImageDraw.Draw(out)
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)
    for i, (label, img) in enumerate(cells):
        left = i * (width + 8)
        draw.text((left + 10, 7), label, font=font, fill='white')
        out.paste(img, (left, 46))
    out.save(path)


def main(hot_icon):
    variant = OUT / 'hot-icon' if hot_icon else OUT
    new = variant / 'shipping/720'
    old = read(OLD / 'captures.json')['samples'][0]
    raw = read(new / 'phase-110.json')['presentationMetrics']
    assert raw['passed'] and raw['normalEntry']
    aisle = next(row for row in raw['samples'] if row['file'] == 'meal-closed.png')
    for key in ('cameraLocal', 'targetLocal', 'fov'):
        assert old[key] == aisle[key], key
    folder = variant / 'review'
    folder.mkdir(exist_ok=True)
    # Same rectangular crop on both unmodified Shipping frames, one pixel per pixel.
    rect = (26, 229, 713, 451)
    before, after = (frame(f, 'meal-closed.png') for f in (OLD, new))
    # Camera settings describe the requested eye. In Shipping the player body can
    # still shift the rendered shot. Use the two unchanged photos as a visual witness.
    anchors = [(872, 207, 982, 268), (988, 219, 1084, 278)]
    for box in anchors:
        old_patch, new_patch = (np.asarray(im.crop(box).convert('L')).ravel() for im in (before, after))
        correlation = np.corrcoef(old_patch, new_patch)[0, 1]
        if not correlation > .95:
            raise ValueError(f'Aisle photographs differ at {box}: correlation {correlation:.3f}')
    pair(folder / 'aisle-before-after.png', [('改前 · 保温壶与杯座', before.crop(rect)), ('C · 保温递餐台', after.crop(rect))])
    off, on = (frame(new, name) for name in ('warmer-off.png', 'warmer-on.png'))
    row = next(s for s in raw['samples'] if s['file'] == 'warmer-on.png')
    x, y = round(row['indicatorX']), round(row['indicatorY'])
    if not (12 < x < on.width - 12 and 12 < y < on.height - 12):
        raise ValueError(f'Indicator outside the close view: {x}, {y}')
    lens = (x-12, y-12, x+13, y+13)
    off_pixels, on_pixels = (np.asarray(im.crop(lens), dtype=np.int16) for im in (off, on))
    visible = (on_pixels[:, :, 0] > off_pixels[:, :, 0] + 25) & (on_pixels[:, :, 0] > on_pixels[:, :, 2] + 15)
    if visible.sum() < 4:
        raise ValueError(f'No discernible amber change on the switch at {x}, {y}')
    if hot_icon:
        old_close = frame(OUT / 'shipping/720', 'warmer-off.png')
        controls = (x-250, y-105, x+130, y+80)
        pair(folder / 'controls-before-after.png', [('改前', old_close.crop(controls)), ('加入高温图标', off.crop(controls))])


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--hot-icon', action='store_true')
    main(args.parse_args().hot_icon)
