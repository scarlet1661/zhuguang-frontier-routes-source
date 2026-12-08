"""Read-only source ownership/clearance measurement for an unworked complete hood.

CPU source rays establish a production boundary, not native visibility or visual benefit.
"""
import hashlib
import importlib.util
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
G = L.parent
A = G / 'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1'
E = L / 'Automation/Evidence/Hood588'


def load(p):
    return json.loads(p.read_text('utf-8-sig'))


def ref(p):
    return dict(path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest())


def raycast(origins, directions, triangles):
    """Two-sided first positive hit, bounded batches; no scene mutation."""
    out = np.full(len(origins), np.inf)
    ids = np.full(len(origins), -1, dtype=np.int64)
    for begin in range(0, len(origins), 128):
        o = origins[begin:begin+128, None, :]
        d = directions[begin:begin+128, None, :]
        best = np.full(len(o), np.inf)
        bi = np.full(len(o), -1, dtype=np.int64)
        for first in range(0, len(triangles), 1024):
            t = triangles[first:first+1024]
            e1, e2 = t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]
            p = np.cross(d, e2)
            det = np.sum(e1*p, axis=-1)
            valid = np.abs(det) > 1e-10
            inv = np.divide(1., det, out=np.zeros_like(det), where=valid)
            s = o-t[:, 0]
            u = np.sum(s*p, axis=-1)*inv
            q = np.cross(s, e1)
            v = np.sum(d*q, axis=-1)*inv
            hit = np.sum(e2*q, axis=-1)*inv
            ok = valid & (u >= -1e-8) & (v >= -1e-8) & (u+v <= 1+1e-8) & (hit > 1e-5)
            hit = np.where(ok, hit, np.inf)
            j = hit.argmin(axis=1)
            dist = hit[np.arange(len(o)), j]
            replace = dist < best
            best[replace], bi[replace] = dist[replace], j[replace]+first
        out[begin:begin+len(o)], ids[begin:begin+len(o)] = best, bi
    return out, ids


