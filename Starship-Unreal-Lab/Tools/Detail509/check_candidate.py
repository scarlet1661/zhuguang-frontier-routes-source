"""MAIN509 geometry guards, read-only. No renderer, import, or visual acceptance.

Uses the existing C03 binary-FBX reader. Unsupported encoding needs inspection;
it is not evidence of a bad mesh. Reports must stay outside the author packages.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import prepare
import numpy as np
import handoff

K = prepare.source.K
TOLERANCE = 1e-6


def value(node, child):
    return K.value(node.one(child).props[0])


def node_data(node):
    def plain(p):
        v = K.value(p)
        if isinstance(v, bytes):
            return v.hex()
        return v.tolist() if isinstance(v, np.ndarray) else v
    return [node.name, [plain(p) for p in node.props], [node_data(k) for k in node.kids]]


def layer_corners(layer, name, width, corner, starts, ends):
    direct = value(layer, name).reshape(-1, width)
    mapping = value(layer, 'MappingInformationType')
    lookup = {
        b'ByPolygonVertex': np.arange(len(corner)),
        b'ByVertice': corner, b'ByVertex': corner,
        b'ByPolygon': np.repeat(np.arange(len(ends)), ends - starts + 1),
        b'AllSame': np.zeros(len(corner), dtype=int),
    }
    if mapping not in lookup:
        raise ValueError('Unsupported layer mapping: ' + repr(mapping))
    indices = lookup[mapping]
    reference = value(layer, 'ReferenceInformationType')
    if reference == b'IndexToDirect':
        indices = value(layer, name + 'Index')[indices]
    elif reference != b'Direct':
        raise ValueError('Unsupported layer reference: ' + repr(reference))
    if np.any(indices < 0) or np.any(indices >= len(direct)):
        raise ValueError('Invalid ' + name + ' index')
    result = direct[indices]
    if not np.isfinite(result).all():
        raise ValueError('Non-finite ' + name)
    return result


def load_mesh(path):
    doc = K.read(path)
    top = {n.name: n for n in doc['top']}
    g = top['Objects'].one('Geometry')
    model = top['Objects'].one('Model')
    vertices = value(g, 'Vertices').reshape(-1, 3)
    pvi = value(g, 'PolygonVertexIndex')
    if not len(pvi) or pvi[-1] >= 0 or not np.isfinite(vertices).all():
        raise ValueError('Invalid vertices/polygon terminator')
    corner = np.where(pvi < 0, -pvi - 1, pvi)
    ends = np.flatnonzero(pvi < 0)
    starts = np.r_[0, ends[:-1] + 1]
    if np.any(ends - starts < 2) or np.any(corner < 0) or np.any(corner >= len(vertices)):
        raise ValueError('Invalid face/index')
    normal = layer_corners(g.one('LayerElementNormal'), 'Normals', 3, corner, starts, ends)
    uv_layers = g.find('LayerElementUV')
    uv_names = [value(l, 'Name').decode() for l in uv_layers]
    uv = [layer_corners(l, 'UV', 2, corner, starts, ends) for l in uv_layers]
    slots = prepare.source.slot_names(doc)
    material = g.one('LayerElementMaterial')
    mapping = value(material, 'MappingInformationType')
    mi = value(material, 'Materials')
    if mapping == b'AllSame':
        mi = np.repeat(mi[0], len(ends))
    elif mapping != b'ByPolygon':
        raise ValueError('Unsupported material mapping')
    if len(mi) != len(ends) or np.any(mi < 0) or np.any(mi >= len(slots)):
        raise ValueError('Invalid material index')
    positions = vertices[corner] * [1, -1, 1]  # Locked C03 file -> UE convention.
    faces = []
    for f, (s, e) in enumerate(zip(starts, ends)):
        faces.append(dict(position=positions[s:e+1].copy(), normal=normal[s:e+1].copy(),
                          uv=[u[s:e+1].copy() for u in uv], slot=slots[int(mi[f])]))
    return dict(faces=faces, slots=slots, uvNames=uv_names,
                transforms=node_data(model.one('Properties70')),
                globalSettings=node_data(top['GlobalSettings']))


def signature(face):
    # Cyclic rotation is harmless; reversing winding is not. Include both UV layers.
    values = np.concatenate([face['position'], face['normal']] + face['uv'], axis=1)
    values = np.round(values, 6)
    values[values == 0] = 0  # Canonicalize signed zero.
    rows = [tuple(row) for row in values.tolist()]
    return face['slot'], min(tuple(rows[i:] + rows[:i]) for i in range(len(rows)))


def inspect_mesh(old, new, inventory):
    errors = []
    for key in ('transforms', 'globalSettings', 'uvNames'):
        if old[key] != new[key]:
            errors.append(key + ' changed')
    n = len(old['slots'])
    if new['slots'][:n] != old['slots'] or len(new['slots']) > n + 2:
        errors.append('Original slot order changed or more than two slots appended')
    protected = Counter()
    boxes = []
    for piece in inventory['parts']:
        if piece['editable']:
            boxes.append((np.array(piece['minUECm']), np.array(piece['maxUECm'])))
        else:
            start = piece['originalFaceStart']
            count = piece['originalFaceCount']
            protected.update(signature(f) for f in old['faces'][start:start+count])
    original_protected = sum(protected.values())
    review_faces = []
    for i, f in enumerate(new['faces']):
        sig = signature(f)
        if protected[sig]:
            protected[sig] -= 1
            continue
        lo, hi = f['position'].min(0), f['position'].max(0)
        # Whole-face containment is a sufficient test. A face spanning multiple
        # allowed solids needs explicit review, not an automatic defect verdict.
        if not any(np.all(lo >= a-TOLERANCE) and np.all(hi <= b+TOLERANCE) for a, b in boxes):
            review_faces.append(i)
    missing = sum(protected.values())
    if missing:
        errors.append(f'{missing} protected faces changed/missing (position, winding, normal, UV or slot)')
    return dict(errors=errors, protectedFaces=original_protected,
                missingProtectedFaces=missing, envelopeReviewFaces=review_faces,
                triangles=sum(len(f['position']) - 2 for f in new['faces']))


def inspect_all(old, new, baseline, contract):
    meshes = {n: inspect_mesh(old[n], new[n], baseline['meshInventory'][n]) for n in contract['meshNames']}
    added = sum(x['triangles'] for x in meshes.values()) - sum(
        baseline['meshInventory'][n]['triangles'] for n in contract['meshNames'])
    budget_ok = added <= contract['stageNetAddedLOD0Limit']
    return dict(guardsPassed=budget_ok and not any(x['errors'] for x in meshes.values()),
                envelopeReviewRequired=any(x['envelopeReviewFaces'] for x in meshes.values()),
                netAddedTriangles=added, triangleBudgetPassed=budget_ok, meshes=meshes,
                scope='Geometry guards only. Not native import, clearance sweep, shading or visual acceptance.',
                installed=False, unrealVerified=False, gpuVerified=False)


def sources():
    contract = prepare.read(prepare.CONTRACT)
    baseline = prepare.read(contract['baseline']['path'])
    if prepare.sha(contract['baseline']['path']) != contract['baseline']['sha256']:
        raise ValueError('Pinned baseline changed')
    old = {}
    for name, ref in contract['sourceMeshes'].items():
        if prepare.sha(ref['path']) != ref['sha256']:
            raise ValueError('Pinned source changed: ' + name)
        old[name] = load_mesh(ref['path'])
    return contract, baseline, old


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package', type=Path, required=True)
    ap.add_argument('--sha', required=True, help='Delivered SHA256SUMS identity')
    ap.add_argument('--report', type=Path, required=True)
    args = ap.parse_args()
    package, report = args.package.resolve(), args.report.resolve()
    if report.is_relative_to(prepare.ROOT / 'Starship-Interior/artifacts/gameplay-art'):
        ap.error('Report must be outside author resources and packages')
    handoff.verify(package, args.sha)
    contract, baseline, old = sources()
    new = {n: load_mesh(package/'fbx'/(n+'.fbx')) for n in contract['meshNames']}
    result = inspect_all(old, new, baseline, contract)
    result.update(package=str(package), packageSha256sums=args.sha)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_bytes((json.dumps(result, ensure_ascii=False, indent=2)+'\n').encode('utf-8'))
    print(json.dumps({k: result[k] for k in ('guardsPassed', 'envelopeReviewRequired', 'netAddedTriangles')}))
    return 0 if result['guardsPassed'] and not result['envelopeReviewRequired'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
