"""Import reviewed, content-pinned MAIN577 inputs in the existing isolated host.

An engineering snapshot can be imported before author freezing. It cannot be
published until matched to the frozen handoff and visually accepted.
"""
import hashlib
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
H = L / 'Automation/Work/Release382Assets'
E = L / 'Automation/Evidence/Surface577/supports'
TARGET = 'Content/World428/Pad577'
RUN = 'native-r2'
sys.path.insert(0, str(L / 'Tools'))
from Workflow.resource_budget import reserve


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_bytes())
def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode())


def main():
    out = E / RUN
    assert not out.exists(), 'Preserve the previous native attempt'
    review = read(E / 'main-review.json')
    assert review['passed'] and review['parts']
    assert review['packages'] or review.get('draftSnapshotPinned') is True
    for source in review.get('snapshotSources', []):
        assert sha(Path(source['path'])) == source['sha256']
    for package in review['packages']:
        assert sha(Path(package['package']) / 'SHA256SUMS.txt') == package['SHA256SUMS']
    assert not (H / TARGET).exists(), 'Do not overwrite existing isolated work'
    for part in review['parts']:
        assert part['candidate'].startswith('/Game/World428/Pad577/')
    spec = importlib.util.spec_from_file_location('surface577_guard', L / 'Tools/World279/native.py')
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)
    guard.idle(H)

    dependencies = {}
    queue = [item['parent'] for item in review['materialInstances'].values()]
    queue += review.get('sharedDependencies', [])
    while queue:
        asset = queue.pop()
        rel = 'Content/' + asset.removeprefix('/Game/') + '.uasset'
        if rel in dependencies:
            continue
        path = L / rel
        if not path.is_file():
            assert path.with_suffix('').is_dir(), ('Missing asset dependency', path)
            continue
        dependencies[rel] = sha(path)
        queue.extend(x.decode() for x in set(re.findall(rb'/Game/[A-Za-z0-9_/-]+', path.read_bytes()))
                     if x.decode() != asset)
    for rel, digest in dependencies.items():
        if (H / rel).exists():
            assert sha(H / rel) == digest, ('Different isolated dependency', rel)
    baseline = {
        p['baseline']: sha(L / ('Content/' + p['baseline'].removeprefix('/Game/') + '.uasset'))
        for p in review['parts']
    }
    write(out / 'dependencies.json', dependencies)
    made = []
    try:
        for rel in dependencies:
            path = H / rel
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((L / rel).read_bytes())
                made.append(rel)
        for phase in ('create', 'reload'):
            env = dict(os.environ, WF561_LAB=str(L), WF561_PHASE=phase, WF561_RUN=RUN,
                       WAYFARER_COMMANDLET='1', PYTHONDONTWRITEBYTECODE='1')
            args = [str(guard.base.ENGINE / 'Binaries/Win64/UnrealEditor-Cmd.exe'),
                    str(H / 'HostProject.uproject'), '-run=pythonscript',
                    '-script=' + str(Path(__file__).with_name('native_supports.py')), *guard.FLAGS]
            with reserve('texture', timeout=60):
                code = guard.hidden(args, H, env, phase, out)
            assert code == 0 and read(out / (phase + '.json'))['passed'], phase
        assets = {p.relative_to(H).as_posix(): sha(p) for p in (H / TARGET).rglob('*.uasset')}
        expected = len(review['parts']) + len(review['textures']) + len(review['materialInstances'])
        assert len(assets) == expected, (len(assets), expected)
        write(out / 'assets.json', dict(passed=True, assets=assets, packages=review['packages'],
              importedAndReopened=True, unrealVerified=True, gpuVerified=False, installed=False,
              frozenHandoffMatched=bool(review['packages']), snapshotSources=review.get('snapshotSources', [])))
    finally:
        assert all(sha(L / rel) == digest for rel, digest in dependencies.items())
        assert all(sha(L / ('Content/' + asset.removeprefix('/Game/') + '.uasset')) == digest
                   for asset, digest in baseline.items())
        for rel in made:
            path = H / rel
            assert path.resolve().is_relative_to(H.resolve()) and sha(path) == dependencies[rel]
            path.unlink()
        write(out / 'protection.json', dict(productionUnchanged=True,
              temporaryCopiesRemoved=len(made), personalSaveAccessed=False))
    print('Content-pinned surface inputs imported and reopened in isolation; production unchanged.')


if __name__ == '__main__':
    main()
