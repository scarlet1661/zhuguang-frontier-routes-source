"""Trace the four deployed K01 feet at the pixel centres of the released berth views."""
import numpy as np
from PIL import Image, ImageDraw

from berth_panels653 import L, read, ref, surfaces, ue_basis, write, xyz


def depths(uv, inv_depth, pixel):
    a, b, c = uv.transpose(1, 0, 2)
    def cross(u, v):
        return u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    det = cross(b - a, c - a)
    det[abs(det) < 1e-10] = np.nan
    u = cross(pixel - a, c - a) / det
    v = cross(b - a, pixel - a) / det
    return np.where((u >= 0) & (v >= 0) & (u + v <= 1),
                    (1-u-v)*inv_depth[:, 0] + u*inv_depth[:, 1] + v*inv_depth[:, 2], 0)


def main():
    release = L/'Automation/Evidence/BenchLight712/normal'
    out = release.parent/'berth-gear'
    out.mkdir(exist_ok=True)
    triangles, labels, _, inputs = surfaces()
    pads = ['part_02191', 'part_02202', 'part_02219', 'part_02230']
    reviews = read(release/'visual-review.json')['images']
    results = {}
    for height in (720, 1080):
        folder = release/'shipping'/str(height)
        frame = folder/'berth-wide.png'
        assert ref(frame)['sha256'] == next(r['sha256'] for r in reviews if r['height']==height and r['state']=='berth-wide')
        seed = read(folder/'crew-seed.json')
        assert 'fleet' not in seed['economy']
        metrics = read(folder/'phase-108.json')['presentationMetrics']
        shot, = [s for s in metrics['samples'] if s['file']==frame.name]
        eye = xyz(shot['camera'])
        assert np.allclose(eye, xyz(shot['siteCameraCm'])) and shot['phase']=='inactive'
        camera = (triangles-eye) @ ue_basis(xyz(shot['rotation'])).T
        assert camera[:, :, 0].min() > 0
        img = Image.open(frame).convert('RGB')
        w, h = img.size
        assert h == height
        focal = .5*w/np.tan(np.radians(.5*shot['fov']))
        inv_depth = 1/camera[:, :, 0]
        uv = [w/2, h/2] + camera[:, :, 1:]*inv_depth[:, :, None]*[focal, -focal]
        lo, hi = uv.min(axis=1), uv.max(axis=1)
        floor_cm = min(-165., xyz(metrics['hullMin'])[2]-2.)
        rows = []
        draw = ImageDraw.Draw(img)
        for pad in pads:
            target = labels == pad
            x0,y0 = np.floor(lo[target].min(axis=0)).astype(int)
            x1,y1 = np.ceil(hi[target].max(axis=0)).astype(int)
            nearby = ((lo[:, 0]<=x1)&(hi[:, 0]>=x0)&(lo[:, 1]<=y1)&(hi[:, 1]>=y0))
            names = labels[nearby]
            close_uv, close_inv = uv[nearby], inv_depth[nearby]
            blockers = {}
            projected = visible = 0
            for y in range(y0, y1+1):
                for x in range(x0, x1+1):
                    depth = depths(close_uv, close_inv, np.array([x+.5, y+.5]))
                    if depth[names==pad].max() <= 0:
                        continue
                    projected += 1
                    nearest = str(names[depth.argmax()])
                    if nearest == pad:
                        visible += 1
                    else:
                        blockers[nearest] = blockers.get(nearest, 0)+1
            draw.rectangle((int(x0)-1,int(y0)-1,int(x1)+1,int(y1)+1),outline='#4ed7f4')
            rows.append(dict(id=pad, projectedPixels=projected, unobstructedPixels=visible,
                             gapToFloorCm=round(float(triangles[target,:,2].min()-floor_cm),3), blockers=blockers))
        img.save(out/f'pad-locations-{height}.png')
        results[height] = dict(frame=ref(frame), pose=shot, floorCm=floor_cm, pads=rows)
    write(out/'sight.json', dict(model='kestrel_k01', views=results, sourceGeometry=inputs,
          method='Deployed K01 source exterior, nearest double-sided triangle at pixel centres. Omits station, material opacity and runtime LOD. Not a collision test.'))
    for height,row in results.items():
        print(height, [(p['id'],p['gapToFloorCm'],p['projectedPixels'],p['unobstructedPixels']) for p in row['pads']])


if __name__ == '__main__':
    main()
