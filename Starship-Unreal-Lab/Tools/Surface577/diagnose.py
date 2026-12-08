"""Read-only, source-space diagnosis for MAIN577; reuse MAIN576 native captures.

This measures UV density and camera scale. It is not a new visual acceptance.
No source FBX, texture, game asset, personal save or frozen package is written.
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
A = L.parent / 'Starship-Interior/artifacts/gameplay-art'
E = L / 'Automation/Evidence/Surface577'
BASE = L / 'Automation/Evidence/Foundation574'
PACKAGE = A / 'ART-WORLD-14-belt-environment-v1/candidate-foundation-p0'


def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p): return {'path': str(p), 'sha256': sha(p)}
def write(p, d): p.write_bytes((json.dumps(d, ensure_ascii=False, indent=2) + '\n').encode())


def module(name, p):
    spec = importlib.util.spec_from_file_location(name, p)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def weighted_quantile(values, weights, q):
    order = np.argsort(values)
    at = (np.cumsum(weights[order]) - .5 * weights[order]) / np.sum(weights)
    return np.interp(q, at, values[order]).tolist()


def density(triangles_cm, uv, pixels):
    """Two singular values of d(texture pixels)/d(local surface metres).

    Use a per-triangle orthonormal tangent frame, avoiding bbox density estimates.
    The smaller singular value is the least-resolved direction on that triangle.
    """
    e1 = (triangles_cm[:, 1] - triangles_cm[:, 0]) * .01
    e2 = (triangles_cm[:, 2] - triangles_cm[:, 0]) * .01
    length = np.linalg.norm(e1, axis=1)
    along = np.einsum('ij,ij->i', e1, e2) / length
    cross = np.linalg.norm(np.cross(e1, e2), axis=1)
    perpendicular = cross / length
    local = np.zeros((len(e1), 2, 2))
    local[:, 0, 0] = length
    local[:, 0, 1] = along
    local[:, 1, 1] = perpendicular
    delta = np.stack([uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]], axis=-1) * pixels
    jacobian = delta @ np.linalg.inv(local)
    sv = np.linalg.svd(jacobian, compute_uv=False)
    return sv, cross * .5


def main():
    E.mkdir(parents=True, exist_ok=True)
    parser = module('fbx577', PACKAGE / 'source/k6_fbxio.py')
    cameras = module('cameras577', L / 'Tools/Foundation574/check_views.py')
    fbx = PACKAGE / 'fbx/SM_W14_MotherRock.fbx'
    assert sha(fbx) == '4ddf9133f6f76f7835e820ba371a47283d08b53734d5a83412895f7a47ab736b'
    doc = parser.read(fbx)
    objects = next(n for n in doc['top'] if n.name == 'Objects')
    geom = objects.one('Geometry')
    get = lambda n, field: parser.value(n.one(field).props[0])
    vertices = get(geom, 'Vertices').reshape(-1, 3)
    indices = get(geom, 'PolygonVertexIndex')
    assert len(indices) % 3 == 0 and np.all(indices[2::3] < 0)
    indices = np.where(indices < 0, -indices - 1, indices).reshape(-1, 3)
    triangles = vertices[indices]
    uv_layer = geom.one('LayerElementUV')
    uv = get(uv_layer, 'UV').reshape(-1, 2)[get(uv_layer, 'UVIndex')].reshape(-1, 3, 2)
    slots = get(geom.one('LayerElementMaterial'), 'Materials')
    names = [parser.value(n.props[1]).split(b'\0')[0].decode() for n in objects.find('Material')]
    assert names == ['MI_W13_RockMass', 'MI_W11_CutFace'] and len(triangles) == 9920
    # Independent analytic cases catch cm/metre, triangle skew and UV-axis errors.
    test_tri = np.array([[[0, 0, 0], [100, 0, 0], [0, 100, 0]],
                         [[0, 0, 0], [200, 0, 0], [100, 100, 0]]], dtype=float)
    test_uv = test_tri[:, :, :2] / 100
    sv, _ = density(test_tri, test_uv, 100)
    assert np.allclose(sv, 100), '1 metre/100px test must have equal density in both axes'
    sv, area = density(triangles, uv, 2048)
    assert np.isfinite(sv).all() and np.all(sv > 0)
    rows = []
    for slot, name in enumerate(names):
        take = slots == slot
        rows.append(dict(slot=name, triangles=int(take.sum()), areaM2=float(area[take].sum()),
            quantiles=[.1, .5, .9],
            leastResolvedPixelsPerMetre=weighted_quantile(sv[take, 1], area[take], [.1, .5, .9]),
            bestResolvedPixelsPerMetre=weighted_quantile(sv[take, 0], area[take], [.1, .5, .9]),
            stretchRatio=weighted_quantile(sv[take, 0] / sv[take, 1], area[take], [.1, .5, .9])))
    mesh = read(PACKAGE / 'reports/build-report.json')['mesh']
    assert mesh['rockMassUvRectPx'] == [984, 116, 624, 312]
    native_index = read(BASE / 'originals-for-claude.json')
    image_map = {(i['height'], Path(i['path']).name): i for i in native_index['images']}
    view_rows = []
    for height in (720, 1080):
        receipt = BASE / f'terminal-r3/shipping/{height}/phase-108.json'
        for sample in read(receipt)['presentationMetrics']['samples']:
            if not sample['after'] or sample['file'] not in ('near-exterior-after.png', 'berth-wide-after.png'):
                continue
            root = sample['siteRoot'].split('|')
            root_basis = cameras.ue_basis(cameras.xyz(root[1]))
            eye = (cameras.xyz(sample['camera']) - cameras.xyz(root[0])) @ root_basis.T
            assert np.max(np.abs(eye - cameras.xyz(sample['siteCameraCm']))) < .005
            basis = cameras.ue_basis(cameras.xyz(sample['rotation'])) @ root_basis.T
            image = image_map[height, sample['file']]
            assert sha(Path(image['path'])) == image['sha256']
            focal = (height * 16 / 9) / (2 * math.tan(math.radians(sample['fov']) / 2))
            # Nominal feature sizes at the site origin, not a claim of unoccluded visibility.
            depth_m = float((-eye @ basis[0]) * .01)
            view_rows.append(dict(height=height, name=sample['file'], image=image,
                sourceReceipt=ref(receipt), siteEyeCm=eye.tolist(),
                siteForward=basis[0].tolist(), siteRight=basis[1].tolist(), siteUp=basis[2].tolist(),
                horizontalFov=sample['fov'], exposure=sample['exposure'],
                nominalSiteDepthM=depth_m, pixelsPerMetreAtSiteDepth=focal / depth_m,
                source='MAIN576 ordinary client, reused unchanged; not a MAIN577 capture'))
    assert len(view_rows) == 4
    sun = read(BASE / 'black-patch-ray-diagnostic.json')['sunSite']
    write(E / 'views.json', dict(task='MAIN577', views=view_rows, sunSite=sun,
        basis='site-local UE cm; use full forward/right/up, not a forced target-at-origin camera',
        densityCaveat='Projected size uses site-centre depth only; no occlusion, mip choice or texel visibility is inferred.'))
    result = dict(task='MAIN577', source=ref(fbx), sourceBuild=ref(PACKAGE / 'source/f4_build.py'),
        tool=ref(Path(__file__)), sourceAtlasRectanglePixels=mesh['rockMassUvRectPx'],
        sourceBoundsCm=mesh['boundsCm'], statistics='Surface-area-weighted singular-value quantiles, UV0 at full 2048 texture resolution; not mip/screen measurements',
        materials=rows, diagnosis=[
            'Natural surface maps the full object axes into a 624 x 312 px atlas rectangle instead of metre-scale tiling.',
            'Source has four deep side rings, with tens of metres between rings; natural normals smooth across them. Finer texture alone cannot create fracture planes.',
            'Projection switches per face by dominant axis. Candidate must examine transition visibility, not assume atlas inset prevents projection discontinuities.',
            'MAIN576 distance-field self-shadow defect is already corrected and visually verified. Reuse those results; do not bake the false black patch into geometry or textures.'
        ], normalIntegrity='Reuse MAIN576 source/native normals checks. This report does not diagnose corrupt normals.',
        next='Claude authors the scoped fracture/material candidate; engine later checks new silhouette, normal continuity, seams, mips and ordinary visual benefit.',
        analyticDensityCheckPassed=True, candidatePresent=False, installed=False, unrealVerified=False, gpuVerified=False)
    write(E / 'surface-diagnosis.json', result)
    print(json.dumps({'materials': rows, 'views': len(view_rows), 'report': str(E / 'surface-diagnosis.json')}, ensure_ascii=True))


if __name__ == '__main__':
    main()
