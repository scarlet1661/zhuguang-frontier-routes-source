"""Read-only relay candidate admission against raw installed-source primitives."""
import importlib.util
import itertools
import json
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('outer_fbx', L / 'Tools/Outer561/review.py')
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)
np, Image, read, sha, write, unpack, fp = h.np, h.Image, h.read, h.sha, h.write, h.unpack, h.fp
P = L.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-12-silent-relay-surfaces-v1/candidate-main-p0'
E = L / 'Automation/Evidence/Relay565'
C = L / 'Docs/ArtContracts/ART-WORLD-12-silent-relay-surfaces-main565.json'
PERMS = np.array(list(itertools.permutations(range(3))))


def components(a):
    todo = set(range(len(a['indices'])))
    solids = []
    while todo:
        first = todo.pop()
        faces, vs, more = {first}, set(a['indices'][first]), True
        while more:
            more = {i for i in todo if vs.intersection(a['indices'][i])}
            for i in more:
                vs.update(a['indices'][i])
            faces.update(more)
            todo.difference_update(more)
        fs = np.array(sorted(faces))
        tri = a['tris'][fs]
        center = a['vertices'][list(vs)].mean(0)
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= np.linalg.norm(n, axis=1)[:, None]
        n *= np.where(np.sum(n * (center - tri[:, 0]), axis=1) > 0, -1., 1.)[:, None]
        # Each independent box/beam/cylinder/cone is convex in the source.
        assert np.max(np.einsum('pfa,fa->pf', a['vertices'][list(vs)][:, None, :] - tri[None, :, 0, :], n)) < .0002
        slots = set(a['slots'][fs])
        assert len(slots) == 1
        solids.append(dict(points=tri[:, 0], normals=n, slot=slots.pop(), faces=fs,
                           prism=len(faces) != 12))
    return solids


def freeze(package, expected):
    assert sha(package / 'SHA256SUMS.txt') == expected
    listed = {}
    for line in (package / 'SHA256SUMS.txt').read_text('utf8').splitlines():
        digest, name = line.split(None, 1)
        name = name.lstrip('*')
        p = (package / name).resolve()
        assert p.is_relative_to(package.resolve()) and sha(p) == digest, name
        assert name not in listed
        listed[name] = digest
    assert set(listed) | {'SHA256SUMS.txt'} == {p.relative_to(package).as_posix() for p in package.rglob('*') if p.is_file()}
    return len(listed) + 1


def expected_native(z):
    native = z['tris'] * np.array([1., -1., 1.])
    normals = z['normals'] * np.array([1., -1., 1.])
    uv = z['uv'].copy()
    uv[:, :, 1] = 1 - uv[:, :, 1]
    return dict(triangles=native.tolist(), normals=normals.tolist(), uv=uv.tolist(), slots=z['slots'].tolist()), native


