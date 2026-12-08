"""CPU camera/contact preflight for the three approved views, not a visual acceptance.

Uses the frozen installed geometry. No Unreal launch, author-source edits, save access,
or test of transactions. The resulting plan is consumed by the later paired capture.
"""
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/Station559'
C = L / 'Docs/ArtContracts/ART-WORLD-09-outer-hub-interior-main559.json'
P0 = L.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-05-station-interior-v1/staging-p0'
READER = L.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-08-haven-hangar-v1/candidate-wall-p0/source/k6_fbxio.py'


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode())


def place(points, row):
    axes = np.column_stack([row[k] for k in ('xAxisUe', 'yAxisUe', 'zAxisUe')])
    return np.asarray(points) @ axes.T + row['locationUeCm']


def camera_basis(view):
    eye = np.asarray(view['eyeUeCm'], dtype=float)
    forward = np.asarray(view['targetUeCm'], dtype=float) - eye
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0., 0., 1.])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    return eye, forward, right, up


def intersect(origin, directions, triangles):
    """Nearest two-sided triangle, positive world distance; no backface shortcut."""
    distance = np.full(len(directions), np.inf)
    owners = np.full(len(directions), -1, dtype=int)
    for i, tri in enumerate(triangles):
        e1, e2 = tri[1] - tri[0], tri[2] - tri[0]
        h = np.cross(directions, e2)
        det = h @ e1
        valid = np.abs(det) > 1e-9
        inv = np.divide(1., det, out=np.zeros_like(det), where=valid)
        s = origin - tri[0]
        u = (h @ s) * inv
        q = np.cross(s, e1)
        v = (directions @ q) * inv
        t = (e2 @ q) * inv
        hit = valid & (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1.0000001) & (t > 1e-5) & (t < distance)
        distance[hit], owners[hit] = t[hit], i
    return distance, owners


