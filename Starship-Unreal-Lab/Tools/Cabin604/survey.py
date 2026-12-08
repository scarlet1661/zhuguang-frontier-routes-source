"""Identify original cabin surfaces at existing MAIN603 camera pixels. Read-only inputs."""
from pathlib import Path
import functools
import hashlib
import importlib.util
import json
import math
import numpy as np

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
OUT = LAB / 'Automation/Evidence/Cabin604'
OUT.mkdir(parents=True, exist_ok=True)
INPUTS = {}


def record(path):
    path = Path(path)
    INPUTS[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def load(path):
    b = record(path).read_bytes()
    return json.loads(b.decode('utf-16' if b.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'))


def unit(v):
    return v / np.linalg.norm(v)


def intersects_box(a, direction, lo, hi, limit=700):
    near, far = 0., limit
    for k in range(3):
        if abs(direction[k]) < 1e-12:
            if a[k] < lo[k] or a[k] > hi[k]:
                return False
        else:
            p, q = sorted(((lo[k] - a[k]) / direction[k], (hi[k] - a[k]) / direction[k]))
            near, far = max(near, p), min(far, q)
    return near <= far


def hits(origin, direction, tris):
    e1, e2 = tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    pv = np.cross(direction, e2)
    det = np.einsum('ij,ij->i', e1, pv)
    valid = abs(det) > 1e-10
    inv = np.divide(1., det, out=np.zeros_like(det), where=valid)
    tv = origin - tris[:, 0]
    u = np.einsum('ij,ij->i', tv, pv) * inv
    q = np.cross(tv, e1)
    v = np.einsum('j,ij->i', direction, q) * inv
    d = np.einsum('ij,ij->i', e2, q) * inv
    ok = valid & (u >= -1e-8) & (v >= -1e-8) & (u + v <= 1 + 1e-8) & (d > .001) & (d < 700)
    return [(int(i), float(d[i])) for i in np.where(ok)[0]]


manifest = load(LAB / 'SourceData/import-manifest.json')
parts = {p['id']: p for p in manifest['parts']}
materials = {m['id']: m for m in manifest['materials']}
bindings = load(LAB / 'SourceData/runtime-bindings.json')
actors = {p['actor']: p for p in bindings['actors']}
parser = record(ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-02-cockpit-equipment-v1/staging-p1/source/fbx_raw.py')
spec = importlib.util.spec_from_file_location('cabin604_raw', parser)
raw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(raw)
parse = raw.parse_fbx


@functools.lru_cache(maxsize=32)
def cached(path):
    return parse(record(path))


raw.parse_fbx = cached


@functools.lru_cache(maxsize=None)
def mesh(pid):
    p = parts[pid]
    m = raw.model_mesh(LAB / 'SourceData/FBX' / p['fbx'], pid)
    vertices = np.array(m['vertices']) * [100, -100, 100] + p['origin']
    triangles = vertices[np.array(m['polygons'], dtype=int)]
    return m, triangles


image = record(LAB / 'Automation/Evidence/Console603/terminal/shipping/720/left-after.png')
phase = load(image.parent / 'phase-108.json')
assert phase['passed'] and phase['presentationMetrics']['passed']
sample = next(x for x in phase['presentationMetrics']['samples'] if x['file'] == image.name)
observer = record(LAB / 'Tools/Console603/observer.inl')
assert '{725,0,187},{810,-128,112}' in observer.read_text(encoding='utf-8-sig')
eye = np.array([725., 0., 187.])
forward = unit(np.array([810., -128., 112.]) - eye)
right = unit(np.cross([0., 0., 1.], forward))
up = np.cross(forward, right)
focal = 1280 / (2 * math.tan(math.radians(76 / 2)))
points = [(150, 150), (200, 230), (200, 280), (320, 220), (400, 220), (440, 290),
          (480, 320), (320, 350), (330, 400), (480, 520), (600, 570), (900, 500),
          (180, 520), (260, 600), (600, 250), (100, 380)]
eligible = [p for p in parts.values() if p['kind'] == 'visual' and p.get('fbx')
            and p['id'] in actors and not any(materials[s]['transparent'] for s in p['slots'])]
rows = []
for px, py in points:
    ray = unit(forward + right * ((px - 640) / focal) + up * ((360 - py) / focal))
    found = []
    for p in eligible:
        if not intersects_box(eye, ray, p['boundsMin'], p['boundsMax']):
            continue
        m, triangles = mesh(p['id'])
        for index, distance in hits(eye, ray, triangles):
            tri = triangles[index]
            n = unit(np.cross(tri[1] - tri[0], tri[2] - tri[0]))
            found.append(dict(id=p['id'], name=p['name'], face=index, distanceCm=distance,
                              pointCm=(eye + ray * distance).tolist(), faceNormal=n.tolist()))
    rows.append(dict(pixel=[px, py], nearest=sorted(found, key=lambda h: h['distanceCm'])[:4]))

ids = sorted({r['nearest'][0]['id'] for r in rows if r['nearest']})
scope = []
for pid in ids:
    p = parts[pid]
    m, triangles = mesh(pid)
    asset = LAB / 'Content/Wayfarer/Meshes' / (Path(p['fbx']).stem + '_' + pid + '.uasset')
    scope.append(dict(**p, runtime=actors[pid], native=dict(path=str(asset), sha256=INPUTS.get(str(record(asset))) if asset.exists() else None),
                      uniqueVertices=len(set(map(tuple, triangles.reshape(-1, 3)))),
                      sourceSHA256=INPUTS[str(LAB / 'SourceData/FBX' / p['fbx'])]))
report = dict(task='MAIN604', method='CPU rays at existing ordinary MAIN603 pixels into original opaque visual FBX, double-sided; original component bounds broadphase.',
              camera=dict(eyeCm=eye.tolist(), targetCm=[810, -128, 112], horizontalFov=76, size=[1280,720], originalSample=sample),
              sourceImage=str(image), pixels=rows, firstHitParts=scope, inputHashes=INPUTS,
              limits=['Original geometry only: 600/602/603 replaced equipment is not modeled by this survey.',
                      'Transparent objects are skipped; this is owner identification, not new native occlusion or shadow acceptance.',
                      'Current runtime selector/asset usage must be checked before defining an author replacement.'],
              gameFilesChanged=False, personalSaveAccessed=False, gpuUsed=False)
(OUT / 'source-survey.json').write_bytes(json.dumps(report, ensure_ascii=False, indent=2).encode('utf-8'))
for r in rows:
    print(r['pixel'], [(h['id'], h['name'], h['face'], round(h['distanceCm'], 2)) for h in r['nearest'][:2]])
