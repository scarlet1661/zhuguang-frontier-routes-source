"""Locate the west cavern floor in the recorded berth view, in station metres."""
import hashlib
import json

import numpy as np
from PIL import Image, ImageDraw
from shoulder_transit import evidence, lab, scene


def triangle_hits(tris, eye, ray):
    a, b, c = tris.transpose(1, 0, 2)
    e1, e2 = b - a, c - a
    normal = np.cross(e1, e2)
    den = normal @ ray
    offset = eye - a
    cross = np.cross(offset, ray)
    with np.errstate(divide='ignore', invalid='ignore'):
        t = -np.sum(offset * normal, axis=1) / den
        u = -np.sum(cross * e2, axis=1) / den
        v = np.sum(cross * e1, axis=1) / den
    valid = (abs(den) > 1e-10) & (t > 0) & (u >= 0) & (v >= 0) & (u + v <= 1)
    return np.where(valid, t, np.inf)


def flat_intervals(flat, y):
    """Union the X intervals of level triangles cut by this constant-Y section."""
    intervals = []
    for tri in flat:
        xs = []
        for a, b in zip(tri, np.roll(tri, 1, axis=0)):
            if (a[1] <= y < b[1]) or (b[1] <= y < a[1]):
                xs.append(a[0] + (y-a[1]) * (b[0]-a[0]) / (b[1]-a[1]))
        if len(xs) == 2:
            intervals.append(sorted(xs))
    merged = []
    for lo, hi in sorted(intervals):
        if merged and lo <= merged[-1][1] + 1e-5:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    return np.round(merged, 3).tolist()


def main():
    capture = evidence / 'BinFold715/normal/shipping/720'
    receipt = json.loads((capture / 'captures.json').read_bytes())
    sample = next(s for s in receipt['samples'] if s['file'] == 'berth-wide.png')
    photo = capture / sample['file']
    assert hashlib.sha256(photo.read_bytes()).hexdigest() == receipt['images'][photo.name]
    eye = np.array([float(x.split('=')[1]) for x in sample['siteCameraCm'].split()]) / 100
    root_rot = [float(x) for x in sample['siteRoot'].split('|')[1].split(',')]
    basis = scene.ue_basis(*scene.rot(sample['rotation'])) @ scene.ue_basis(*root_rot).T
    focus = 640 / np.tan(np.deg2rad(sample['fov']/2))
    key = 'foundation574/rock00'
    sources = json.loads((evidence / 'Bench706/north-wall710-review.json').read_bytes())['basis']
    with np.load(evidence / 'Mouth620/bench/site.npz') as cache:
        models = {k: cache[k] for k in cache if k != key}
    for k in [key, 'north-wall624']:
        models[k] = scene.loadfbx(sources[k]['file'], sources[k]['sha256'])
    rock = models[key]
    flat = np.max(abs(rock[:, :, 2] + 5.45), axis=1) < .01
    all_tris = np.concatenate(list(models.values())).astype(float)
    ends = np.cumsum([len(v) for v in models.values()])
    keys = list(models)
    rows = json.loads((lab / 'Content/World428/Data/assembly.json').read_bytes())['pieces']
    bounds = {}
    for row in rows:
        if row['site'] != 'belt_mine' or row['id'].endswith('/' + key):
            continue
        if 'boundsUeCm' in row:
            bounds[row['id']] = np.array(row['boundsUeCm']) / 100
        else:
            vertices = models[row['id'].removeprefix('belt_mine/')].reshape(-1, 3)
            bounds[row['id']] = np.array([vertices.min(axis=0), vertices.max(axis=0)])
    img = Image.open(photo).convert('RGB')
    draw = ImageDraw.Draw(img)
    samples = []
    for y in range(210, 281, 14):
        for x in range(900, 1151, 25):
            ray = np.array([1, (x+.5-640)/focus, (360-y-.5)/focus]) @ basis
            hits = triangle_hits(all_tris, eye, ray)
            idx = int(np.argmin(hits))
            if not np.isfinite(hits[idx]):
                continue
            k = int(np.searchsorted(ends, idx, side='right'))
            local = idx - (ends[k-1] if k else 0)
            t = hits[idx]
            possible = []
            for name, box in bounds.items():
                ts = (box - eye) / ray
                if max(0., ts.min(axis=0).max()) <= min(t, ts.max(axis=0).min()):
                    possible.append(name)
            level = bool(keys[k] == key and flat[local])
            samples.append(dict(pixel=[x,y], owner=keys[k], siteM=(eye+ray*t).round(3).tolist(),
                                flat=level, otherStaticBounds=possible))
            color = (75, 235, 215) if level and not possible else (255, 180, 45)
            draw.ellipse((x-2,y-2,x+2,y+2), outline=color, width=2)
    out = evidence / 'DriftCut719/berth-west-floor'
    out.mkdir(parents=True, exist_ok=True)
    img.save(out / 'berth-floor-samples.png')
    section = {str(y):flat_intervals(rock[flat], y) for y in [10., 30., 50.]}
    report = dict(capture=str(photo.relative_to(lab)), captureSHA=receipt['images'][photo.name],
                  motherSHA=sources[key]['sha256'], sampleCount=len(samples),
                  flatClear=sum(s['flat'] and not s['otherStaticBounds'] for s in samples),
                  flatTotal=sum(s['flat'] for s in samples), samples=samples,
                  sectionIntervalsXAtY=section, levelZMetres=-5.45, toleranceMetres=.01,
                  limits='Static cached scene triangles and current assembly bounds. No HUD, dynamic objects or flight clearance simulated. Sections measure mother triangles only.')
    (out / 'survey.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print({k:v for k,v in report.items() if k in ['sampleCount','flatClear','flatTotal','sectionIntervalsXAtY']})


if __name__ == '__main__':
    main()