def main():
    c = read(C)
    assembly = read(L / 'Content/Station434/Data/assembly.json')
    assert assembly == read(L / 'Automation/Evidence/Station434/assets/assembly.json')
    author = read(P0 / 'data/assembly.json')
    manifest = read(P0 / 'manifest.json')
    spec = importlib.util.spec_from_file_location('station559_frozen_reader', READER)
    fbx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fbx)
    pieces = {p['piece']: p for p in author['pieces']}
    instances = {p['id']: p for p in author['instances']}
    cache, hashes, all_triangles, triangle_owners = {}, {}, [], []
    witness_error = 0.
    for row in assembly['pieces']:
        name = Path(row['asset']).name
        piece = pieces[name]
        source = P0 / piece['fbx']
        if name not in cache:
            assert sha(source) == manifest['fbx'][source.name]
            hashes[str(source)] = sha(source)
            doc = fbx.read(source)
            objects = next(n for n in doc['top'] if n.name == 'Objects')
            geometries = [n for n in objects.kids if n.name == 'Geometry']
            assert len(geometries) == 1, source
            g = geometries[0]
            verts = fbx.value(g.one('Vertices').props[0]).reshape(-1, 3)[:, [1, 0, 2]]
            indices = fbx.value(g.one('PolygonVertexIndex').props[0])
            faces, face = [], []
            for index in indices:
                face.append(int(index if index >= 0 else -index-1))
                if index < 0:
                    faces.extend([[face[0], face[j], face[j+1]] for j in range(1, len(face)-1)])
                    face = []
            assert not face and len(faces) == piece['triangles']
            assert np.allclose([verts.min(0), verts.max(0)], piece['boundsPieceLocalUeCm'], atol=1e-5, rtol=0)
            first = next(x for x in author['instances'] if x['piece'] == name)
            for w in piece['axisWitnesses']:
                local = np.asarray(w['rawFbxCm'])[[1, 0, 2]]
                witness_error = max(witness_error, float(np.max(np.abs(place(local, first)-w['siteUeCmOfFirstInstance']))))
            cache[name] = verts, np.asarray(faces)
        verts, faces = cache[name]
        points = place(verts, row)
        assert np.allclose([points.min(0), points.max(0)], instances[row['id']]['boundsUeCm'], atol=1e-5, rtol=0)
        all_triangles.extend(points[faces])
        triangle_owners.extend([row['id']] * len(faces))
    assert witness_error < 1e-5
    triangles, owners = np.asarray(all_triangles), np.asarray(triangle_owners)
    cameras = []
    main_ids = {p['id'] for p in c['main']['parts']}
    sign_ids = {p['id'] for p in c['backup']['parts']}
    for view in c['acceptance']['cameras']:
        eye, forward, right, up = camera_basis(view)
        nearest_contact = min(float(np.linalg.norm(np.maximum(np.maximum(np.asarray(x['min'])-eye, eye-np.asarray(x['max'])), 0))) for x in assembly['contacts'])
        assert nearest_contact > 12, (view['id'], 'eye in/near existing contact geometry', nearest_contact)
        # A small ray grid estimates framing only; it does not predict readability or lighting.
        width, height = 160, 90
        x = (np.arange(width)+.5)*2/width-1
        y = 1-(np.arange(height)+.5)*2/height
        xx, yy = np.meshgrid(x, y)
        extent = math.tan(math.radians(view['horizontalFov'])*.5)
        rays = forward + xx.reshape(-1, 1)*extent*right + yy.reshape(-1, 1)*extent*height/width*up
        rays /= np.linalg.norm(rays, axis=1)[:, None]
        _, hit = intersect(eye, rays, triangles)
        ids, counts = np.unique(owners[hit[hit >= 0]], return_counts=True)
        occupied = {i: int(n) for i, n in zip(ids, counts)}
        main_coverage = sum(n for i, n in occupied.items() if i in main_ids)/len(hit)
        assert main_coverage > 0, (view['id'], 'approved view sees none of the changed geometry')
        cameras.append(dict(view, minimumContactDistanceCm=nearest_contact, sampledMainCoverage=main_coverage,
                            visibleInstanceSamples=occupied, signSamples={i: occupied.get(i, 0) for i in sorted(sign_ids)}))
    service_rays = []
    for sid, eye, target, normal in [
        ('station_trade', [-316,10750,-5], [-316,10901,-65], [0,-1,0]),
        ('station_supply', [850,10500,-5], [997,10500,0], [-1,0,0])]:
        eye, target, normal = np.asarray(eye, float), np.asarray(target, float), np.asarray(normal, float)
        delta = target-eye
        distance = float(np.linalg.norm(delta))
        facing = float(np.dot((eye-target)/distance, normal))
        assert distance <= 220 and facing > .05
        d, hit = intersect(eye, np.asarray([delta/distance]), triangles)
        service_rays.append(dict(id=sid, eyeUeCm=eye.tolist(), targetUeCm=target.tolist(), distanceCm=distance,
                                 correctSide=facing, firstVisualHit=owners[hit[0]] if hit[0]>=0 else None,
                                 firstVisualHitDistanceCm=float(d[0]) if hit[0]>=0 else None,
                                 nativeInteractionStillRequired=True))
    states = [v['id']+'-'+side for v in cameras for side in ('before','after')]
    result = dict(task='MAIN559', passed=True, kind='CPU capture preparation, not game acceptance',
                  contractSHA256=sha(C), readerSHA256=sha(READER), sourceHashes=hashes,
                  runtimeAssemblySHA256=sha(L/'Content/Station434/Data/assembly.json'),
                  axisWitnessMaximumErrorCm=witness_error, cameras=cameras, serviceRays=service_rays,
                  sourceInstanceCount=24, sourceContactCount=34, camerasInsideContactGeometry=False,
                  captures=[dict(height=h,state=s) for h in (720,1080) for s in states],
                  frameRule='Use actual StationInterior root transform once; fixed floor offset, controls and FOV within each pair.',
                  pairInvariants=['camera','rotation','fov','exposure','state','component poses','lights','contacts'],
                  limitations=['160x90 sampled interior framing, not visibility/readability proof.',
                               'Exterior shell, spacecraft, sky and lights excluded from CPU rays; ordinary client remains authoritative.',
                               'Visible triangle ray hit is not the runtime interaction/collision query.'],
                  gpuUsed=False, unrealStarted=False, installed=False, personalSaveAccessed=False)
    assert len(result['captures']) == c['acceptance']['captureBudget']['maxOriginals'] == 12
    write(E/'capture-preflight.json',result)
    print(json.dumps(dict(passed=True, cameras=[dict(id=x['id'],mainCoverage=x['sampledMainCoverage'],signs=x['signSamples']) for x in cameras],serviceRays=service_rays),ensure_ascii=False))


if __name__ == '__main__':
    main()
