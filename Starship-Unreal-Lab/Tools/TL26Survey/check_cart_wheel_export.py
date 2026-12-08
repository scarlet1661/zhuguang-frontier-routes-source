"""Independent Blender FBX readback and sampled fork, frame and floor interference check."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

LAB = Path(__file__).resolve().parents[2]
ART = LAB.parent / 'Starship-Interior/artifacts/gameplay-art'
sys.path.insert(0, str(ART / 'ART-WORLD-02-near-stations-v1/source-p1'))
import fbx_raw as raw
import w02m_fbxread

BASE = ART / 'ART-SHIP-TL26-survey-v1'
INPUT = BASE / 'engineering-cart-roll-input'
PACK = BASE / 'candidate-cart-wheel-handoff'
OUT = LAB / 'Automation/WorkRelay/orders/ZG-TL26-CART-WHEEL-EXPORT-R1/geometry-check.json'
pieces = np.load(INPUT / 'pieces_roll.npz')
offset = np.r_[0, pieces['n'].cumsum()]
timeline = np.load(INPUT / 'roll_frames.npz')
frames = dict(zip(timeline['parts'].tolist(), timeline['M'].swapaxes(0, 1)))
castors = json.loads((INPUT / 'split.json').read_bytes())['castors']
report = {'files': {}, 'sampledPoses': len(timeline['t']), 'wheels': {}}


def authored(part):
    faces = np.flatnonzero(pieces['part'] == part)
    return [(pieces['pts'][offset[i]:offset[i+1]], str(pieces['piece'][i])) for i in faces]


def fingerprint(points):
    return tuple(sorted(map(tuple, np.round(points * 1000).astype(int))))


def exported(name):
    path = PACK / 'fbx' / (name + '.fbx')
    meta = w02m_fbxread.read(str(path))
    assert meta['models'] == [name] and meta['materials'] == ['MI_TL26_Surface']
    assert meta['unitScale'] == 1 and meta['uvLayers'] == ['UVMap', 'UV1']
    assert np.allclose(meta['lcl']['Lcl Rotation'], [0, 0, 180], atol=1e-4)
    objects = raw.find(raw.parse_fbx(str(path)), 'Objects')[0][2]
    geometry, = raw.find(objects, 'Geometry')
    idx = raw.find(geometry[2], 'PolygonVertexIndex')[0][1][0]
    verts = meta['V'] * [1, -1, 1]
    faces, face = [], []
    for vertex in idx:
        face.append(vertex if vertex >= 0 else ~vertex)
        if vertex < 0:
            faces.append(face)
            face = []
    labels = {fingerprint(p): label for p, label in authored(name)}
    keys = [fingerprint(verts[f]) for f in faces]
    assert Counter(keys) == Counter(fingerprint(p) for p, _ in authored(name)), name
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 0.01
    bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False)
    obj, = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    assert obj.name == name and [m.name for m in obj.data.materials] == ['MI_TL26_Surface']
    obj.data.calc_loop_triangles()
    assert len(obj.data.loop_triangles) == sum(len(f)-2 for f in faces)
    report['files'][name] = {'triangles': len(obj.data.loop_triangles), 'polygons': len(faces),
                             'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    return verts, faces, [labels[key] for key in keys]


def posed(vertices, matrix):
    return vertices @ matrix[:3, :3].T + matrix[:3, 3]


def soup(part):
    polygons = [p for p, _ in authored(part)]
    start = 0
    faces = []
    for p in polygons:
        faces.append(list(range(start, start + len(p))))
        start += len(p)
    return np.concatenate(polygons), faces


meshes = {n: exported(n) for c in castors.values() for n in (c['wheel'], c['fork'])}
body_parts = {n: soup(n) for n in frames if n.startswith('SM_TL26_') and n not in meshes}
for fork, c in castors.items():
    wheel = c['wheel']
    fv, ff, labels = meshes[fork]
    wv, wf, _ = meshes[wheel]
    contacts = defaultdict(list)
    floor = []
    for i, mw in enumerate(frames[wheel]):
        w = posed(wv, mw)
        wmin, wmax = w.min(0), w.max(0)
        floor.append(float(wmin[2]))
        wt = BVHTree.FromPolygons(w, wf)
        f = posed(fv, frames[fork][i])
        pairs = wt.overlap(BVHTree.FromPolygons(f, ff))
        for label in {labels[fi] for _, fi in pairs}:
            contacts[label].append(i)
        for name, (bv, bf) in body_parts.items():
            b = posed(bv, frames[name][i])
            if np.any(b.max(0) < wmin) or np.any(b.min(0) > wmax):
                continue
            if wt.overlap(BVHTree.FromPolygons(b, bf)):
                contacts[name].append(i)
    report['wheels'][wheel] = {'lowestTreadCm': [min(floor), max(floor)],
                              'floorPenetrationPoses': sum(v < 0 for v in floor),
                              'contacts': {name: {'count': len(ids), 'first': ids[0], 'last': ids[-1]}
                                           for name, ids in contacts.items()}}
report['scope'] = '448 authored sample poses, surface intersections; fork axle contacts listed separately. Not continuous physics.'
OUT.write_text(json.dumps(report, indent=2), encoding='utf-8')
print('CART_WHEEL_IMPORT_AND_SWEEP', OUT, report['wheels'], flush=True)
