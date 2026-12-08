"""Build a portable two-point ruler for the northern worksite in the MAIN701 berth photo."""
import base64
import hashlib
import io
import json
from itertools import product
from pathlib import Path

import numpy as np
from PIL import Image

from left_face699 import evidence, first_hits, mine_rows, read, site, ue_basis, unpack, xyz


def build():
    base = evidence / 'Bench706/baseline/720'
    photo = base / 'berth-wide.png'
    capture = read(base / 'captures.json')
    assert hashlib.sha256(photo.read_bytes()).hexdigest() == capture['images'][photo.name]
    shot = next(row for row in capture['samples'] if row['file'] == photo.name)
    eye = xyz(shot['siteCameraCm']) / 100
    axes = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    focal = 640 / np.tan(np.deg2rad(shot['fov'] / 2))
    left, top, right, bottom = 460, 60, 1000, 260

    def in_frame(camera):
        z, x, y = camera.transpose(2, 0, 1)
        return ((z > 0).any(1) & (focal*x >= (left-640)*z).any(1) &
                (focal*x <= (right-640)*z).any(1) & (focal*y >= (360-bottom)*z).any(1) &
                (focal*y <= (360-top)*z).any(1))

    assembly = read(evidence / 'YardBoom701/normal-r2/packaged-world/review.json')['actual']
    path = Path(assembly['path'])
    assert hashlib.sha256(path.read_bytes()).hexdigest() == assembly['sha256']
    rows = {r['id']: r for r in read(path)['pieces'] if r['site'] == 'belt_mine'}
    prior = mine_rows('Mouth624')
    rock = 'foundation574/rock00'
    assert prior.keys() <= rows.keys()
    changed = {key for key in rows if rows[key] != prior.get(key)}
    assert changed == {'belt_mine/'+k for k in (rock, 'reuse02', 'bridge637', 'ladder691')}
    for key in changed - {'belt_mine/'+rock}:
        # These assembly bounds are already in site coordinates.
        corners = np.array(list(product(*zip(*rows[key]['boundsUeCm'])))) / 100
        assert not in_frame(((corners-eye) @ axes.T)[None]).item(), key

    scene = site()[0]
    fbx = evidence / 'Foreground660/SM_MineRock_Foreground.fbx'
    reopen = read(fbx.parent / 'reopen.json')
    assert rows['belt_mine/'+rock]['visualAsset'] == reopen['asset']
    assert hashlib.sha256(fbx.read_bytes()).hexdigest() == reopen['fbxSHA']
    scene[rock] = unpack(fbx)['tris'][..., [1, 0, 2]] * .01
    visible = {}
    for key, triangles in scene.items():
        subset = triangles[in_frame((triangles-eye) @ axes.T)]
        if len(subset):
            visible[key] = subset

    xs = np.arange(left, right) + .5
    ys = np.arange(top, bottom) + .5
    depth, owner, _ = first_hits(visible, eye, axes, focal, xs, ys, 720)
    hit = owner >= 0
    assert np.all((depth[hit] > 0) & (depth[hit] < 655.35))
    # 16-bit forward depth in cm, and component index + 1. Zero is a miss.
    cm = np.zeros(depth.shape, dtype=np.uint16)
    cm[hit] = np.rint(depth[hit]*100).astype(np.uint16)
    packed = np.stack((cm >> 8, cm & 255, owner + 1), axis=-1).astype(np.uint8)
    stream = io.BytesIO()
    Image.fromarray(packed).save(stream, format='PNG')
    data = dict(eye=eye.tolist(), axes=axes.tolist(), focal=focal, rect=[left, top, right, bottom],
                names=list(visible), depth=base64.b64encode(stream.getvalue()).decode(),
                photo=base64.b64encode(photo.read_bytes()).decode())
    template = Path(__file__).with_suffix('.html').read_text(encoding='utf-8')
    output = evidence / 'Bench706/berth-ruler.html'
    output.write_text(template.replace('/*DATA*/null', json.dumps(data, separators=(',', ':'))), encoding='utf-8')
    for x, y in [(826,163),(784,173),(708,192),(725,192)]:
        i, j = y-top, x-left
        print(x, y, list(visible)[owner[i,j]], round(depth[i,j],2))
    print(output.name, output.stat().st_size)


if __name__ == '__main__':
    build()
