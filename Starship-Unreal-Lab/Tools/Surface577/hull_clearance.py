"""Locate real limits on inward K01 panel detail before issuing the next art scope.

Samples are conservative source-scene warnings, not continuous clearance proof
or a new runtime acceptance. No model is written or altered.
"""
import sys
from collections import defaultdict
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
from diagnose import L, A, E, module, read, write, ref


def first_hit(origin, direction, triangles, owners, maximum=20.):
    e1 = triangles[:, 1] - triangles[:, 0]
    e2 = triangles[:, 2] - triangles[:, 0]
    h = np.cross(direction, e2)
    det = np.einsum('ij,ij->i', e1, h)
    valid = np.abs(det) > 1e-9
    inv = np.zeros_like(det)
    inv[valid] = 1 / det[valid]
    s = origin - triangles[:, 0]
    u = np.einsum('ij,ij->i', s, h) * inv
    q = np.cross(s, e1)
    v = (q @ direction) * inv
    distance = np.einsum('ij,ij->i', e2, q) * inv
    ok = valid & (u >= -1e-8) & (v >= -1e-8) & (u + v <= 1 + 1e-8) & (distance > .01) & (distance <= maximum)
    if not ok.any():
        return None
    found = np.where(ok)[0][np.argmin(distance[ok])]
    return dict(part=owners[int(found)], distanceCm=float(distance[found]))


def main():
    package = A / 'ART-K01-01-exterior-refinement-v1/candidate-starboard-hull-p0'
    parser = module('k01_scope577', package / 'source/k1_fbx.py')
    manifest_path = L / 'SourceData/import-manifest.json'
    manifest = read(manifest_path)
    parts = {p['id']: p for p in manifest['parts']}
    own = parts['part_02484']
    mesh = parser.batch_models(str(package / 'fbx/part_02484.fbx'), wanted={'part_02484'})['part_02484']
    mapping = [r for r in read(package / 'data/face-map.json')['faces'] if r[3] == 'hullPaint']
    ids = np.array([r[1] for r in mapping])
    corners = mesh['starts'][:, None] + np.arange(3)
    assert np.all(mesh['sizes'] == 3)
    all_hull = mesh['V'][mesh['corners'][corners]] * [100, -100, 100] + own['origin']
    selected = all_hull[ids]
    norms = mesh['N'][corners[ids]].mean(axis=1) * [1, -1, 1]
    norms /= np.linalg.norm(norms, axis=1)[:, None]
    lo, hi = selected.min(axis=(0, 1)) - 20, selected.max(axis=(0, 1)) + 20
    nearby = [p for p in manifest['parts'] if p.get('kind') == 'visual' and p.get('fbx') and p['id'] != own['id']
        and np.all(np.array(p['boundsMin']) <= hi) and np.all(np.array(p['boundsMax']) >= lo)]
    groups = defaultdict(list)
    for p in nearby:
        groups[p['fbx']].append(p)
    triangles, owners = [all_hull], [own['id']] * len(all_hull)
    sources = [ref(manifest_path), ref(package / 'fbx/part_02484.fbx')]
    for batch, rows in groups.items():
        path = L / 'SourceData/FBX' / batch
        data = parser.batch_models(str(path), wanted={r['id'] for r in rows})
        sources.append(ref(path))
        for p in rows:
            m = data[p['id']]
            t = m['V'][m['corners'][parser.triangles(m)]] * [100, -100, 100] + p['origin']
            triangles.append(t)
            owners.extend([p['id']] * len(t))
    triangles = np.concatenate(triangles)
    # Keep a broad local query set; no conclusion is based on box overlap alone.
    local = np.all(triangles.min(axis=1) <= hi, axis=1) & np.all(triangles.max(axis=1) >= lo, axis=1)
    triangles = triangles[local]
    owners = [p for p, take in zip(owners, local) if take]
    # Known plane exercises ray direction, signed distance and maximum range.
    test = np.array([[[0, 0, 0], [10, 0, 0], [0, 10, 0]]], dtype=float)
    assert abs(first_hit(np.array([1., 1., 5.]), np.array([0., 0., -1.]), test, ['plane'])['distanceCm'] - 5) < 1e-9
    assert first_hit(np.array([1., 1., 5.]), np.array([0., 0., 1.]), test, ['plane']) is None
    # Four interior barycentric samples per source triangle. Do not call the
    # nearest sampled distance a safe depth for all points of the face.
    weights = np.array([[1/3, 1/3, 1/3], [.6, .2, .2], [.2, .6, .2], [.2, .2, .6]])
    rows = []
    for face, tri, normal in zip(ids, selected, norms):
        samples = []
        for w in weights:
            hit = first_hit(w @ tri, -normal, triangles, owners)
            samples.append(hit)
        rows.append(dict(sourceTriangle=int(face), samples=samples))
    all_hits = [h for r in rows for h in r['samples'] if h]
    limits = defaultdict(list)
    for h in all_hits:
        limits[h['part']].append(h['distanceCm'])
    summary = [dict(part=p, name=parts[p]['name'], hits=len(ds), sampledMinCm=min(ds), sampledMaxCm=max(ds))
        for p, ds in sorted(limits.items(), key=lambda item: min(item[1]))]
    result = dict(task='MAIN577', phase='engineering geometry preflight', sources=sources,
        units='ship-local UE cm = source metres * (100,-100,100) + original manifest origin',
        sourcePaintTriangles=len(ids), samplesPerTriangle=4, queryTriangles=len(triangles),
        maxInwardTraceCm=20, byHitPart=summary,
        facesWithHitWithin2cm=sum(any(h and h['distanceCm'] < 2 for h in r['samples']) for r in rows),
        facesWithHitWithin5cm=sum(any(h and h['distanceCm'] < 5 for h in r['samples']) for r in rows),
        samples=rows,
        limits=['Finite interior source-triangle samples only; no continuous swept-volume clearance claim.',
                'Neighbour geometry comes from original visual sources, conservatively retained even if hidden/replaced at runtime; candidate needs exact current affected-neighbour checks.',
                'No-hit means nothing found along this sample within 20cm, not safe depth or empty volume.',
                'Existing intersecting/embedded details are not newly approved; do not move interior or expand ship silhouette to clear them.'],
        decision='Do not authorize uniform inward bevel/recess over all 343 paint faces. Scope a few visible plate junctions after excluding local backing/trim and test the actual candidate volume.',
        modelChanged=False, newAuthorTaskIssued=False, gpuVerified=False)
    write(E / 'hull-clearance.json', result)
    print({k: result[k] for k in ('sourcePaintTriangles', 'queryTriangles', 'facesWithHitWithin2cm', 'facesWithHitWithin5cm', 'byHitPart')})


if __name__ == '__main__':
    main()
