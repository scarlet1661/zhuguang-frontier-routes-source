"""Read-only UV/TBN admission for the single MAIN579 RockC candidate.

Reuse MAIN568 geometry parsing/native-buffer conversion. This adds MAIN579's
stricter all-record identity requirement and never implies visual acceptance.
"""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/RockC579'
C = L / 'Docs/ArtContracts/ART-WORLD-13-rockc-material-main579.json'
sys.path.insert(0, str(L / 'Tools'))
from Rock568 import mesh_delta as base

sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
ref = lambda p: dict(path=str(p), sha256=sha(p))


def strict_records(old, new):
    assert old['version'] == new['version'] and old['footId'] == new['footId'], 'FBX header/footer changed'
    assert len(old['top']) == len(new['top']), 'FBX root count changed'
    allowed = {('LayerElementUV', 'UV0', 'UV'), ('LayerElementUV', 'UV0', 'UVIndex'),
               ('LayerElementTangent', 'UV0', 'Tangents'), ('LayerElementBinormal', 'UV0', 'Binormals')}
    changed = []

    def walk(a, b, layer=None, path=''):
        at = path + '/' + a.name
        assert (a.name, a.sentinel, len(a.kids)) == (b.name, b.sentinel, len(b.kids)), ('structure changed', at)
        if a.name.startswith('LayerElement'):
            names = a.find('Name')
            layer = (a.name, base.k.value(names[0].props[0]).decode() if names else '')
        if a.props != b.props:
            assert layer and (*layer, a.name) in allowed, ('protected record changed', at)
            changed.append(at)
        for i, (x, y) in enumerate(zip(a.kids, b.kids)):
            walk(x, y, layer, at + f'[{i}]')

    for a, b in zip(old['top'], new['top']):
        walk(a, b)
    return changed


def check(old, new):
    changed = strict_records(old, new)
    result = base.compare(old, new)
    geometry = next(n for n in new['top'] if n.name == 'Objects').one('Geometry')
    for kind, field in [('LayerElementTangent', 'Tangents'), ('LayerElementBinormal', 'Binormals')]:
        layer = geometry.one(kind)
        values = base.k.value(layer.one(field).props[0]).reshape(-1, 3)
        assert np.isfinite(values).all() and np.all(np.linalg.norm(values, axis=1) > 1e-8), 'Invalid ' + field
    result.update(changedProperties=changed, protectedRecordsExact=True)
    return result


def probes(source):
    # MAIN568 already covers geometry, normal and valid UV-only inputs. These
    # two cases cover the additional strict metadata/UV-layer boundary only.
    cases = []
    changed = copy.deepcopy(source)
    objects = next(n for n in changed['top'] if n.name == 'Objects')
    model = objects.one('Model')
    value = base.k.value(model.props[0])
    assert isinstance(value, int)
    model.props[0] = base.k.integer(value + 1) if hasattr(base.k, 'integer') else b'L' + (value + 1).to_bytes(8, 'little', signed=True)
    cases.append(('object-identity-drift', changed))
    changed = copy.deepcopy(source)
    geometry = next(n for n in changed['top'] if n.name == 'Objects').one('Geometry')
    layer = geometry.one('LayerElementUV')
    label = layer.one('Name')
    # Keep both documents structurally equal but compare an unauthorized UV1
    # array edit: permitting every UV layer would miss this regression.
    original_uv1 = copy.deepcopy(source)
    original_layer = next(n for n in original_uv1['top'] if n.name == 'Objects').one('Geometry').one('LayerElementUV')
    label.props[0] = label.props[0].replace(b'UV0', b'UV1')
    original_layer.one('Name').props[0] = label.props[0]
    values = base.k.value(layer.one('UV').props[0]); values[0] += .001
    layer.one('UV').props[0] = base.k.array('d', values)
    results = []
    for name, old, new in [(cases[0][0], source, cases[0][1]), ('other-UV-layer-edit', original_uv1, changed)]:
        try:
            strict_records(old, new)
        except AssertionError as error:
            assert 'protected record changed' in str(error), (name, str(error))
            results.append(dict(name=name, rejected=True, reason=str(error)))
        else:
            raise AssertionError('Forbidden change accepted: ' + name)
    return dict(passed=True, probes=results, scope='Only two new strict-record boundary cases; unchanged MAIN568 parser tests reused',
                authorCandidateReceived=False, sourceFilesWritten=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument('--candidate', type=Path)
    group.add_argument('--probe-strict-boundary', action='store_true')
    ap.add_argument('--report', type=Path, required=True)
    args = ap.parse_args()
    report = args.report.resolve()
    assert report.is_relative_to(E) and not report.exists(), 'Use a new engineering evidence path'
    contract = json.loads(C.read_bytes())
    source = Path(contract['main']['source']['path'])
    assert sha(source) == contract['main']['source']['sha256']
    old = base.k.read(source)
    if args.probe_strict_boundary:
        result = probes(old)
    else:
        candidate = args.candidate.resolve()
        assert candidate.is_file() and candidate != source
        result = check(old, base.k.read(candidate))
        expected = result.pop('nativeExpected')
        assert result['triangles'] == contract['main']['geometry']['triangles']
        assert result['slots'] == contract['main']['geometry']['slots']
        expected_path = report.with_suffix('.npz')
        assert not expected_path.exists()
        np.savez_compressed(expected_path, **{k: np.array(v) for k, v in expected.items()})
        result.update(passed=True, candidate=ref(candidate), nativeExpected=ref(expected_path),
                      authorCandidateReceived=True)
    result.update(task='MAIN579', contract=ref(C), source=ref(source), tool=ref(Path(__file__)),
        reusedParser=ref(L/'Tools/Rock568/mesh_delta.py'), installed=False, unrealVerified=False,
        gpuVerified=False, personalSaveAccessed=False,
        notCovered=['Frozen package completeness', 'Material/texture recipe', 'Native import and reopen', 'Visual improvement'])
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    print(json.dumps(dict(passed=result['passed'], authorCandidate=result['authorCandidateReceived'], report=str(report))))


if __name__ == '__main__':
    main()