def main():
    destination = E / 'measurement.json'
    assert not destination.exists(), 'Reuse completed measurement instead of repeating it'
    E.mkdir(parents=True, exist_ok=True)
    source = L / 'SourceData/FBX/batch_013.fbx'
    parser = A / 'candidate-starboard-hull-p0/source/k1_fbx.py'
    spec = importlib.util.spec_from_file_location('hood588_fbx', parser)
    fbx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fbx)
    manifest_path = L / 'SourceData/import-manifest.json'
    parts = {p['id']: p for p in load(manifest_path)['parts']}
    model = fbx.batch_models(source, {'part_02463'})['part_02463']
    assert len(model['starts']) == 1222 and model['slots'] == ['mat_0239', 'mat_0237']
    triangles = model['V'][model['corners'][fbx.triangles(model)]]*[100,-100,100]+parts['part_02463']['origin']
    # Edge connectivity within the source material, not a spatial cut through a panel.
    edges = defaultdict(list)
    for fi, t in enumerate(triangles):
        verts = [tuple(np.round(v, 3)) for v in t]
        for i in range(3):
            edges[tuple(sorted((verts[i], verts[(i+1)%3])))].append(fi)
    adjacency = defaultdict(set)
    for faces in edges.values():
        for f in faces:
            adjacency[f].update(h for h in faces if model['mat'][h] == model['mat'][f])
    chosen, todo = {303}, [303]
    while todo:
        for h in adjacency[todo.pop()]-chosen:
            chosen.add(h)
            todo.append(h)
    selected = sorted(chosen)
    assert selected == list(range(303, 418)), selected
    hood = triangles[selected]
    area = np.linalg.norm(np.cross(hood[:,1]-hood[:,0], hood[:,2]-hood[:,0]), axis=1)/2
    normals = model['N'][fbx.triangles(model)][selected].mean(1)*[1,-1,1]
    normals /= np.linalg.norm(normals,axis=1)[:,None]
    planar = np.sum(normals*np.array([.477,0,.879]),axis=1) > .999
    # Neighbours whose actual source bounds enter a 30cm padded hood box.
    lo, hi = hood.min((0,1)), hood.max((0,1))
    neighbours = [p for p in parts.values() if p['fbx'] and
        np.all(np.asarray(p['boundsMax']) >= lo-30) and np.all(np.asarray(p['boundsMin']) <= hi+30)]
    batches = defaultdict(set)
    for p in neighbours:
        batches[p['fbx']].add(p['id'])
    geometry, owner, faceids, sources = [], [], [], []
    for batch, wanted in batches.items():
        path = L / 'SourceData/FBX' / batch
        sources.append(ref(path))
        for id_, m in fbx.batch_models(path, wanted).items():
            t = m['V'][m['corners'][fbx.triangles(m)]]*[100,-100,100]+parts[id_]['origin']
            geometry.extend(t)
            owner.extend([id_]*len(t))
            faceids.extend(range(len(t)))
    geometry, owner, faceids = np.asarray(geometry), np.asarray(owner), np.asarray(faceids)
    omit = (owner == 'part_02463') & np.isin(faceids, selected)
    other, other_owner, other_faces = geometry[~omit], owner[~omit], faceids[~omit]
    # Sample normals at seven barycentric positions on each broad planar triangle.
    bary = np.array([[1/3]*3,[.6,.2,.2],[.2,.6,.2],[.2,.2,.6],[.8,.1,.1],[.1,.8,.1],[.1,.1,.8]])
    pts = np.einsum('bi,tij->tbj', bary, hood[planar]).reshape(-1,3)
    inward = -np.repeat(normals[planar], len(bary), axis=0)
    distance, indices = raycast(pts+inward*.01, inward, other)
    finite = np.isfinite(distance)
    near = []
    for pid in np.unique(other_owner[indices[finite]]):
        ids = np.flatnonzero(finite & (other_owner[np.maximum(indices,0)] == pid))
        j = ids[np.argmin(distance[ids])]
        near.append(dict(part=pid, sampledMinClearanceCm=float(distance[j]+.01),
            sourcePolygon=int(other_faces[indices[j]]), point=pts[j].tolist(), samples=len(ids)))
    near.sort(key=lambda x:x['sampledMinClearanceCm'])
    # Project target bounding rectangle, then cast only pixel centers inside it.
    view = load(A/'source-nose-surface-p5/n5_views.json')['views']['front587']
    eye, fwd, up = (np.asarray(view[k],float) for k in ('eye','forward','up'))
    fwd /= np.linalg.norm(fwd); up /= np.linalg.norm(up)
    # UE ship space is left-handed: X forward, Y right, Z up.
    right = np.cross(up,fwd); right /= np.linalg.norm(right)
    focal = 640/np.tan(np.radians(view['fovH']/2))
    delta = hood.reshape(-1,3)-eye
    dep = delta@fwd
    xy = np.stack((640+(delta@right)*focal/dep,360-(delta@up)*focal/dep),axis=1)
    x0,y0 = np.floor(xy.min(0)).astype(int); x1,y1 = np.ceil(xy.max(0)).astype(int)
    xx,yy = np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5)
    d = fwd+(xx.ravel()-640)[:,None]*right/focal-(yy.ravel()-360)[:,None]*up/focal
    d /= np.linalg.norm(d,axis=1)[:,None]
    origins = np.repeat(eye[None,:],len(d),axis=0)
    dh, ih = raycast(origins,d,hood)
    valid = np.isfinite(dh)
    do, io = raycast(origins[valid],d[valid],other)
    exposed = do > dh[valid]+.01
    occluders = {}
    for pid in np.unique(other_owner[io[~exposed]]):
        occluders[pid] = int(np.sum(other_owner[io[~exposed]]==pid))
    np.savez_compressed(E/'source-measurement.npz', hoodTrianglesCm=hood, sourcePolygons=np.asarray(selected),
        planarSourcePolygons=np.asarray(selected)[planar], projectedRect=np.array([x0,y0,x1,y1]),
        targetHit=valid, neighbourUnoccluded=exposed)
    report = dict(task='MAIN588', parentGoal='MAIN577', status='source-scope-measured-not-native',
        source=sources, parser=ref(parser), manifest=ref(manifest_path),
        native=ref(L/'Content/Wayfarer/Meshes/batch_013_part_02463.uasset'),
        part='part_02463', originalTriangles=1222, originalVertices=len(model['V']),
        slots=model['slots'], uvLayers=list(model['UV']), originCm=parts['part_02463']['origin'],
        selectedPolygons=selected, componentRule='One whole edge-connected mat_0239 hood component; welded at .001cm for connectivity only.',
        hoodTriangles=len(hood), areaM2=float(area.sum()/10000), boundsCm=[lo.tolist(),hi.tolist()],
        planarPolygons=np.asarray(selected)[planar].tolist(), planarAreaM2=float(area[planar].sum()/10000),
        normalClearance=dict(method='Seven interior barycentric samples per broad planar source triangle; two-sided normal rays into existing nearby source meshes.',
            samples=len(pts), hitSamples=int(finite.sum()), nearestByPart=near,
            sampledDistanceQuantilesCm=np.quantile(distance[finite]+.01,[0,.25,.5,.75,1]).tolist(),
            limit='Sampled minima only, not a continuous deformation clearance or candidate interference proof.'),
        projection=dict(height=720, camera=view, pixelRect=[int(x0),int(y0),int(x1),int(y1)],
            projectedPixels=int(valid.sum()), unoccludedByNearbySource=int(exposed.sum()), occluders=occluders,
            limit='Only nearby source meshes; not a complete installed scene or GPU ID pass. Match actual MAIN584 ordinary image visually.'),
        protected='All other 1107 triangles including roof, brow, sides and existing dark name plate; glass, cockpit and neighbouring pieces.',
        arrays=ref(E/'source-measurement.npz'), nativeRun=False, gpuRun=False, gameChanged=False)
    destination.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps({k:report[k] for k in ('hoodTriangles','areaM2','planarPolygons','projection','normalClearance')},ensure_ascii=False))


if __name__ == '__main__':
    main()
