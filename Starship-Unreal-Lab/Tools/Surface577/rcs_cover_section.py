"""CPU concept comparison for one recessed Kestrel cover, using the Haven camera."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from rcs_pod_sight import first_hits, out, part_ids, read, ref, surfaces, ue_basis, write, xyz


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def recess(tri):
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    # Two large front triangles; the opposite face has the same area.
    front = (np.linalg.norm(cross, axis=1) > 1900) & (tri.mean(axis=1)[:, 1] > 345)
    assert front.sum() == 2
    corners = np.unique(tri[front].reshape(-1, 3), axis=0)
    assert corners.shape == (4, 3)
    centre = corners.mean(axis=0)
    corners = corners[np.argsort(np.arctan2(corners[:, 2]-centre[2], corners[:, 0]-centre[0]))]
    normal = unit(cross[front][0])
    if normal[1] < 0:
        normal = -normal
    along = unit(corners[1] - corners[0])
    up = unit(corners[3] - corners[0])
    # Keep the original perimeter and sink the nozzle surround by 3 cm.
    offset = corners - centre
    inset = centre + 0.52 * (offset @ along)[:, None] * along + 0.54 * (offset @ up)[:, None] * up - 3 * normal
    facets = []
    for i in range(4):
        j = (i + 1) % 4
        facets.extend([[corners[i], corners[j], inset[j]], [corners[i], inset[j], inset[i]]])
    facets.extend([inset[[0, 1, 2]], inset[[0, 2, 3]]])
    facets = np.asarray(facets)
    if np.dot(np.cross(facets[0, 1]-facets[0, 0], facets[0, 2]-facets[0, 0]), cross[front][0]) < 0:
        facets = facets[:, [0, 2, 1]]
    return np.concatenate([tri[~front], facets])


def render(h, record, tris, ids):
    path = Path(record['frame']['path'])
    assert ref(path)['sha256'] == record['frame']['sha256']
    photo = Image.open(path).convert('RGB')
    crop = record['crop']
    x0, y0, x1, y1 = crop
    cam = record['camera']
    eye = xyz(cam['eye'])
    axes = ue_basis(xyz(cam['rotation']))
    focal = photo.width * 0.5 / np.tan(np.deg2rad(cam['fov'] / 2))
    view = (tris - eye) @ axes.T
    uv = view[:, :, 1:] * [focal, -focal] / view[:, :, :1] + [photo.width/2, h/2]
    near = (uv.min(1) < [x1, y1]).all(1) & (uv.max(1) > [x0, y0]).all(1)
    cover = ids == part_ids['cover']
    scene = {'surround': tris[near & ~cover], 'cover': tris[cover]}
    xs = np.arange(x0, x1, 0.25) + 0.125
    ys = np.arange(y0, y1, 0.25) + 0.125
    light = unit(np.array([0.1, 0.65, 0.85]))
    original = np.asarray(photo.crop(crop))
    plate = np.repeat(np.repeat(original, 4, axis=0), 4, axis=1)
    result = {}
    masks = []
    images = []
    for name in ('stock', 'recess'):
        if name == 'recess':
            scene['cover'] = recess(scene['cover'])
        _, owners, faces = first_hits(scene, eye, axes, focal, xs, ys, h)
        mask = owners == 1
        surface = scene['cover'][faces[mask]]
        n = unit(np.cross(surface[:, 1] - surface[:, 0], surface[:, 2] - surface[:, 0]))
        n *= np.where(((eye - surface[:, 0]) * n).sum(1) < 0, -1, 1)[:, None]
        # Deliberately identical neutral illumination in both frames.
        # Only pixels with visible cover in BOTH states are used below.
        rgb = plate.copy()
        rgb[mask] = np.rint(78 + 113 * np.maximum(0, n @ light)).astype(np.uint8)[:, None]
        masks.append(mask)
        images.append(rgb)
    common = masks[0] & masks[1]
    result['ownershipChangedPx'] = float(np.count_nonzero(masks[0] ^ masks[1]) / 16)
    outputs = []
    for name, rgb in zip(('stock', 'recess'), images):
        masked = np.where(common[:, :, None], rgb, plate)
        tile = Image.fromarray(masked).resize((x1-x0, y1-y0), Image.Resampling.BOX)
        frame = photo.copy()
        frame.paste(tile, (x0, y0))
        target = out / f'neutral-{name}-{h}.png'
        frame.save(target)
        outputs.append(np.asarray(tile, dtype=int))
    diff = np.abs(outputs[0] - outputs[1]).max(axis=2)
    result['differentOver12of255Px'] = int(np.count_nonzero(diff > 12))
    result['maxDifference'] = int(diff.max())
    return result


def comparison_sheet(baseline):
    # Both crops include the K-01 marking as a location cue, at native pixel scale.
    board = Image.new('RGB', (820, 330), '#202529')
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
    for row, (h, rec) in enumerate(baseline.items()):
        scale = int(h) / 720
        region = tuple(round(value * scale) for value in (665, 317, 838, 395))
        for col, (name, label) in enumerate((('stock', '原罩面'), ('recess', '下沉 3 cm'))):
            frame = Image.open(out / f'neutral-{name}-{h}.png')
            tile = frame.crop(region)
            x, y = 10 + 300 * col, 8 + 150 * row
            draw.text((x, y), f'{h}p · {label}', font=font, fill='white')
            board.paste(tile, (x, y + 29))
    board.crop((0, 0, 590, 310)).save(out / 'section-at-size.png')


if __name__ == '__main__':
    stock, labels, _, _ = surfaces()
    baseline = read(out / 'sightline.json')['views']
    result = {h: render(int(h), record, stock, labels) for h, record in baseline.items()}
    comparison_sheet(baseline)
    write(out / 'section.json', dict(recessCm=3, comparison='CPU single grey, assumed light, common visible cover only', views=result))
    print(result)
