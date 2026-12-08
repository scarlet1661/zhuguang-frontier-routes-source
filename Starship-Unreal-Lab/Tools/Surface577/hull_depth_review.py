"""Continuous triangle/prism separation for a bounded future panel-recess volume.

This is a source-scene feasibility check, not authorization to change every
clear face, nor a substitute for checking the actual future candidate.
"""
import sys
from collections import defaultdict
import numpy as np

sys.dont_write_bytecode = True
from diagnose import L, A, E, module, read, write, ref


def overlap(prism, triangles, epsilon=.001):
    """Separating-axis test: convex triangular prism against each triangle.

    All face normals and edge cross-products are included. Epsilon is in cm
    after normalising axes; touching remains a conservative overlap.
    """
    edges = np.concatenate([np.roll(prism[:3], -1, axis=0) - prism[:3],
                            np.roll(prism[3:], -1, axis=0) - prism[3:], prism[3:] - prism[:3]])
    faces = [(0, 1, 2), (3, 5, 4), (0, 3, 4), (1, 4, 5), (2, 5, 3)]
    normals = np.array([np.cross(prism[b] - prism[a], prism[c] - prism[a]) for a, b, c in faces])
    result = []
    for tri in triangles:
        tri_edges = np.roll(tri, -1, axis=0) - tri
        axes = np.concatenate([normals, np.cross(tri_edges[0], tri_edges[1])[None],
                               np.cross(edges[:, None], tri_edges[None]).reshape(-1, 3)])
        lengths = np.linalg.norm(axes, axis=1)
        axes = axes[lengths > 1e-9] / lengths[lengths > 1e-9, None]
        p, t = prism @ axes.T, tri @ axes.T
        separate = (p.max(axis=0) < t.min(axis=0) - epsilon) | (t.max(axis=0) < p.min(axis=0) - epsilon)
        result.append(not separate.any())
    return np.array(result, dtype=bool)


def main(depth):
    # Known prism: z 0..2, x>=0, y>=0, x+y<=10. Include a triangle whose
    # vertices all lie outside but whose interior slices through the prism.
    test = np.array([[0, 0, 0], [10, 0, 0], [0, 10, 0], [0, 0, 2], [10, 0, 2], [0, 10, 2]], dtype=float)
    trials = np.array([[[-10, -10, 1], [30, -10, 1], [-10, 30, 1]],
                       [[1, 1, 3], [2, 1, 3], [1, 2, 3]],
                       [[9, 9, 1], [11, 9, 1], [9, 11, 1]]], dtype=float)
    assert overlap(test, trials).tolist() == [True, False, False]
    package = A / 'ART-K01-01-exterior-refinement-v1/candidate-starboard-hull-p0'
    parser = module('panel_fbx577', package / 'source/k1_fbx.py')
    manifest = read(L / 'SourceData/import-manifest.json')
    own = next(p for p in manifest['parts'] if p['id'] == 'part_02484')
    fbx = package / 'fbx/part_02484.fbx'
    mesh = parser.batch_models(str(fbx), wanted={own['id']})[own['id']]
    rows = [r for r in read(package / 'data/face-map.json')['faces'] if r[3] == 'hullPaint']
    ids = np.array([r[1] for r in rows])
    corners = mesh['starts'][ids, None] + np.arange(3)
    selected = mesh['V'][mesh['corners'][corners]] * [100, -100, 100] + own['origin']
    normals = mesh['N'][corners].mean(axis=1) * [1, -1, 1]
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    # Only the already identified upper panel; no new geometry is produced.
    approved=set(read(E / "hull-scope.json")["components"][0]["sourceTriangles"])
    keep=np.array([int(i) in approved for i in ids]);ids,selected,normals=ids[keep],selected[keep],normals[keep]
    lo, hi = selected.min(axis=(0, 1)) - depth, selected.max(axis=(0, 1)) + depth
    nearby = [p for p in manifest['parts'] if p.get('kind') == 'visual' and p.get('fbx') and p['id'] != own['id']
              and np.all(np.array(p['boundsMin']) <= hi) and np.all(np.array(p['boundsMax']) >= lo)]
    groups = defaultdict(list)
    for p in nearby:
        groups[p['fbx']].append(p)
    sources = [ref(fbx), ref(L / 'SourceData/import-manifest.json')]
    triangles, owners = [], []
    for batch, parts in groups.items():
        path = L / 'SourceData/FBX' / batch
        models = parser.batch_models(str(path), wanted={p['id'] for p in parts})
        sources.append(ref(path))
        for p in parts:
            m = models[p['id']]
            t = m['V'][m['corners'][parser.triangles(m)]] * [100, -100, 100] + p['origin']
            triangles.append(t)
            owners.extend([p['id']] * len(t))
    triangles, owners = np.concatenate(triangles), np.array(owners)
    tl, th = triangles.min(axis=1), triangles.max(axis=1)
    checks = []
    for face, tri, normal in zip(ids, selected, normals):
        if np.linalg.norm(np.cross(tri[1] - tri[0], tri[2] - tri[0])) < 1e-6:
            checks.append(dict(sourceTriangle=int(face), verdict='exclude-degenerate-source-face', hits=[]))
            continue
        prism = np.concatenate([tri, tri - depth * normal])
        candidates = np.all(tl <= prism.max(axis=0) + .001, axis=1) & np.all(th >= prism.min(axis=0) - .001, axis=1)
        hits = sorted(set(owners[candidates][overlap(prism, triangles[candidates])].tolist()))
        checks.append(dict(sourceTriangle=int(face), verdict='exclude-neighbour-overlap' if hits else 'no-source-neighbour-overlap', hits=hits))
    blocked = [r for r in checks if r['verdict'] != 'no-source-neighbour-overlap']
    clear = [r['sourceTriangle'] for r in checks if r['verdict'] == 'no-source-neighbour-overlap']
    report = dict(task='MAIN577', sources=sources, tool=ref(__import__('pathlib').Path(__file__)),
        testedInwardDepthCm=depth, triangleCount=len(checks), closedPrisms=True, method='Convex prism / triangle SAT, all face and cross-edge axes, conservative touch tolerance .001cm',
        excluded=blocked, sourceNeighbourClearFaces=clear,
        limitations=['Every prism uses the source triangle and its mean imported corner normal translated by the specified tested depth. It does not allow arbitrary displacement or changing the outer silhouette.',
                     'Conservative original visual neighbours are included; actual runtime replacements may reduce or alter exclusion but cannot be assumed absent.',
                     'No-hit is only against these neighbouring source parts. Candidate must also preserve hull continuity, boundaries, self-separation, glass, markings, interiors and exact current bounds.',
                     'This is an engineering feasibility input, not a task to remodel all clear faces. Choose visible panel junctions as one coherent sample.'],
        modelChanged=False, authorScopeReleased=False, gpuVerified=False)
    write(E / f'hull-depth-{int(depth)}cm.json', report)
    print(dict(depthCm=depth, sourceFaces=len(checks), excluded=len(blocked), sourceNeighbourClear=len(clear),
               exclusionsByPart={p:sum(p in r['hits'] for r in blocked) for p in sorted({p for r in blocked for p in r['hits']})}))


if __name__ == '__main__':
    for depth in (8.0, 12.0):main(depth)
