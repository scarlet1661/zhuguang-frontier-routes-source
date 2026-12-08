"""Admit the independently frozen rock-face UV-only backup; reuse main review."""
from review import *


def main():
    D = P.parent / 'candidate-cutface-p0'
    handoff = read(P.parent / 'handoff-main563-cutface.json')
    digest = handoff['deliver']['sha256sums']
    count = freeze(D, digest)
    b, c = read(D / 'binding.json'), read(C)
    assert b['contract']['sha256'] == sha(C) and len(b['rows']) == 1
    row = b['rows'][0]
    r = next(x for x in c['scope']['parts'] if x['id'] == row['instance'])
    assert r['group'] == 'backup' and row['assembly'] == r['assembly']
    for key in ('source', 'installed'):
        assert sha(Path(r[key]['path'])) == r[key]['sha256']
    src = D / row['candidate']['fbx']
    assert sha(src) == row['candidate']['sha256']
    a, z = unpack(Path(r['source']['path'])), unpack(src)
    assert fp(a['objects'], ('UV',)) == fp(z['objects'], ('UV',))
    assert np.allclose(z['uv'], a['uv'] * .25, rtol=0, atol=1e-6)
    expected, native = expected_native(z)
    part = dict(name=row['piece'], source=str(src), sourceSHA=sha(src), baseline=r['activeAsset'],
        baselineSHA=r['installed']['sha256'], candidate=row['candidate']['suggestedAsset'], slots=r['slots'],
        materials=[x['candidate'] for x in row['slots']], triangles=len(z['tris']), oldTriangles=len(a['tris']),
        sourceSolids=0, uvOnly=True, fullPrecisionUV=True,
        nativeMin=native.reshape(-1, 3).min(0).tolist(), nativeMax=native.reshape(-1, 3).max(0).tolist())
    mi = b['materialInstance'].copy()
    textures, params = [], {}
    for short, item in mi['textures'].items():
        param = {'BC': 'BaseColor', 'N': 'Normal', 'ORM': 'ORM'}[short]
        p = L.parent / item['file']
        assert sha(p) == item['sha256']
        with Image.open(p) as im:
            assert im.size == (1024, 1024) and im.mode in ('RGB', 'RGBA')
        textures.append(dict(name=p.stem, path=str(p), sha256=sha(p), param=param, size=1024))
        params[param] = item['file']
    mi['textures'] = params
    result = dict(passed=True, package=str(D), packageSHA256=digest, files=count, contractSHA256=sha(C),
                  parts=[part], textures=textures, materialInstances={'MI_W11_CutFace': mi}, sharedDependencies=[],
                  rows=b['rows'], netAddedTriangles=0, installed=False, unrealVerified=False, gpuVerified=False)
    write(E / 'cutface-review.json', result)
    write(E / 'cutface-native-expected.json', {row['piece']: expected})
    combined = read(E / 'main-review.json')
    combined['parts'] += result['parts']
    combined['textures'] += textures
    combined['materialInstances'].update(result['materialInstances'])
    combined['rows'] += b['rows']
    combined['additionalPackage'] = dict(path=str(D), sha256=digest)
    write(E / 'combined-review.json', combined)
    both = read(E / 'native-expected.json')
    both[row['piece']] = expected
    write(E / 'combined-native-expected.json', both)
    print('CutFace: UV-only; geometry/normals/tangents unchanged. Combined 6 meshes, 6 textures, 3 MI.')


if __name__ == '__main__':
    main()
