"""Check author handoff provenance and proposed cameras without launching a renderer."""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
OUT = LAB / 'Automation/Evidence/Detail509'
sys.path.insert(0, str(Path(__file__).parent))
import prepare
import numpy as np
from shared_markdown import crlf


def ray_hit(triangles, origin, direction):
    a = triangles[:, 0]
    e1 = triangles[:, 1] - a
    e2 = triangles[:, 2] - a
    h = np.cross(direction, e2)
    det = np.einsum('ij,ij->i', e1, h)
    good = np.abs(det) > 1e-9
    inv = np.zeros_like(det)
    inv[good] = 1.0 / det[good]
    s = origin - a
    u = inv * np.einsum('ij,ij->i', s, h)
    q = np.cross(s, e1)
    v = inv * (q @ direction)
    distance = inv * np.einsum('ij,ij->i', e2, q)
    valid = good & (u >= -1e-8) & (v >= -1e-8) & (u + v <= 1 + 1e-8) & (distance > 1e-5)
    distance[~valid] = np.inf
    i = int(np.argmin(distance))
    return i, float(distance[i])


def main():
    c = prepare.read(prepare.CONTRACT)
    b = prepare.read(OUT / 'baseline.json')
    refs = [c['baseline'], b['package'], b['runtimeBinding']] + b['installedMeshes'] + b['references']
    refs += [x['source'] for x in b['meshInventory'].values()] + b['baselineImages']
    for r in refs:
        assert prepare.sha(r['path']) == r['sha256'], 'Source changed: ' + r['path']
    triangles, owners = [], []
    # Raycast directly against locked source FBX, double-sided. Do not rely on painted details.
    for name in ['SM_C03_Cooling_A', 'SM_C03_Cooling_B', 'SM_C03_Interior', 'SM_C03_Deck']:
        prepare.source.SRC[name] = str(prepare.P8 / 'fbx' / (name + '.fbx'))
        d = prepare.source.load(name)
        for f, (s, e) in enumerate(zip(d['starts'], d['ends'])):
            poly = d['V'][d['corner'][s:e + 1]] * [1, -1, 1]
            for j in range(1, len(poly) - 1):
                triangles.append([poly[0], poly[j], poly[j + 1]])
                owners.append((name, d['piece'][f]))
    triangles = np.asarray(triangles)
    views = []
    for view in c['views']:
        eye = np.array(view['eyeUECm'], dtype=float)
        direction = np.array(view['targetUECm']) - eye
        direction /= np.linalg.norm(direction)
        i, distance = ray_hit(triangles, eye, direction)
        assert np.isfinite(distance) and owners[i][0] == 'SM_C03_Cooling_A', (view['id'], owners[i], distance)
        views.append(dict(id=view['id'], firstHitMesh=owners[i][0], firstHitPiece=owners[i][1],
            distanceCm=distance, hitUECm=(eye + direction * distance).tolist(),
            result='Centre sightline reaches intended cabinet; lighting, full frustum and candidate appearance untested.'))
    # Known geometric counterexamples: an intervening plate occludes; an off-axis ray misses.
    plate = np.asarray([[[-1., -1., 2.], [1., -1., 2.], [0., 1., 2.]],
                        [[-1., -1., 5.], [1., -1., 5.], [0., 1., 5.]]])
    i, d = ray_hit(plate, np.zeros(3), np.array([0., 0., 1.]))
    assert i == 0 and abs(d - 2.) < 1e-9
    _, d = ray_hit(plate, np.zeros(3), np.array([1., 0., 0.]))
    assert not np.isfinite(d)
    md = []
    for p in [LAB/'Docs/ArtRequests.md', ROOT/'Starship-Interior/docs/并行开发.md', LAB/'Docs/美术资源与优化清单.md']:
        data = p.read_bytes()
        assert data == crlf(data)
        assert data.count(('MAIN509 · 雪鸮可见模型精修目标启动' if p.name != '美术资源与优化清单.md'
                           else 'MAIN509：用户批准雪鸮四批可见模型精修').encode()) == 1
        md.append(dict(path=str(p), sha256=hashlib.sha256(data).hexdigest(), canonicalCRLF=True))
    result = dict(task='MAIN509', passed=True, scope='Preparation only; no candidate acceptance.',
        checkedSourceIdentities=len(refs), views=views, rayCounterexamples=2, sharedMarkdown=md,
        candidateDelivered=(prepare.SHIP/'candidate-p16-coldchain-detail').exists(),
        runtimeChanged=False, gpuUsed=False, buildRequired=False,
        next='Receive Claude candidate; inspect only new geometry/clearance/shading, then isolated native and ordinary-client visuals.')
    (OUT/'preparation-check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k: result[k] for k in ['passed', 'checkedSourceIdentities', 'candidateDelivered', 'gpuUsed', 'buildRequired']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
