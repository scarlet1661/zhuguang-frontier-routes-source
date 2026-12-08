"""Read-only MAIN610 FBX check. Results describe geometry, never release approval."""
import argparse
from collections import Counter
from pathlib import Path
import numpy as np

from compare_rock_relief import mesh_delta, sample_region
from diagnose import L, read, ref, sha, write


def corner_key(mesh, index):
    # A cyclic reindex keeps winding. A flipped triangle has a different key.
    attributes = np.column_stack((mesh['triangles'][index], mesh['normals'][index], mesh['uv'][index]))
    corners = tuple(map(tuple, attributes))
    return int(mesh['slots'][index]), min(corners, corners[1:] + corners[:1], corners[2:] + corners[:2])


def verify(candidate):
    contract = read(L / 'Docs/ArtContracts/ART-WORLD-14-approach-scarp-main610.json')
    scope_path = Path(contract['scope']['path'])
    assert sha(scope_path) == contract['scope']['sha256'], 'MAIN610 editing boundary changed'
    scope = read(scope_path)
    source = Path(scope['source']['path'])
    assert sha(source) == scope['source']['sha256'], 'MAIN578 baseline changed'
    source_doc, new_doc = [mesh_delta.k.read(p) for p in (source, candidate)]
    old, new = [mesh_delta.arrays(doc) for doc in (source_doc, new_doc)]
    for doc in (source_doc, new_doc):
        assert sum(n.name == 'GlobalSettings' for n in doc['top']) == 1
    settings = [mesh_delta.fingerprint(next(n for n in doc['top'] if n.name == 'GlobalSettings'))
                for doc in (source_doc, new_doc)]
    assert settings[0] == settings[1], 'FBX units or axes changed'
    assert [mesh_delta.fingerprint(n) for n in new['objects'].find('Model')] == [
        mesh_delta.fingerprint(n) for n in old['objects'].find('Model')], 'FBX model transform changed'
    assert new['names'] == old['names'] and len(new['objects'].find('Geometry')) == 1, 'Mesh or slots changed'
    assert len(new['indices']) <= contract['budgets']['lod0TrianglesMax'], 'Triangle budget'
    for op in (np.min, np.max):
        assert np.allclose(op(new['vertices'], axis=0), op(old['vertices'], axis=0), atol=1e-5, rtol=0), 'Bounds changed'
    selected = {i for lo, hi in scope['faceRangesInclusive'] for i in range(lo, hi+1)}
    remaining = Counter(corner_key(new, i) for i in range(len(new['indices'])))
    for i in range(len(old['indices'])):
        if i in selected:
            continue
        key = corner_key(old, i)
        assert remaining[key], f'Protected source face {i}: position, winding, normal, UV or material changed'
        remaining[key] -= 1
    assert (new['slots'] == 1).sum() == (old['slots'] == 1).sum(), 'New geometry in the protected cut slot'
    tri = new['indices']
    edges = np.concatenate((tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]))
    undirected, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    assert np.all(counts == 2) and len(np.unique(edges, axis=0)) == len(edges), 'Nonmanifold edge or reversed seam'
    positions = new['vertices']
    edge_points = {tuple(sorted((tuple(positions[i]), tuple(positions[j])))) for i, j in undirected}
    for i, j in scope['lockedBoundaryEdges']:
        edge = tuple(sorted((tuple(old['vertices'][i]), tuple(old['vertices'][j]))))
        assert edge in edge_points, f'Source boundary edge {i}-{j} moved or split'
    view = next(v for v in scope['cameras'] if v['view'] == 'near-exterior-after')
    focal = 640 / np.tan(np.deg2rad(view['horizontalFov'] / 2))
    lo, hi = np.array(scope['approachBounds720'])
    rect = (*np.floor(lo).astype(int), *np.ceil(hi).astype(int))
    sun = np.array(read(L / 'Automation/Evidence/Surface577/views.json')['sunSite'])
    before, after = [sample_region(m, np.array(view['eyeCm']), np.array(view['basis']), focal, rect, sun)[0]
                     for m in (old, new)]
    assert np.all(np.isfinite(before)) and np.all(np.isfinite(after)), 'New opening or projection mismatch'
    delta = after - before
    assert delta.min() >= -.01, 'Rock moved toward the approach camera outside the original front surface'
    assert delta.max() > .1, 'No measurable geometric relief; colour or retessellation alone is insufficient'
    y, x = np.unravel_index(delta.argmax(), delta.shape)
    return dict(source=ref(source), candidate=ref(candidate), protectedFaces=scope['protectedSourceTriangles'],
                lockedEdges=len(scope['lockedBoundaryEdges']), triangles=len(tri),
                largestDepthChangeCm=float(delta[y, x]), approachWitnessPixel=[int(x + rect[0]), int(y + rect[1])],
                scope='Face attributes, original boundary, manifold, bounds and sampled camera-facing depth only. Interior intersections, full clearance, cooked collision and visual benefit need separate review.',
                cpuGeometryPassed=True, unrealVerified=False, gpuVerified=False, installed=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fbx', type=Path)
    args = parser.parse_args()
    report = verify(args.fbx)
    out = L / 'Automation/Evidence/Scarp610' / ('geometry-' + report['candidate']['sha256'][:12] + '.json')
    write(out, report)
    print(out)
