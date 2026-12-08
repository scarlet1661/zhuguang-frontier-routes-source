"""Correct only reversed return-face winding in an engineering copy of the FBX."""
import copy
import numpy as np
from check_large_panels import P, O, read, write, sha, ref, module


def main():
    out = O / 'corrected'
    assert not out.exists(), 'Keep the previous engineering correction'
    source = P / 'fbx/part_02484.fbx'
    failure = read(O / 'winding-failure.json')
    assert sha(source) == failure['candidate']['sha256']
    ids = np.array([r['candidateTriangle'] for r in failure['all']])
    assert len(ids) == len(set(ids)) == 283
    f = module('panelsRaw577', P / 'source/k6_fbxio.py')
    original = f.read(source)
    assert f.write_bytes(original) == source.read_bytes()
    doc = copy.deepcopy(original)
    geom = next(n for n in doc['top'] if n.name == 'Objects').one('Geometry')
    get = lambda n: f.value(n.props[0])
    def put(n, v): n.props = [f.array(chr(n.props[0][0]), v)]
    polygon = geom.one('PolygonVertexIndex')
    raw = get(polygon)
    assert len(raw) == 7443 * 3 and np.all(raw[2::3] < 0)
    permutation = np.arange(len(raw)).reshape(-1, 3)
    permutation[ids] = permutation[ids][:, [0, 2, 1]]
    permutation = permutation.ravel()
    ix = np.where(raw < 0, -raw-1, raw)[permutation]
    ix[2::3] = -ix[2::3]-1
    put(polygon, ix)
    for layer in geom.kids:
        if not layer.name.startswith('LayerElement') or layer.name == 'LayerElementMaterial':
            continue
        assert get(layer.one('MappingInformationType')) == b'ByPolygonVertex'
        reference = get(layer.one('ReferenceInformationType'))
        if layer.name == 'LayerElementNormal':
            assert reference == b'IndexToDirect'
            values = get(layer.one('Normals')).reshape(-1, 3)
            indices = get(layer.one('NormalsIndex'))[permutation]
            corners = (ids[:, None]*3 + np.arange(3)).ravel()
            reversed_values = -values[indices[corners]]
            indices[corners] = np.arange(len(values), len(values)+len(corners))
            put(layer.one('Normals'), np.concatenate((values, reversed_values)).ravel())
            put(layer.one('NormalsIndex'), indices)
        elif layer.name == 'LayerElementUV':
            assert reference == b'IndexToDirect'
            put(layer.one('UVIndex'), get(layer.one('UVIndex'))[permutation])
        else:
            assert reference == b'Direct' and layer.name in ('LayerElementTangent', 'LayerElementBinormal')
            name = 'Tangents' if layer.name == 'LayerElementTangent' else 'Binormals'
            put(layer.one(name), get(layer.one(name)).reshape(-1, 3)[permutation].ravel())
    before = dict(f.walk(original['top'])); after = dict(f.walk(doc['top']))
    assert before.keys() == after.keys()
    changed = [p for p in before if before[p].props != after[p].props]
    allowed = ('PolygonVertexIndex[0]', 'Normals[0]', 'NormalsIndex[0]', 'UVIndex[0]', 'Tangents[0]', 'Binormals[0]')
    assert all('/Geometry[0]/' in p and p.endswith(allowed) for p in changed)
    out.mkdir()
    dest = out / 'part_02484.fbx'
    dest.write_bytes(f.write_bytes(doc))
    # Reparse through the independent reader: all corner associations stay intact.
    k = module('panelsIndependent577', P / 'source/k1_fbx.py')
    def mesh(path): return k.batch_models(str(path), wanted={'part_02484'})['part_02484']
    a, b = mesh(source), mesh(dest)
    assert np.array_equal(a['V'], b['V']) and np.array_equal(a['mat'], b['mat'])
    assert a['slots'] == b['slots'] and a['lcl'] == b['lcl']
    assert np.array_equal(a['corners'][permutation], b['corners'])
    expected_n = a['N'][permutation].copy(); expected_n[(ids[:, None]*3+np.arange(3)).ravel()] *= -1
    assert np.array_equal(expected_n, b['N'])
    for layer in a['UV']: assert np.array_equal(a['UV'][layer][permutation], b['UV'][layer])
    assert sha(source) == failure['candidate']['sha256']
    write(out / 'correction.json', dict(passed=True, source=ref(source), corrected=ref(dest),
          finding=ref(O/'winding-failure.json'), affectedTriangles=ids.tolist(), changedNodes=changed,
          geometryPositionsUnchanged=True, materialAssignmentsUnchanged=True, uvAssociationsUnchanged=True,
          correction='Swap return corners 1/2 and reverse their imported normals. Preserve tangent/UV corner associations.',
          authorFrozenPackageChanged=False, additionalArtAttempt=False, installed=False, gpuVerified=False))
    print('Corrected 283 return-face windings/normals in an engineering copy; vertices unchanged.')


if __name__ == '__main__': main()
