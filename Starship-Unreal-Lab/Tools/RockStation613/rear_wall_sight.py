"""Compare the dark bay between the gantry and crane with the actual mother-rock mesh."""
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

from left_face699 import evidence, first_hits, lab, read, ue_basis, unpack, xyz

sys.path.insert(0, str(lab / 'Tools/Surface577'))
from diagnose import write


def blocked(points, direction, tri):
    """Two-sided shadow rays, ignoring the first 2 cm along the ray."""
    edge1, edge2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    p = np.cross(direction, edge2)
    det = np.sum(p * edge1, axis=1)
    valid = np.abs(det) > 1e-10
    inv = np.divide(1, det, out=np.zeros_like(det), where=valid)
    hits = []
    for point in points:
        offset = point - tri[:, 0]
        u = np.sum(offset * p, axis=1) * inv
        q = np.cross(offset, edge1)
        v = (q @ direction) * inv
        t = np.sum(q * edge2, axis=1) * inv
        hits.append(np.any(valid & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0.02)))
    return np.array(hits)


def run():
    model = evidence / 'Foreground660/SM_MineRock_Foreground.fbx'
    native = read(evidence / 'Foreground660/reopen.json')
    assert sha256(model.read_bytes()).hexdigest() == native['fbxSHA']
    row, = [r for r in read(lab / 'Content/World428/Data/assembly.json')['pieces']
            if r['id'] == 'belt_mine/foundation574/rock00']
    assert row['visualAsset'] == native['asset'] and row['locationUeCm'] == [0, 0, 0]
    basis = np.asarray([row[k+'AxisUe'] for k in 'xyz'])
    tri = unpack(model)['tris'][:, :, [1, 0, 2]] @ basis * row['scale'] / 100.
    sun = np.array(read(evidence / 'Environment571/sky-reference.json')['siteDirectionToStar'])
    sun /= np.linalg.norm(sun)
    folder = evidence / 'Counter716/rear-wall'
    folder.mkdir(exist_ok=True, parents=True)
    results = {}
    for h in (720, 1080):
        source = evidence / f'BinFold715/normal/shipping/{h}'
        receipt = read(source / 'captures.json')
        for view, rect in [('near', (756, 131, 905, 178)), ('far', (688, 204, 744, 232))]:
            name = f'approach-{view}.png'
            photo = source / name
            assert sha256(photo.read_bytes()).hexdigest() == receipt['images'][name] and not receipt['testOnly']
            shot, = [s for s in receipt['samples'] if s['file'] == name]
            eye = xyz(shot['siteCameraCm']) / 100
            axes = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
            f = h * 8/9 / np.tan(np.deg2rad(shot['fov']/2))
            l, t, r, b = np.rint(np.array(rect) * h/720).astype(int)
            xs, ys = np.arange(l,r)+0.5, np.arange(t,b)+0.5
            depth, _, face = first_hits({'rock':tri}, eye, axes, f, xs, ys, h)
            present = np.isfinite(depth)
            frame = Image.open(photo).convert('RGB')
            intensity = np.asarray(frame.convert('L'))[t:b,l:r]
            # Independently trace a regular subset of first hits toward the star.
            xx, yy = np.meshgrid(np.linspace(0,r-l-1,12).astype(int), np.linspace(0,b-t-1,6).astype(int))
            xx, yy = xx[present[yy,xx]], yy[present[yy,xx]]
            rays = axes[0] + (xs[xx,None]-h*8/9)/f*axes[1] - (ys[yy,None]-h/2)/f*axes[2]
            points = eye + rays * depth[yy,xx,None]
            shadow = blocked(points, sun, tri)
            board = frame.copy()
            draw = ImageDraw.Draw(board)
            draw.rectangle((l-1,t-1,r,b),outline='#c5995d')
            for x,y,occ in zip(xx,yy,shadow):
                draw.point((int(x+l),int(y+t)),fill='#ed9955' if occ else '#54d8da')
            board.save(folder/f'{view}-{h}.png')
            percentiles = lambda a: np.round(np.percentile(a,[10,50,90]),2).tolist() if len(a) else []
            results[f'{view}-{h}'] = dict(frame=str(photo),sha256=receipt['images'][name],
                rect=[int(i) for i in (l,t,r,b)],pixels=int(present.size),rockBehind=int(present.sum()),
                depthMetresP10MedianP90=percentiles(depth[present]),frameLumaP10MedianP90=percentiles(intensity.ravel()),
                sampleCount=len(points),raysBlockedByMotherRock=int(shadow.sum()))
    write(folder/'diagnosis.json',dict(views=results,asset=row['visualAsset'],fbxSha256=native['fbxSHA'],
        scope='Mother rock only, two-sided. A hit places rock along the line of sight; other geometry, sky lighting and rendering are not simulated. Native luminance is from the entire marked rectangle.'))
    print(results)


if __name__ == '__main__':
    run()
