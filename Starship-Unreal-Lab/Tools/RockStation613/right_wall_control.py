"""CPU control for the three right-hand MAIN619 beds, in original camera coordinates."""
import json
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

from shoulder_transit import art, evidence, lab, scene


def boundary(faces):
    edges = Counter(tuple(sorted((int(a), int(b)))) for tri in faces
                    for a, b in zip(tri, np.roll(tri, -1)))
    return {edge for edge, count in edges.items() if count == 1}


def triangles_in_strip(run, vertices):
    profile = run['profile']
    first, last = run['stations']
    first_b = first
    if run['wholeLoop']:
        first = run['loopStart']['station']
        first_b = run['loopStart']['partnerStationOnTheNextProfile']
        last = first + 99
    a = (np.arange(last-first+2)+first)%100*71+profile
    b = (np.arange(len(a))+first_b)%100*71+profile+1
    costs = np.full((len(a),len(b)), np.inf)
    costs[0,0] = 0
    distances = np.square(vertices[a,None]-vertices[b]).sum(axis=2)
    for i,j in np.ndindex(costs.shape):
        if i or j:
            costs[i,j] = distances[i,j]+min(costs[i-1,j] if i else np.inf, costs[i,j-1] if j else np.inf)
    i,j = len(a)-1,len(b)-1
    triangles = []
    while i or j:
        if i and (not j or costs[i-1,j] <= costs[i,j-1]):
            triangles.append([a[i-1],a[i],b[j]])
            i -= 1
        else:
            triangles.append([a[i],b[j],b[j-1]])
            j -= 1
    return triangles[::-1]


def control_surfaces():
    package = art / 'ART-WORLD-14-belt-environment-v1/candidate-rim-p0'
    report = json.loads((package / 'data/build-report.json').read_bytes())
    stock = json.loads((evidence / 'Bench706/north-wall710-review.json').read_bytes())['basis']['foundation574/rock00']
    raw = Path(stock['file'])
    model = package / report['candidate']['fbx']
    assert np.array_equal(scene.loadfbx(raw, stock['sha256']), scene.loadfbx(model, report['candidate']['sha256']))
    source = lab.parent / report['source']['path']
    base = scene.loadfbx(source, report['source']['sha256'])
    tree = scene.K.read(str(model))
    geo = next(n for n in tree['top'] if n.name == 'Objects').one('Geometry')
    vertices = np.asarray(scene.K.value(geo.one('Vertices').props[0])).reshape(-1, 3)[:, [1, 0, 2]] / 100
    ids = np.asarray(scene.K.value(geo.one('PolygonVertexIndex').props[0])).reshape(-1, 3)
    ids = np.where(ids < 0, -1-ids, ids)
    blocks = report['beds']['blocks']
    targets = {'R-under-63', 'R-under-64', 'R-under-65'}
    mask = np.isin(ids, [v['id'] for v in report['beds']['vertices'] if blocks[v['block']]['name'] in targets]).any(axis=1)
    originals = np.flatnonzero(mask[:len(base)])
    assert mask.sum() == sum(b['trianglesNow'] for b in blocks if b['name'] in targets)
    assert len(originals) == sum(b['oldTrianglesReplaced'] for b in blocks if b['name'] in targets)
    # Replay the archived, re-stitched strip topology immediately before the undercuts.
    old_tree = scene.K.read(str(source))
    old_geo = next(n for n in old_tree['top'] if n.name == 'Objects').one('Geometry')
    old_ids = np.asarray(scene.K.value(old_geo.one('PolygonVertexIndex').props[0])).reshape(-1,3)
    stage_one = np.where(old_ids < 0, -1-old_ids, old_ids)
    for run in report['runs']:
        indices = run['ordinals']
        if not mask[indices].any():
            continue
        repaired = np.array(triangles_in_strip(run, vertices))
        outside = ~mask[indices]
        assert np.array_equal(np.sort(repaired[outside],axis=1), np.sort(ids[indices][outside],axis=1))
        stage_one[indices] = repaired
    replaced = stage_one[originals]
    assert boundary(ids[mask]) == boundary(replaced)
    common = vertices[ids[~mask]]
    return stock, common, vertices[ids[mask]], vertices[replaced], len(boundary(replaced))


def main():
    stock, common, current, restored, edge_count = control_surfaces()
    folder = evidence / 'DriftCut719/right-wall/undercut-control'
    folder.mkdir(exist_ok=True)
    result = dict(stockSHA=stock['sha256'], retainedFaces=len(common), existingPatchFaces=len(current),
                  restoredPatchFaces=len(restored), sharedBoundaryEdges=edge_count, views={},
                  method='Triangle-centre-sampled CPU clay projection of mother rock only; two-sided diffuse, flat normals, constant light; no Shipping shadow or texture simulation.')
    sun = np.array([.9254165784, -.1631759112, .3420201433])
    for name, cam in scene.cameras().items():
        olddepth, _, oldface = scene.raster(cam, [common])
        images, depths = [], []
        for label, part in [('installed', current), ('restored', restored)]:
            depth, _, face = scene.raster(cam, [part])
            wins = depth < olddepth
            depths.append(np.minimum(depth, olddepth))
            rgb = np.full(oldface.shape, 10, dtype=np.uint8)
            for mesh, indices, visible in [(common, oldface, oldface >= 0), (part, face, wins)]:
                n = np.cross(mesh[:,1]-mesh[:,0], mesh[:,2]-mesh[:,0])
                n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
                n[((cam['eye']-mesh[:,0])*n).sum(axis=1)<0] *= -1
                rgb[visible] = (46+143*np.maximum(0, n@sun))[indices[visible]]
            images.append(rgb)
            if name == 'approach-far':
                Image.fromarray(rgb).save(folder / f'{name}-{label}.png')
        delta = images[1].astype(int)-images[0]
        ys, xs = np.where(delta != 0)
        result['views'][name] = dict(changedPixels=len(xs), silhouettePixels=int(np.sum(np.isfinite(depths[0]) != np.isfinite(depths[1]))),
            changedBox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None,
            changedOver12=int((abs(delta)>12).sum()), shadesAtFarMarks=[[int(im[y,868]) for im in images] for y in (145,162,178)] if name=='approach-far' else [])
    print(json.dumps(result))
    (folder/'control.json').write_text(json.dumps(result, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
