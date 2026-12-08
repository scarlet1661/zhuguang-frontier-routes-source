"""Small synthetic-package checks. No author files, Unreal, GPU or player data."""
import copy
import json
from pathlib import Path
import tempfile

import receive as r


def run():
    work = r.LAB / 'Automation/Evidence/Exterior412/tool-check'
    work.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='fixture-', dir=work)).resolve()
    assert root.is_relative_to(work.resolve())
    base = {'parts': {
        'part_02488': {'fbx': 'fbx/part_02488.fbx', 'slotMaterials': dict.fromkeys(r.SLOTS['part_02488'], 'K01Starboard')},
        'part_02479': {'fbx': 'fbx/part_02479.fbx', 'slotMaterials': dict.fromkeys(r.SLOTS['part_02479'], 'K01Port')}},
        'textures': {'bc': 'textures/BC.png', 'orm': 'textures/ORM.png'},
        'materials': {'K01Starboard': {}, 'K01Port': {}}}
    results = []

    def package(spec):
        files = {'data/candidate.json': json.dumps(spec).encode(),
                 'fbx/part_02488.fbx': b'synthetic FBX identity fixture, not a model',
                 'fbx/part_02479.fbx': b'synthetic cowl identity fixture, not a model',
                 'textures/BC.png': b'synthetic texture identity fixture, not a PNG',
                 'textures/ORM.png': b'synthetic ORM identity fixture, not a PNG'}
        if 'n' in spec.get('textures', spec['materials']['K01Starboard']):
            files['textures/N.png'] = b'synthetic normal identity fixture'
        for name, data in files.items():
            p = root / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data)
        manifest = '\n'.join(r.sha(root / n) + '  ' + n for n in sorted(files)) + '\n'
        (root / 'SHA256SUMS.txt').write_text(manifest, 'utf-8')
        return r.sha(root / 'SHA256SUMS.txt')

    def rejected(name, call, message):
        try:
            call()
        except ValueError as exc:
            assert message in str(exc), (name, str(exc))
            results.append({'name': name, 'passed': True})
        else:
            raise AssertionError('Accepted invalid input: ' + name)

    digest = package(base)
    before = {p.relative_to(root).as_posix(): r.sha(p) for p in root.rglob('*') if p.is_file()}
    plan = r.prepare(root, digest)
    assert plan['newAssetCount'] == 5 and plan['bindingPlanReady']
    assert not any(plan[k] for k in ['nativeImportReady', 'nativeExecuted', 'gpuVerified', 'installed'])
    assert {p.relative_to(root).as_posix(): r.sha(p) for p in root.rglob('*') if p.is_file()} == before
    results.append({'name': 'five-assets-private-shoulder-reused-cowl-read-only', 'passed': True})
    rejected('native-slot-order', lambda: r.binding_paths('part_02479', list(reversed(r.SLOTS['part_02479']))), 'slot names/order')
    spec = copy.deepcopy(base)
    spec['parts']['part_02488']['slotMaterials'] = dict.fromkeys(r.SLOTS['part_02488'], 'K01Port')
    rejected('shoulder-cannot-bind-left-atlas', lambda: r.layout(spec), 'Shoulder must not')
    spec = copy.deepcopy(base); spec['materials']['K01Port'] = {'cyclesScale': {'rough_scale': 0.5}}
    rejected('left-material-retune', lambda: r.layout(spec), 'cannot be retuned')
    spec = copy.deepcopy(base); spec['parts']['part_02484'] = spec['parts']['part_02488']
    rejected('extra-hull-part', lambda: r.layout(spec), 'Exactly two')
    rejected('outside-package-reference', lambda: r.package_file(root, '../original.fbx'), 'stay relative')
    nested = copy.deepcopy(base)
    nested.pop('textures')
    nested['materials'] = {
        'K01Starboard': {'instance': 'MI_K01StarboardShoulder', 'parent': r.PARENT,
                        'bc': 'textures/BC.png', 'orm': 'textures/ORM.png'},
        'K01Port': {'instance': 'MI_K01Port', 'reused': True,
                    'bc': '../../../candidate-port-section-p0/textures/T_K01Port_BC.png',
                    'orm': '../../../candidate-port-section-p0/textures/T_K01Port_ORM.png'}}
    plan_nested = r.prepare(root, package(nested))
    assert plan_nested['parts'] == plan['parts'] and plan_nested['textures'] == plan['textures']
    assert plan_nested['authorTextureLayout'] == 'per-material'
    results.append({'name': 'per-material-draft-same-bindings-no-author-rewrite', 'passed': True})
    conflict = copy.deepcopy(nested); conflict['textures'] = {'bc': 'textures/other.png', 'orm': 'textures/ORM.png'}
    rejected('conflicting-texture-layouts', lambda: r.normalize(conflict), 'Conflicting')
    unknown_reuse = copy.deepcopy(nested); unknown_reuse['materials']['K01Port']['bc'] = '../../../PlayerData/campaign.png'
    rejected('unknown-external-reuse', lambda: r.normalize(unknown_reuse), 'Unknown left')
    digest = package(base)
    (root / 'fbx/part_02488.fbx').write_bytes(b'changed after freeze')
    rejected('changed-frozen-input', lambda: r.prepare(root, digest), 'changed frozen file')
    digest = package(base)
    (root / 'textures/ORM.png').unlink()
    rejected('missing-orm', lambda: r.prepare(root, digest), 'Missing/escaping')
    spec = copy.deepcopy(base); spec['textures']['n'] = 'textures/N.png'
    plan = r.prepare(root, package(spec))
    assert plan['requiresNormalParentAdaptation'] and not plan['bindingPlanReady'] and plan['newAssetCount'] is None
    results.append({'name': 'optional-normal-never-silently-ignored', 'passed': True})
    # Only remove this bounded, non-linked disposable fixture, retaining the report.
    assert root.is_relative_to(work.resolve()) and not root.is_symlink()
    paths = list(root.rglob('*'))
    assert all(p.resolve().is_relative_to(root) and not p.is_symlink() for p in paths)
    for p in sorted(paths, key=lambda x: len(x.parts), reverse=True):
        p.unlink() if p.is_file() else p.rmdir()
    root.rmdir()
    report = {'passed': True, 'checks': results, 'fixtureOnly': True,
              'scope': 'Checksum/path/binding boundary checks; not FBX, texture or Unreal acceptance.',
              'temporaryFixtureRemoved': True, 'nativeExecuted': False, 'gpuVerified': False}
    (work / 'result-main414.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', 'utf-8')
    return {'passed': True, 'checks': len(results), 'fixtureRemoved': True}


if __name__ == '__main__':
    print(json.dumps(run()))
