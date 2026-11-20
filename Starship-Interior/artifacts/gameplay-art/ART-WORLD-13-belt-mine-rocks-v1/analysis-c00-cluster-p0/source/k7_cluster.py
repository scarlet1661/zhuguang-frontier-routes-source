# ART-WORLD-13 analysis-c00-cluster-p0 (Claude): which placed rocks form the upper-left C00 cluster in the MAIN713 Shipping approach-far
# frame, how far they are, who occludes whom and which are truly adjacent in the site. Read-only, plain Python (numpy + PIL).
# Reuses Tools/RockEnvironment585/c00_backdrop.py raster() (nearest positive camera depth per pixel centre) and far_view.py camera basis
# (ue_basis(rotation) @ ue_basis(siteRoot rotation).T, focal = w / 2 / tan(fov / 2)). Native rock triangles from
# Automation/Evidence/Rock568/native-main/reload.json; C00 display uses the delivered notch FBX (candidate-c00-rim-notch-p0), mapped
# like notch669_compare.mask (tris[..., [1, 0, 2]] @ axes * scale + location).
# Usage: python k7_cluster.py <out dir>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np
from PIL import Image
LAB = Path(r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab')
sys.path.insert(0, str(LAB / 'Tools')); sys.path.insert(0, str(LAB / 'Tools/RockEnvironment585')); sys.path.insert(0, str(LAB / 'Tools/Outer561'))
from c00_backdrop import raster
from far_view import ue_basis, xyz, load
from review import unpack
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
E = LAB / 'Automation/Evidence'
SHOT = E / 'Notch713/normal/shipping/720'
LAYOUT = LAB / 'Content/World428/Data/environment571.json'
NATIVE = E / 'Rock568/native-main/reload.json'
NOTCH = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1/candidate-c00-rim-notch-p0/fbx/SM_W04_Mine_RockMain_C00Notch.fbx'
SRC = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1/candidate-rocks-p0/fbx/SM_W04_Mine_RockMain.fbx'
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
caps = load(SHOT / 'captures.json'); shot = next(s for s in caps['samples'] if s['file'] == 'approach-far.png')
photo = SHOT / 'approach-far.png'; assert sha(photo) == caps['images']['approach-far.png']
img = Image.open(photo).convert('RGB'); W, H = img.size
focal = 0.5 * W / np.tan(np.deg2rad(shot['fov'] / 2))
basis = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
eye = np.array(xyz(shot['siteCameraCm']))
layout = load(LAYOUT); rows = layout['instances']
native = {p['asset']: np.concatenate([np.array(s['vertices'])[np.array(s['indices']).reshape(-1, 3)] for s in p['sections']]) for p in load(NATIVE)['parts']}
def site_native(row): return native[row['asset']][:, :, [1, 0, 2]] * [-1, 1, 1] @ np.array([row[k + 'AxisUe'] for k in 'xyz']) * row['scale'] + row['locationUeCm']
def site_fbx(path, row): return unpack(path)['tris'][..., [1, 0, 2]] @ np.array([row[k + 'AxisUe'] for k in 'xyz']) * row['scale'] + row['locationUeCm']
tri = {}
for r in rows:
    tri[r['id']] = site_fbx(NOTCH, r) if r.get('visualAsset', '').endswith('C00Notch') else site_native(r)
c00 = next(r for r in rows if r['id'] == 'C00')
# frame check: the source FBX mapped like the notch must coincide with the native RockMain mapping (same vertex cloud)
a, b = site_fbx(SRC, c00).reshape(-1, 3), site_native(c00).reshape(-1, 3)
frameCheckCm = float(max(np.abs(np.sort(a, 0) - np.sort(b, 0)).max(), 0))
# per-instance depth rasters over the full 720p frame
depth = {}
for r in rows:
    d = np.full((H, W), np.inf); raster(d, (tri[r['id']] - eye) @ basis.T, focal, np.array([W, H]) / 2, np.array([0, 0]))
    if np.isfinite(d).any(): depth[r['id']] = d
ids = sorted(depth); stack = np.stack([depth[i] for i in ids]); near = stack.min(0); owner = np.where(np.isfinite(near), stack.argmin(0), -1)
lum = np.asarray(img.convert('L')).astype(float)
ROI = (0, 0, 640, 300)    # upper-left quarter-ish; the cluster sits around C00
x0, y0, x1, y1 = ROI
def bbox(m):
    ys, xs = np.nonzero(m); return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None
c00i = ids.index('C00'); c00own = np.isfinite(depth['C00'])
# instances in the ROI that are visible, plus every instance drawn over C00's own raster
inroi = set()
for k, i in enumerate(ids):
    vis = owner == k
    if vis[y0:y1, x0:x1].sum() >= 4: inroi.add(i)
front_of_c00 = {ids[k] for k in np.unique(owner[c00own & (owner != c00i) & (owner >= 0)])}
rowby = {r['id']: r for r in rows}
def centre(i): return np.array(rowby[i]['locationUeCm'], float)
table = []
for i in sorted(inroi | front_of_c00 | {'C00'}, key=lambda i: float(np.median(depth[i][np.isfinite(depth[i])]))):
    k = ids.index(i); own = np.isfinite(depth[i]); vis = owner == k; r = rowby[i]; bb = bbox(vis); ob = bbox(own)
    v = tri[i].reshape(-1, 3); camd = np.linalg.norm(v - eye, axis=1)
    lit = (lum[vis] > 16).mean() if vis.any() else 0
    table.append(dict(id=i, mesh=r.get('visualAsset') or r['asset'], sharedAsset=r['asset'], layer=r['layer'], scale=r['scale'],
                      centreDistanceM=round(float(np.linalg.norm(centre(i) - eye)) / 100, 1), nearestM=round(float(camd.min()) / 100, 1), farthestM=round(float(camd.max()) / 100, 1),
                      sizeM=round(float((v.max(0) - v.min(0)).max()) / 100, 1),
                      projectedBox=ob, projectedWH=[ob[2] - ob[0], ob[3] - ob[1]], visibleBox=bb, visibleWH=[bb[2] - bb[0], bb[3] - bb[1]] if bb else [0, 0],
                      visiblePx=int(vis.sum()), projectedPx=int(own.sum()), occludedShare=round(1 - vis.sum() / max(1, own.sum()), 3), litShareInFrame=round(float(lit), 3)))
names = [t['id'] for t in table]
# occlusion pairs: pixels where A is the visible owner and B's own raster lies behind it
pairs = []
for a_ in names:
    for b_ in names:
        if a_ == b_: continue
        m = (owner == ids.index(a_)) & np.isfinite(depth[b_])
        n = int(m.sum())
        if n: pairs.append(dict(front=a_, behind=b_, pixels=n, depthGapM=round(float(np.median(depth[b_][m] - depth[a_][m])) / 100, 1)))
# true 3D adjacency: minimum vertex-to-vertex distance (chunked) and bounding-box overlap
def mind(p, q):
    best = np.inf
    for s in range(0, len(p), 400): best = min(best, float(np.sqrt(((p[s:s + 400, None, :] - q[None, :, :]) ** 2).sum(-1)).min()))
    return best
adj = []
for ia in range(len(names)):
    for ib in range(ia + 1, len(names)):
        A, B = np.unique(tri[names[ia]].reshape(-1, 3), axis=0), np.unique(tri[names[ib]].reshape(-1, 3), axis=0)
        lo, hi = np.maximum(A.min(0), B.min(0)), np.minimum(A.max(0), B.max(0))
        adj.append(dict(a=names[ia], b=names[ib], vertexGapM=round(mind(A, B) / 100, 2), boxesOverlap=bool((hi > lo).all()), centreGapM=round(float(np.linalg.norm(centre(names[ia]) - centre(names[ib]))) / 100, 1)))
# validation against the real frame: projected rock silhouette (any rock) vs pixels brighter than 16 in the ROI, HUD boxes excluded
anyrock = np.isfinite(near)
hud = np.zeros_like(anyrock); hud[10:52, 15:295] = True
m = np.zeros_like(anyrock); m[y0:y1, x0:x1] = True; m &= ~hud
bright = lum > 16
iou = float((anyrock & bright & m).sum() / max(1, ((anyrock | bright) & m).sum()))
perrock = {}
for t in table:
    vis = (owner == ids.index(t['id'])) & m
    perrock[t['id']] = round(float((bright & vis).sum() / max(1, vis.sum())), 3)
res = dict(task='upper-left C00 cluster in MAIN713 approach-far', image=dict(path=str(photo), sha256=sha(photo)), camera=shot,
           layout=dict(path=str(LAYOUT), sha256=sha(LAYOUT)), nativeGeometry=dict(path=str(NATIVE), sha256=sha(NATIVE)), c00Display=dict(path=str(NOTCH), sha256=sha(NOTCH)),
           frameCheckCm=round(frameCheckCm, 4), roi=ROI, silhouetteIoUInRoi=round(iou, 3), brightShareOfVisible=perrock, instances=table, occlusion=pairs, adjacency=adj,
           scope='Native visual rock triangles of all 61 rows (C00 = published notch display). Station, ship, HUD and stars are not depth-tested. Distances in site metres from the camera eye.')
json.dump(res, open(OUT / 'cluster.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
np.savez_compressed(OUT / 'owner.npz', owner=owner, ids=np.array(json.dumps(ids)), near=np.where(np.isfinite(near), near, -1).astype(np.float32))
print('frameCheckCm', frameCheckCm, 'IoU', round(iou, 3))
for t in table: print(t['id'], t['sharedAsset'].split('_')[-1], t['layer'], 'dist', t['centreDistanceM'], 'near', t['nearestM'], 'visWH', t['visibleWH'], 'vis', t['visiblePx'], 'occl', t['occludedShare'], 'box', t['visibleBox'], 'bright', perrock[t['id']])
for p in sorted(pairs, key=lambda p: -p['pixels']): print('occl', p)
for a_ in sorted(adj, key=lambda x: x['vertexGapM'])[:20]: print('adj', a_)
