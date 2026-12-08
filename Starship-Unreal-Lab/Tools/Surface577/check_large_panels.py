"""Independent frozen-FBX checks for the sole approved 12 cm panel candidate."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import sys
from pathlib import Path
from collections import Counter
import numpy as np

sys.dont_write_bytecode = True
from diagnose import L, A, E, read, write, sha, ref, module
sys.path.insert(0, str(L / 'Tools/Workflow'))
import handoff

P = A / 'ART-K01-01-exterior-refinement-v1/candidate-large-panels-p2'
O = E / 'large-panels'
C = L / 'Docs/ArtContracts/ART-K01-01-large-panels-main577.json'


def edges(vertices, triangles):
    # Match physical boundary segments, not only an author's edge count.
    rounded = np.round(vertices * 100, 5)
    counts = Counter()
    for tri in rounded[triangles]:
        for i in range(3):
            a, b = tuple(tri[i]), tuple(tri[(i+1) % 3])
            counts[tuple(sorted((a, b)))] += 1
    return {edge for edge, n in counts.items() if n == 1}, sum(n > 2 for n in counts.values())


def main():
    corrected = '--corrected' in sys.argv
    suffix = '-corrected' if corrected else ''
    assert not (O / ('cpu'+suffix+'.json')).exists(), 'Reuse existing result if inputs have not changed.'
    entries = handoff.verify(P, 'de737cdae98ad6cc3d5c680ba391bf9f9dc6e5751475efff4fbc1e68637cd044')
    contract = read(C); binding = read(P / 'binding.json'); mapping = read(P / 'change-map.json')
    assert binding['contract']['sha256'] == sha(C)
    old_path = Path(contract['main']['mesh']['path']); new_path = P / binding['replace']['fbx']
    assert sha(old_path) == contract['main']['mesh']['sha256']
    assert sha(new_path) == binding['replace']['fbxSha256'] == mapping['candidate']
    if corrected:
        fix = read(O / 'corrected/correction.json')
        assert fix['passed'] and sha(new_path) == fix['source']['sha256']
        new_path = Path(fix['corrected']['path'])
        assert sha(new_path) == fix['corrected']['sha256']
    parser = module('largePanels577Reader', old_path.parent.parent / 'source/k1_fbx.py')
    def load(path):
        top = parser.parse_fbx(str(path))
        m = parser.batch_models(str(path), top=top, wanted={'part_02484'})['part_02484']
        assert np.all(m['sizes'] == 3)
        return m, parser.global_settings(top)
    old, settings0 = load(old_path); new, settings1 = load(new_path)
    assert settings0 == settings1 and old['lcl'] == new['lcl'] and old['slots'] == new['slots']
    assert len(old['starts']) == 6979 and len(new['starts']) == 7443
    assert len(new['starts'])-len(old['starts']) <= contract['main']['resources']['addedTrianglesMax']
    ti0 = old['starts'][:, None] + np.arange(3); ti1 = new['starts'][:, None] + np.arange(3)
    p0 = old['V'][old['corners'][ti0]]; p1 = new['V'][new['corners'][ti1]]
    changed = {r['sourceTriangle']: r['replacedBy'] for r in mapping['changed']}
    assert len(changed) == len(mapping['changed']) == 89
    assert set(changed) <= set(contract['main']['sourceTriangles'])
    assert set(old['UV']) == set(new['UV']) and len(old['UV']) == 2
    index = 0; kept = 0; maximum = 0.; maximum_out = 0.; worst_bary = 0.
    replacement_ids = []
    for i in range(len(p0)):
        if i not in changed:
            assert np.array_equal(p0[i], p1[index]), ('unchanged-position', i)
            # The writer canonicalizes these tables to 12 decimal places.
            # Its 'corner-identical' claim is therefore not bitwise equality.
            assert np.array_equal(np.round(old['N'][ti0[i]], 12), new['N'][ti1[index]]), ('unchanged-normal-at-writer-precision', i)
            assert old['mat'][i] == new['mat'][index]
            for layer in old['UV']:
                assert np.array_equal(np.round(old['UV'][layer][ti0[i]], 12), new['UV'][layer][ti1[index]]), ('unchanged-uv-at-writer-precision', i, layer)
            index += 1; kept += 1; continue
        ids = [r['candidateTriangle'] for r in changed[i]]
        assert ids == list(range(index, index + len(ids)))
        assert np.all(new['mat'][ids] == old['mat'][i]) and old['mat'][i] == 4
        replacement_ids += ids
        layer = max(old['UV'], key=lambda k: abs(np.linalg.det((old['UV'][k][ti0[i]][1:]-old['UV'][k][ti0[i]][0]).T)))
        uv0 = old['UV'][layer][ti0[i]]
        matrix = (uv0[1:] - uv0[0]).T
        assert abs(np.linalg.det(matrix)) > 1e-14, ('degenerate-source-uv', i)
        uv1 = new['UV'][layer][ti1[ids]].reshape(-1, 2)
        v = np.linalg.solve(matrix, (uv1 - uv0[0]).T).T
        weights = np.column_stack((1-v.sum(axis=1), v))
        worst_bary = min(worst_bary, float(weights.min()))
        assert weights.min() >= -1e-6 and weights.max() <= 1+1e-6, ('out-of-source-face', i)
        for k in old['UV']:
            expected_uv = weights @ old['UV'][k][ti0[i]]
            assert np.max(np.abs(expected_uv-new['UV'][k][ti1[ids]].reshape(-1, 2))) < 1e-7, ('uv-island-shift', i, k)
        source_positions = weights @ p0[i]
        delta_cm = (p1[ids].reshape(-1, 3) - source_positions) * 100
        normal = old['N'][ti0[i]].mean(axis=0); normal /= np.linalg.norm(normal)
        maximum_out = max(maximum_out, float((delta_cm @ normal).max()))
        maximum = max(maximum, float(np.linalg.norm(delta_cm, axis=1).max()))
        assert maximum_out <= .001 and maximum <= 12.001, ('outside-depth', i, maximum_out, maximum)
        # Winding compared in the source coordinate system (before handedness conversion).
        source_normal = np.cross(p0[i, 1]-p0[i, 0], p0[i, 2]-p0[i, 0])
        normals = np.cross(p1[ids, 1]-p1[ids, 0], p1[ids, 2]-p1[ids, 0])
        assert np.all(normals @ source_normal > 0), ('flipped-or-degenerate', i)
        index += len(ids)
    assert index == len(p1) and kept == 6890
    e0, nm0 = edges(old['V'], old['corners'][ti0]); e1, nm1 = edges(new['V'], new['corners'][ti1])
    assert e0 == e1 and nm0 == nm1 == 0, 'New open boundary or non-manifold edge'
    assert np.allclose(p0.min(axis=(0, 1)), p1.min(axis=(0, 1)), rtol=0, atol=1e-10)
    assert np.allclose(p0.max(axis=(0, 1)), p1.max(axis=(0, 1)), rtol=0, atol=1e-10)
    O.mkdir(exist_ok=True)
    np.savez_compressed(O / ('expected'+suffix+'.npz'), positions=p1, normals=new['N'][ti1],
        uv0=new['UV'][list(new['UV'])[0]][ti1], uv1=new['UV'][list(new['UV'])[1]][ti1],
        materials=new['mat'], changedTriangleIds=np.array(replacement_ids))
    report = dict(passed=True, package=str(P), packageSha256sums=sha(P/'SHA256SUMS.txt'), files=len(entries)+1,
        source=ref(old_path), candidate=ref(new_path), contract=ref(C), tool=ref(Path(__file__)),
        trianglesBefore=len(p0), trianglesAfter=len(p1), changedSourceFaces=len(changed), unchangedFaces=kept,
        maximumDisplacementCm=maximum, maximumOutwardCm=maximum_out, minimumBarycentric=worst_bary,
        openBoundarySegments=len(e1), exactBoundarySetPreserved=True, nonManifold=nm1,
        slots=new['slots'], bothUVLayersPreservedBySourceBarycentrics=True,
        normalUvPreservation='Exactly original arrays rounded to the writer\'s 12 decimal places; not bitwise identical. See source-precision-finding.json.',
        expected=ref(O/('expected'+suffix+'.npz')), engineeringCorrection=ref(O/'corrected/correction.json') if corrected else None,
        limitations=['Not yet native or GPU accepted.', 'New-face self/actual-neighbour intersections require separate geometry review.',
                    'No native tangent or shading acceptance asserted here.'],
        installed=False, unrealVerified=False, gpuVerified=False)
    write(O/('cpu'+suffix+'.json'), report)
    print({k:report[k] for k in ('passed','files','trianglesAfter','unchangedFaces','maximumDisplacementCm','openBoundarySegments')})


if __name__ == '__main__': main()
