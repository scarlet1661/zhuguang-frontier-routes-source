"""Locate the visible quarry in the installed scene relative to the ore equipment.

Run inside background Blender. No render, asset export or game input is used.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


lab = Path(__file__).resolve().parents[2]
ev = lab / 'Automation/Evidence'
base = ev / 'Mouth624'
out = base / 'workface-study'
out.mkdir(exist_ok=True)


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree(triangles):
    vertices, ids = np.unique(triangles.reshape(-1, 3), axis=0, return_inverse=True)
    return BVHTree.FromPolygons(vertices.tolist(), ids.reshape(-1, 3).tolist(), all_triangles=True)


spec = read(ev / 'Transfer622/clear/blockout.json')
selection = read(base / 'workface-source.json')
assert sha(lab / 'Content/World428/Data/assembly.json') == read(base / 'desktop-installation.json')['installedAssemblySHA']
camera = spec['cameras']['berth-wide']
eyes = Vector(camera['eye'])
forward, right, up = np.array(camera['basis'])
focal = 640 / np.tan(np.deg2rad(camera['fov'] / 2))
with np.load(spec['siteFile']) as archive:
    scene = {name: archive[name] for name in archive.files}
scene['foundation574/rock00'] = np.load(ev / 'Rim621/candidate-rim.npy')
wall_name = 'north-wall624'
scene[wall_name] = np.array(spec['vertices'])[spec['faces']]
names = list(scene)
merged = tree(np.concatenate(list(scene.values())))
end_faces = np.cumsum([len(v) for v in scene.values()])
tools = ('000', '001', '002', '003', '004', 'reuse00')
equipment = {name: tree(scene[name]) for name in tools}
fbx = Path(read(base / 'admission.json')['fbx'])
slots = read(fbx.parent.parent / 'data/slot-face-table.json')['faces']
target = set(r['faceInClearBlockout'] for r in selection['faces'])
photo = base / 'terminal/shipping/720/berth-wide.png'
assert sha(photo) == selection['frame']['sha256']

# Sample pixel centres on the same grid as the original blockout. Keep the HUD,
# ship and southern foreground out of this analysis. A sampled distance is an
# upper bound on the nearest surface gap; the triangle AABB supplies a lower bound.
xs, ys = np.arange(1, 1000, 3), np.arange(61, 301, 3)
ids = np.full((len(ys), len(xs)), -1, dtype=np.int16)
wall_faces = np.full_like(ids, -1)
visible = []
a, b, c, d = selection['roi720']
for r, y in enumerate(ys):
    for col, x in enumerate(xs):
        ray = Vector(forward + (x + .5 - 640)*right/focal - (y + .5 - 360)*up/focal)
        pos, _, index, _ = merged.ray_cast(eyes, ray.normalized())
        if index is None:
            continue
        idx = int(np.searchsorted(end_faces, index, side='right'))
        ids[r, col] = idx
        if names[idx] == wall_name:
            face = int(index - end_faces[idx-1])
            wall_faces[r, col] = face
            if a <= x < c and b <= y < d and slots[face]['slot'] == 1:
                visible.append((face, (int(x), int(y)), pos.copy()))
assert set(w[0] for w in visible) == target and len(visible) == selection['cutSamples']


def screen(point):
    q = np.array(camera['basis']) @ (np.array(point) - camera['eye'])
    return [round(640+focal*q[1]/q[0]), round(360-focal*q[2]/q[0])]


def point(v):
    return [round(float(x), 3) for x in v]


distances = {}
work_tris = scene[wall_name][sorted(target)]
for name, mesh in equipment.items():
    # Each face's complete x extent may extend outside the marked view.
    # Even the smallest face-to-object box gap must bound the true gap below.
    lo, hi = scene[name].min((0, 1)), scene[name].max((0, 1))
    gap = np.maximum(0, np.maximum(lo-work_tris.max(1), work_tris.min(1)-hi))
    lower = float(np.linalg.norm(gap, axis=1).min())
    best = None
    for face, pixel, pos in visible:
        other, _, _, distance = mesh.find_nearest(pos)
        if best is None or distance < best[0]:
            best = (distance, face, pixel, pos, other)
    dist, face, pixel, start, end = best
    assert lower <= dist+.001 and abs(np.linalg.norm(np.array(start)-np.array(end))-dist) < .001
    distances[name] = dict(boxLowerM=round(lower, 3), sampledNearestM=round(dist, 3),
        wallFace=face, wallPixel=pixel, nearestProjectedPixel=screen(end),
        wallSiteMetres=point(start), equipmentSiteMetres=point(end))

np.savez_compressed(out/'owners.npz', xs=xs, ys=ys, names=names, ids=ids, wallFaces=wall_faces)
# The small dark diamond seen against the working face belongs to a foreground
# buoy. Preserve its silhouette when placing the concept over a real frame.
wall_tree = tree(scene[wall_name])
probe_ray = Vector(forward + (826.5-640)*right/focal - (163.5-360)*up/focal).normalized()
_, _, probe_index, buoy_depth = merged.ray_cast(eyes, probe_ray)
assert names[int(np.searchsorted(end_faces, probe_index, side='right'))] == '025'
_, _, wall_face, wall_depth = wall_tree.ray_cast(eyes, probe_ray)
assert wall_face in target and wall_depth > buoy_depth
mask = np.zeros((720, 1280), dtype=np.uint8)
for y in range(b, d):
    for x in range(a, c):
        ray = Vector(forward + (x+.5-640)*right/focal - (y+.5-360)*up/focal)
        _, _, index, _ = merged.ray_cast(eyes, ray.normalized())
        if index is not None and index >= end_faces[-2] and slots[index-end_faces[-2]]['slot'] == 1:
            mask[y, x] = 255
np.save(out/'visible-cut-mask.npy', mask)
fixed = tree(np.concatenate([tris for name, tris in scene.items() if name != wall_name]))
depth_rows = []
for face, pixel, pos in visible:
    ray = (pos-eyes).normalized()
    _, _, behind, fixed_depth = fixed.ray_cast(eyes, ray)
    _, _, back_face, wall_remaining = wall_tree.ray_cast(pos + ray*.01, ray)
    depth = (pos-eyes).length
    fixed_gap = np.inf if behind is None else fixed_depth-depth
    wall_gap = np.inf if back_face is None else wall_remaining+.01
    assert fixed_gap > -.01
    depth_rows.append(dict(pixel=pixel, originalFace=face,
        behind='no-hit' if behind is None else names[int(np.searchsorted(end_faces, behind, side='right'))],
        wallHit=back_face is not None, remainingAlongViewM=min(fixed_gap, wall_gap), fixedGapM=fixed_gap,
        metresPerPixel=(np.dot(np.array(pos)-np.array(eyes), forward)/focal)))
assert len(depth_rows) == len(visible)
depths = np.array([r['remainingAlongViewM'] for r in depth_rows])
metric = np.array([r['metresPerPixel'] for r in depth_rows])
np.savez_compressed(out/'available-depth.npz', pixels=np.array([r['pixel'] for r in depth_rows]),
    remainingAlongViewM=depths, fixedGapM=[r['fixedGapM'] for r in depth_rows],
    behind=[r['behind'] for r in depth_rows], metresPerPixel=metric)
finite = depths[np.isfinite(depths)]
clearance = dict(alongViewPercentilesM=np.round(np.percentile(finite, [0,25,50,75,100]),3).tolist(),
    percentileOrder=[0,25,50,75,100], metresPerPixelMinMax=[float(metric.min()),float(metric.max())],
    withSecondSurface=len(finite), withoutSecondSurface=len(depths)-len(finite),
    withoutWallBackHit=sum(not row['wallHit'] for row in depth_rows),
    measuredSamplesAtLeastM={str(n):int((finite>=n).sum()) for n in (2,5,10,20)},
    behindCounts={name:sum(r['behind']==name for r in depth_rows) for name in sorted({r['behind'] for r in depth_rows})},
    note='沿相机视线到旧场景第一面或北壁自身背面的较小距离。仅为当前观察方向的屏幕约束，不能作为向任意法线挖掘的允许深度。')
report = dict(version=624, camera=camera, sampleGridPx=3, roi720=[a,b,c,d],
    roiCutSamples=len(visible), candidateFaceCount=len(target), surfaceDistance=distances,
    excavationVisibility=clearance,
    buoy025=dict(pixelCentre=[826.5,163.5],eyeToBuoyM=buoy_depth,eyeToWallM=wall_depth,
        depthSeparationM=wall_depth-buoy_depth),
    labels={'000':'装载门架','001':'斜输送廊','002':'破碎机组','003':'钻架','004':'原三级采阶','reuse00':'值班舱'},
    sources={str(p.relative_to(lab)):sha(p) for p in (photo, base/'workface-source.json',
        base/'desktop-installation.json', Path(spec['siteFile']), ev/'Rim621/candidate-rim.npy',
        ev/'Transfer622/clear/blockout.json', out/'owners.npz')},
    interpretation='仅框内可见采面的距离。下界取整个入选三角的包围盒，上界取像素中心三维交点至设备表面的最近距离。两端投影或屏幕相邻不代表物理连接。')
(out/'geometry.json').write_text(json.dumps(report, ensure_ascii=False, indent=2),'utf-8')
print(len(visible), {k:v['sampledNearestM'] for k,v in distances.items()})
