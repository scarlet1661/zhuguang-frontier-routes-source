"""MAIN587: read-only, per-face admission of the three bounded K01 nose parts.

This checks source data, not appearance, material graphs or cabin visibility.
Run only on a delivered FBX; unfinished author directories are never modified.
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/CockpitSurface587'
CONTRACT = L / 'Docs/ArtContracts/ART-K01-01-nose-surface-main587.json'
CONTRACT_SHA = '72b916462f278a20086b70ad604d8f9f79d3313b1e17b35e4ad1493ed6fccf68'
PRIVATE_SLOT = 'mat_k01nose'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def context():
    require(sha(CONTRACT) == CONTRACT_SHA, 'contract identity changed')
    contract = json.loads(CONTRACT.read_text('utf-8-sig'))
    source, parser = (Path(r['path']) for r in contract['sources'][:2])
    for path, row in zip((source, parser), contract['sources'][:2]):
        require(sha(path) == row['sha256'], f'source identity changed: {path.name}')
    spec = importlib.util.spec_from_file_location('nose587_parser', parser)
    fbx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fbx)
    top = fbx.parse_fbx(source)
    return contract, source, fbx, top


def equal(a, b):
    if isinstance(a, np.ndarray) or isinstance(b, np.ndarray):
        return isinstance(a, np.ndarray) and isinstance(b, np.ndarray) and np.array_equal(a, b)
    if isinstance(a, (list, tuple)) or isinstance(b, (list, tuple)):
        return type(a) is type(b) and len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    return a == b


def same_tree(old, new, location='', layer=None, geometry=False, object_root=False):
    """All decoded properties stay exact except permitted arrays and object IDs."""
    name, props, kids = old
    require(name == new[0], f'{location}: node name')
    location += '/' + name
    if name.startswith('LayerElement'):
        names = [c for c in kids if c[0] == 'Name']
        layer = (name, names[0][1][0].decode() if names else '')
    allowed = {
        ('LayerElementUV', 'UVMap', 'UV'), ('LayerElementUV', 'UVMap', 'UVIndex'),
        ('LayerElementTangent', 'UVMap', 'Tangents'),
        ('LayerElementBinormal', 'UVMap', 'Binormals'),
        ('LayerElementMaterial', '', 'Materials'),
    }
    mutable = geometry and layer is not None and (*layer, name) in allowed
    if not mutable:
        require(equal(props[1:] if object_root else props,
                      new[1][1:] if object_root else new[1]), f'{location}: protected property')
    require(len(kids) == len(new[2]), f'{location}: child nodes')
    for a, b in zip(kids, new[2]):
        same_tree(a, b, location, layer, geometry)


def objects_for(fbx, top, part):
    objects = fbx.find(top, 'Objects')[0][2]
    models = [n for n in fbx.find(objects, 'Model') if n[1][1].split(b'\0')[0].decode() == part]
    require(len(models) == 1, f'{part}: expected one named model')
    model = models[0]
    connections = fbx.find(top, 'Connections')[0][2]
    children = [c[1][1] for c in connections if c[1][:1] == [b'OO'] and c[1][2] == model[1][0]]
    by_id = {n[1][0]: n for n in objects}
    geos = [by_id[i] for i in children if by_id[i][0] == 'Geometry']
    materials = [by_id[i] for i in children if by_id[i][0] == 'Material']
    require(len(geos) == 1, f'{part}: expected one geometry')
    return model, geos[0], materials


def check_face_arrays(old, new, row, old_basis, new_basis):
    part = row['id']
    for name in ('V', 'corners', 'starts', 'sizes', 'N'):
        require(equal(old[name], new[name]), f'{part}: protected {name}')
    require(old['lcl'] == new['lcl'], f'{part}: transform')
    require(new['slots'] == row['slots'] + [PRIVATE_SLOT], f'{part}: slot order')
    require(list(new['UV']) == row['uvLayers'], f'{part}: UV layers')
    require(len(new['starts']) == row['triangles'] and len(new['V']) == row['vertices'], f'{part}: counts')
    allowed_faces = np.zeros(len(old['starts']), bool)
    allowed_faces[row['allowedSourcePolygons']] = True
    allowed_corners = np.repeat(allowed_faces, old['sizes'])
    uv_old, uv_new = old['UV']['UVMap'], new['UV']['UVMap']
    require(uv_new.shape == uv_old.shape and np.isfinite(uv_new).all(), f'{part}: invalid UV0')
    require(np.array_equal(uv_old[~allowed_corners], uv_new[~allowed_corners]), f'{part}: UV0 outside scope')
    for name in row['uvLayers']:
        if name != 'UVMap':
            require(equal(old['UV'][name], new['UV'][name]), f'{part}: protected {name}')
    require(new_basis.keys() == old_basis.keys(), f'{part}: basis layers')
    for key, before in old_basis.items():
        after = new_basis[key]
        require(after.shape == before.shape and np.isfinite(after).all(), f'{part}: invalid {key}')
        protected = ~allowed_corners if key[1] == 'UVMap' else np.ones(len(before), bool)
        require(np.array_equal(before[protected], after[protected]), f'{part}: {key} outside scope')
    m0, m1 = old['mat'], new['mat']
    require(m1.shape == m0.shape, f'{part}: material shape')
    require(np.all((m1 >= 0) & (m1 < len(new['slots']))), f'{part}: material index')
    changed = m0 != m1
    require(not np.any(changed & ~allowed_faces), f'{part}: material outside scope')
    require(np.all(m1[changed] == len(row['slots'])), f'{part}: changed original slot assignment')
    require(np.any(changed), f'{part}: no private material faces')
    require(np.all((uv_new[np.repeat(changed, old['sizes'])] >= 0) &
                   (uv_new[np.repeat(changed, old['sizes'])] <= 1)), f'{part}: private UV outside atlas')
    uv_faces = np.flatnonzero(np.any(uv_new != uv_old, axis=1).reshape(-1, 3).any(axis=1))
    return dict(id=part, triangles=len(m1), slots=new['slots'],
                materialChangedFaces=np.flatnonzero(changed).tolist(), uvChangedFaces=uv_faces.tolist())


def basis(fbx, geo, ncorner):
    out = {}
    for kind, data, index in [('LayerElementTangent', 'Tangents', 'TangentsIndex'),
                              ('LayerElementBinormal', 'Binormals', 'BinormalsIndex')]:
        for name, values in fbx._per_corner(geo, kind, data, index, 3, ncorner).items():
            out[(kind, name)] = values
    return out


def check_file(fbx, source_top, candidate, row):
    top = fbx.parse_fbx(candidate)
    old_model, old_geo, old_mats = objects_for(fbx, source_top, row['id'])
    new_model, new_geo, new_mats = objects_for(fbx, top, row['id'])
    objects = fbx.find(top, 'Objects')[0][2]
    require(len(objects) == 5, 'candidate must contain only one model/geometry and three materials')
    require(len(new_mats) == 3, 'candidate material records')
    same_tree(fbx.find(source_top, 'GlobalSettings')[0], fbx.find(top, 'GlobalSettings')[0])
    same_tree(old_model, new_model, object_root=True)
    same_tree(old_geo, new_geo, geometry=True, object_root=True)
    for a, b in zip(old_mats, new_mats):
        same_tree(a, b, object_root=True)
    # Exactly the expected root/geometry/material links; no hidden parent or deformer.
    expected = [[b'OO', new_model[1][0], 0], [b'OO', new_geo[1][0], new_model[1][0]]]
    expected.extend([b'OO', m[1][0], new_model[1][0]] for m in new_mats)
    links = [c[1] for c in fbx.find(top, 'Connections')[0][2]]
    require(len(links) == len(expected) and all(link in links for link in expected), 'candidate connections')
    old = fbx.batch_models(None, wanted={row['id']}, top=source_top)[row['id']]
    new = fbx.batch_models(None, top=top)
    require(set(new) == {row['id']}, 'unexpected candidate models')
    nc = len(old['corners'])
    result = check_face_arrays(old, new[row['id']], row, basis(fbx, old_geo, nc), basis(fbx, new_geo, nc))
    return dict(**result, path=str(candidate), sha256=sha(candidate))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--part', required=True, choices=['part_02460', 'part_02461', 'part_02462'])
    ap.add_argument('--candidate', required=True, type=Path)
    ap.add_argument('--report', required=True, type=Path)
    args = ap.parse_args()
    report = args.report.resolve()
    require(report.is_relative_to(E.resolve()) and not report.exists(), 'report must be new and under CockpitSurface587 evidence')
    contract, source, fbx, top = context()
    row = next(p for p in contract['parts'] if p['id'] == args.part)
    result = dict(task='MAIN587', contractSHA=CONTRACT_SHA, source=str(source), sourceSHA=sha(source),
                  candidate=str(args.candidate.resolve()), installed=False, unrealVerified=False, gpuVerified=False,
                  notCovered=['package identity, texture/binding budgets', 'cockpit-visible rim protection',
                              'native import/reopen', 'normal-view appearance, mip seams'])
    try:
        result['mesh'] = check_file(fbx, top, args.candidate.resolve(), row)
        result['passed'] = True
    except (ValueError, AssertionError) as exc:
        result.update(passed=False, error=str(exc))
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    print(json.dumps(dict(passed=result['passed'], report=str(report)), ensure_ascii=False))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