def main():
    count = freeze(P, '4b93c0c4af29afbda93f124074769c9c35636c84807055bc41e773305485ec9e')
    b, c = read(P / 'binding.json'), read(C)
    assert b['contract']['sha256'] == sha(C)
    assert {x['instance'] for x in b['rows']} == set(c['scope']['main'])
    parts, expected, seen = [], {}, set()
    for row in b['rows']:
        r = next(x for x in c['scope']['parts'] if x['id'] == row['instance'])
        assert row['assembly'] == r['assembly']
        for key in ('source', 'installed'):
            assert sha(Path(r[key]['path'])) == r[key]['sha256']
        assert row['installed']['source'] == r['source'] and row['installed']['native'] == r['installed']
        if row['piece'] in seen:
            continue
        seen.add(row['piece'])
        src = P / row['candidate']['fbx']
        assert sha(src) == row['candidate']['sha256']
        a, z = unpack(Path(r['source']['path'])), unpack(src)
        assert fp(a['model']) == fp(z['model'])
        assert a['names'] == z['names'] == r['slots']
        assert [fp(x) for x in a['materials']] == [fp(x) for x in z['materials']]
        assert np.isfinite(z['tris']).all() and np.isfinite(z['uv']).all()
        uv_only = row['mode'] == 'uv-only'
        solids, maximum, prism_count = [], 0., 0
        if uv_only:
            assert fp(a['objects'], ('UV','UVIndex','Tangents','Binormals')) == fp(z['objects'], ('UV','UVIndex','Tangents','Binormals'))
        else:
            solids = components(a)
            maximum = -1e10
            for ti, (tri, slot) in enumerate(zip(z['tris'], z['slots'])):
                error = min(np.max(np.einsum('pfa,fa->pf', tri[:, None, :] - s['points'][None, :, :], s['normals']))
                            for s in solids if s['slot'] == slot)
                maximum = max(maximum, float(error))
                assert error < .0002, (row['piece'], ti, 'outside original primitive', error)
            edges = Counter()
            for tri in z['tris']:
                for v, w in zip(tri, np.roll(tri, -1, axis=0)):
                    edges[(tuple(v.round(4)), tuple(w.round(4)))] += 1
            assert all(n == edges[(w, v)] for (v, w), n in edges.items()), (row['piece'], 'open or inconsistent edges')
            prism_count = 0
            for s in solids:
                if not s['prism']:
                    continue
                for fi in s['faces']:
                    errs = np.max(np.abs(z['tris'][:, PERMS] - a['tris'][fi]), axis=(2, 3))
                    zi, pi = np.unravel_index(np.argmin(errs), errs.shape)
                    assert errs[zi, pi] < 1e-6 and z['slots'][zi] == a['slots'][fi]
                    assert np.max(np.abs(z['normals'][zi][PERMS[pi]] - a['normals'][fi])) < 1e-6
                    prism_count += 1
        normals = np.cross(z['tris'][:, 1] - z['tris'][:, 0], z['tris'][:, 2] - z['tris'][:, 0])
        area = np.linalg.norm(normals, axis=1)
        assert np.all(area > 1e-7)
        normals /= area[:, None]
        dot = float(np.min(np.sum(normals[:, None, :] * z['normals'], axis=2)))
        assert dot > 0 and np.allclose(np.linalg.norm(z['normals'], axis=2), 1, atol=1e-5)
        bounds = float(max(np.abs(a['vertices'].min(0) - z['vertices'].min(0)).max(),
                           np.abs(a['vertices'].max(0) - z['vertices'].max(0)).max()))
        assert bounds < .0002
        expected[row['piece']], native = expected_native(z)
        parts.append(dict(name=row['piece'], source=str(src), sourceSHA=sha(src), baseline=r['activeAsset'],
            baselineSHA=r['installed']['sha256'], candidate=row['candidate']['suggestedAsset'],
            slots=r['slots'], materials=[x['candidate'] for x in row['slots']], triangles=len(z['tris']),
            oldTriangles=len(a['tris']), sourceSolids=len(solids), originalPrismTriangles=prism_count,
            containmentErrorCm=maximum, boundsErrorCm=bounds, normalMinDot=dot, uvOnly=uv_only, fullPrecisionUV=True,
            nativeMin=native.reshape(-1, 3).min(0).tolist(), nativeMax=native.reshape(-1, 3).max(0).tolist()))
    assert len(parts) == 4 and sum(x['triangles'] - x['oldTriangles'] for x in parts) == 896
    textures = []
    for param, rel in next(iter(b['materialInstances'].values()))['textures'].items():
        p = P / rel
        with Image.open(p) as im:
            assert im.size == (2048, 2048) and im.mode in ('RGB', 'RGBA')
        textures.append(dict(name=p.stem, path=str(p), sha256=sha(p), param=param, size=2048))
    result = dict(passed=True, package=str(P), packageSHA256=sha(P / 'SHA256SUMS.txt'), files=count,
        contractSHA256=sha(C), parts=parts, textures=textures, materialInstances=b['materialInstances'],
        sharedDependencies=[], rows=b['rows'], netAddedTriangles=896, netAddedInstanceTriangles=1600,
        sourceSolids=sum(x['sourceSolids'] for x in parts), installed=False, unrealVerified=False, gpuVerified=False,
        visualReview='CPU preview separately reviewed; ordinary-client visual acceptance pending.')
    write(E / 'main-review.json', result)
    write(E / 'native-expected.json', expected)
    print(json.dumps(dict(passed=True, files=count, meshes=4, sourceSolids=result['sourceSolids'], added=896)))


if __name__ == '__main__':
    main()
