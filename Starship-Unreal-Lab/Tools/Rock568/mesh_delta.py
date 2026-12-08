"""MAIN568 UV-only FBX admission, including the existing ByVertice normal layer.

This does not approve textures, native import, pictures or installation.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
C = L / 'Docs/ArtContracts/ART-WORLD-13-belt-mine-rocks-main568.json'
spec = importlib.util.spec_from_file_location('fbx568', L.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-10-outer-hub-exterior-v1/candidate-main-p0/source/k6_fbxio.py')
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def arrays(document):
    objects = next(n for n in document['top'] if n.name == 'Objects')
    geom = objects.one('Geometry')
    get = lambda n, name: k.value(n.one(name).props[0])
    vertices = get(geom, 'Vertices').reshape(-1, 3)
    ix = get(geom, 'PolygonVertexIndex')
    assert len(ix) % 3 == 0 and np.all(ix[2::3] < 0)
    indices = np.where(ix < 0, -ix - 1, ix).reshape(-1, 3)
    assert np.all((indices >= 0) & (indices < len(vertices)))
    layer = geom.one('LayerElementNormal')
    normal = get(layer, 'Normals').reshape(-1, 3)
    mapping = get(layer, 'MappingInformationType')
    reference = get(layer, 'ReferenceInformationType')
    assert reference in (b'Direct', b'IndexToDirect'), reference
    if reference == b'IndexToDirect':
        normal = normal[get(layer, 'NormalsIndex')]
    if mapping in (b'ByVertice', b'ByVertex'):
        assert len(normal) == len(vertices)
        normal = normal[indices]
    else:
        assert mapping == b'ByPolygonVertex', mapping
        normal = normal.reshape(-1, 3, 3)
    uv_layer = geom.one('LayerElementUV')
    assert get(uv_layer, 'Name') == b'UV0'
    assert get(uv_layer, 'MappingInformationType') == b'ByPolygonVertex'
    assert get(uv_layer, 'ReferenceInformationType') == b'IndexToDirect'
    uv = get(uv_layer, 'UV').reshape(-1, 2)[get(uv_layer, 'UVIndex')].reshape(-1, 3, 2)
    assert len(normal) == len(uv) == len(indices)
    assert all(np.isfinite(a).all() for a in (vertices, normal, uv))
    assert np.all(np.linalg.norm(normal, axis=2) > .99)
    e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    uv_area = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
    assert np.all(uv_area > 1e-12), 'Collapsed UV triangle'
    materials = objects.find('Material')
    names = [k.value(n.props[1]).split(b'\0')[0].decode() for n in materials]
    mat = geom.one('LayerElementMaterial')
    slots = get(mat, 'Materials')
    if get(mat, 'MappingInformationType') == b'AllSame':
        slots = np.full(len(indices), slots[0])
    assert len(slots) == len(indices) and np.all((slots >= 0) & (slots < len(names)))
    return dict(objects=objects, geom=geom, vertices=vertices, indices=indices,
                triangles=vertices[indices], normals=normal, uv=uv, slots=slots,
                names=names, mapping=mapping.decode())


def fingerprint(node, parent=''):
    permitted = {'LayerElementUV': {'UV', 'UVIndex'},
                 'LayerElementTangent': {'Tangents'},
                 'LayerElementBinormal': {'Binormals'}}
    if node.name in permitted.get(parent, set()):
        return node.name, 'allowed-array'
    props = node.props[1:] if node.name in ('Model', 'Geometry', 'Material') else node.props
    return node.name, tuple(props), tuple(fingerprint(n, node.name) for n in node.kids)


def compare(source, candidate):
    a, b = arrays(source), arrays(candidate)
    assert source['version'] == candidate['version']
    for kind in ('GlobalSettings',):
        left = next(n for n in source['top'] if n.name == kind)
        right = next(n for n in candidate['top'] if n.name == kind)
        assert fingerprint(left) == fingerprint(right), 'Changed FBX axes/units'
    for kind in ('Model', 'Material', 'Geometry'):
        assert [fingerprint(n) for n in a['objects'].find(kind)] == [fingerprint(n) for n in b['objects'].find(kind)], 'Changed protected ' + kind
    assert a['names'] == b['names']
    for field in ('vertices', 'indices', 'normals', 'slots'):
        assert np.array_equal(a[field], b[field]), 'Changed ' + field
    uv = b['uv'].copy(); uv[:, :, 1] = 1 - uv[:, :, 1]
    return dict(triangles=len(b['indices']), vertices=len(b['vertices']), slots=b['names'],
                normalMapping=b['mapping'], geometryAndNormalsUnchanged=True,
                uvChanged=not np.array_equal(a['uv'], b['uv']),
                nativeExpected=dict(triangles=(b['triangles'] * [1, -1, 1]).tolist(),
                                    normals=(b['normals'] * [1, -1, 1]).tolist(),
                                    uv=uv.tolist(), slots=b['slots'].tolist()))


def self_check():
    c = json.loads(C.read_bytes()); rows = []
    for name, row in c['scope']['meshes'].items():
        p = Path(row['source']['path']); assert sha(p) == row['source']['sha256']
        d = k.read(p); result = compare(d, d)
        assert result['triangles'] == row['triangles']
        rows.append({key: value for key, value in result.items() if key != 'nativeExpected'} | {'name': name})
    p = Path(c['scope']['meshes']['SM_W04_Mine_RockC']['source']['path']); d = k.read(p)
    # A valid UV-only candidate must preserve this source's indexed per-vertex normals.
    changed = copy.deepcopy(d)
    g = next(n for n in changed['top'] if n.name == 'Objects').one('Geometry')
    uv = g.one('LayerElementUV').one('UV'); values = k.value(uv.props[0]); values *= .5
    uv.props[0] = k.array(chr(uv.props[0][0]), values)
    positive = compare(d, changed); assert positive['uvChanged']
    rejected = []
    for label, layer_name, field in [('position', None, 'Vertices'), ('normal', 'LayerElementNormal', 'Normals')]:
        bad = copy.deepcopy(changed)
        g = next(n for n in bad['top'] if n.name == 'Objects').one('Geometry')
        n = (g.one(layer_name) if layer_name else g).one(field)
        v = k.value(n.props[0]); v[0] += .1; n.props[0] = k.array(chr(n.props[0][0]), v)
        try:
            compare(d, bad)
        except AssertionError:
            rejected.append(label)
        else:
            raise AssertionError('Regression admitted: ' + label)
    assert rejected == ['position', 'normal']
    return dict(passed=True, sourceBaselines=rows, indexedVertexNormalUVOnlyAccepted=True,
                rejectedChanges=rejected, authorCandidateReceived=False, unrealVerified=False,
                gpuVerified=False, installed=False,
                scope='Parser/admission preparation only; no author package or material acceptance.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-check', action='store_true')
    parser.add_argument('--candidate', type=Path)
    parser.add_argument('--mesh', choices=list(json.loads(C.read_bytes())['scope']['meshes']))
    parser.add_argument('--report', type=Path, required=True)
    opt = parser.parse_args()
    target = opt.report.resolve()
    assert target.is_relative_to(L / 'Automation/Evidence/Rock568')
    assert not target.exists(), 'Do not overwrite evidence'
    if opt.self_check:
        report = self_check()
    else:
        assert opt.candidate and opt.mesh
        row = json.loads(C.read_bytes())['scope']['meshes'][opt.mesh]
        source = Path(row['source']['path']); assert sha(source) == row['source']['sha256']
        report = compare(k.read(source), k.read(opt.candidate))
        report.update(source=str(source), candidate=str(opt.candidate.resolve()),
                      candidateSHA256=sha(opt.candidate), passed=True,
                      unrealVerified=False, gpuVerified=False, installed=False)
    report['toolSHA256'] = sha(Path(__file__))
    report['contractSHA256'] = sha(C)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode())
    print(json.dumps(dict(passed=report['passed'], report=str(target), authorCandidate=not opt.self_check)))


if __name__ == '__main__':
    main()
