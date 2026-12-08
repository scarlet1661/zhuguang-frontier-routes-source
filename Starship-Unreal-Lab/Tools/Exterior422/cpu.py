"""T2 frozen delivery: verify only new UV/material delta against accepted MAIN417."""
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
ART = ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1'
PKG = ART / 'candidate-top-aft-p0'
OUT = LAB / 'Automation/Evidence/Exterior422/cpu.json'
IDENTITY = 'a7757951fad2b336996a6945c69b34535d742f8c56ac64a875771b45c5dca1b2'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def properties(nodes, prefix=''):
    result, counts = {}, {}
    for name, props, kids in nodes:
        index = counts.get(name, 0)
        counts[name] = index + 1
        here = f'{prefix}{name}[{index}]'
        for n, value in enumerate(props):
            result[f'{here}/p{n}'] = value
        result.update(properties(kids, here + '/'))
    return result


def main():
    require(not OUT.exists(), 'Existing receipt retained; do not rerun unchanged delivery')
    require(sha(PKG / 'SHA256SUMS.txt') == IDENTITY, 'Delivery identity changed')
    listed = {}
    for line in (PKG / 'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        digest, name = line.split(maxsplit=1)
        name = name.lstrip('*')
        file = (PKG / name).resolve()
        require(file.is_relative_to(PKG.resolve()) and file.is_file(), 'Unsafe/missing package path')
        require(name not in listed and sha(file) == digest, 'Package file identity: ' + name)
        listed[name] = digest
    actual = {p.relative_to(PKG).as_posix() for p in PKG.rglob('*') if p.is_file()}
    require(actual == set(listed) | {'SHA256SUMS.txt'}, 'Unexpected/missing package files')
    base = ART / 'candidate-starboard-hull-p0/fbx/part_02484.fbx'
    require(sha(base) == 'a98728f40414743b642ee266922dac18de3261861cc4ff7ee2690a99df03a959', 'MAIN417 base changed')
    contract = LAB / 'Docs/ArtContracts/ART-K01-01-top-aft-main421-r1.json'
    require(sha(contract) == 'c4dfea017a833511dddbf1322aaf84a5a4f45842c03f009c83cef4474cf37053', 'Production contract changed')
    reader = ART / 'candidate-port-section-p0/source/k1_fbx.py'
    spec = importlib.util.spec_from_file_location('accepted_fbx_reader', reader)
    f = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(f)
    candidate = PKG / 'fbx/part_02484.fbx'
    bt, ct = f.parse_fbx(base), f.parse_fbx(candidate)
    bp, cp = properties(bt), properties(ct)
    require(bp.keys() == cp.keys(), 'FBX record schema changed')
    changed = [k for k in bp if not np.array_equal(bp[k], cp[k])]
    prefix = 'Objects[0]/Geometry[0]/'
    allowed = {prefix + p for p in (
        'LayerElementMaterial[0]/Materials[0]/p0',
        'LayerElementUV[0]/UV[0]/p0',
        'LayerElementUV[0]/UVIndex[0]/p0')}
    require(set(changed) == allowed, 'Unexpected FBX property changes: ' + repr(changed))
    b = f.batch_models(base, top=bt)['part_02484']
    c = f.batch_models(candidate, top=ct)['part_02484']
    require(c['slots'] == b['slots'] and len(c['slots']) == 5 and len(f.triangles(c)) == 6979, 'Slots/triangles changed')
    selected = np.array(json.loads(contract.read_bytes())['sourceScope']['baseTriangleIds'], dtype=int)
    require(len(selected)==398 and len(set(selected))==398, 'Contract selection')
    require(np.array_equal(np.flatnonzero(b['mat'] != c['mat']), selected), 'Material selection escaped approved 398 faces')
    require(np.all(b['mat'][selected] == 1) and np.all(c['mat'][selected] == 3), 'Material destination')
    mask = np.zeros(len(c['corners']), dtype=bool)
    for i in selected:
        mask[c['starts'][i]:c['starts'][i] + c['sizes'][i]] = True
    require(list(b['UV']) == list(c['UV']) and len(c['UV']) == 2, 'UV channels')
    uv0 = c['UV'][next(iter(c['UV']))]
    for i, key in enumerate(c['UV']):
        keep = ~mask if i == 0 else np.ones(len(mask), dtype=bool)
        require(np.array_equal(b['UV'][key][keep], c['UV'][key][keep]), 'Unselected UV0 / UV1 changed')
        require(np.isfinite(c['UV'][key]).all(), 'Nonfinite UV')
    px = np.column_stack((uv0[mask, 0] * 2048, (1 - uv0[mask, 1]) * 2048))
    require(np.all(px >= [602, 655]) and np.all(px <= [665, 728]), 'UV outside approved region')
    reuse = json.loads((PKG / 'data/reuse.json').read_text('utf-8'))
    require(reuse['materialInstance'] == '/Game/Exterior408/Materials/MI_K01Port', 'Material reference')
    require(reuse['parent'] == '/Game/Exterior408/Materials/M_K01_Surface', 'Parent reference')
    require(all(reuse[k] == 0 for k in ('newTextures', 'newSlots', 'newMaterialInstances')), 'Unexpected new material resources')
    require([(r['asset'], r['sha256']) for r in reuse['textures']] == [
        ('/Game/Exterior408/Textures/T_BaseColor', '7550a156762c1b63938acfbeb425c46773885fe39360142777eb2d5dde88e8ee'),
        ('/Game/Exterior408/Textures/T_ORM', '37fb113dc2d2901a7f6578b9867c6ac219031c4571b275232a15412a41837d68')], 'Accepted texture references changed')
    report = dict(task='MAIN422', cpuDeltaPassed=True, manifestSha256=IDENTITY,
        fileCount=len(actual), candidateSha256=sha(candidate), baseSha256=sha(base),
        changedRecords=changed, selectedTriangles=398, triangles=6979, slots=c['slots'],
        protectedUv0Corners=int((~mask).sum()), uvPixelMin=px.min(axis=0).tolist(), uvPixelMax=px.max(axis=0).tolist(),
        reusedEvidence=['Exterior418 geometry/mapping/budget', 'Exterior419 preparation acceptance'],
        authorReports='CPU 20 checks, Blender reimport and mip report read but not rerun',
        limitations=['Native T2 import pending', 'Visual improvement pending',
            'Author reports mip6 bleed; record for visual review, not an automatic rework',
            'Retained tangent basis is permitted only with current no-normal/no-anisotropy material'],
        unrealVerified=False, gpuVerified=False, installed=False)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
