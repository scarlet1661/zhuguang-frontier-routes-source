"""One read-only native baseline pass; reuse result while exact inputs remain unchanged."""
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
E = L / 'Automation/Evidence/Hangar556/native-baseline-r2'
T = Path(__file__).parent
sys.path.insert(0, str(L / 'Tools'))
from Workflow.resource_budget import reserve

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_bytes())
def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf8'))

def main():
    contract_path = L / 'Docs/ArtContracts/ART-WORLD-08-haven-hangar-main556.json'
    c = read(contract_path)
    identity = {'contract': sha(contract_path), 'reader': sha(T / 'read_baseline.py')}
    summary = E / 'result.json'
    if summary.exists():
        prior = read(summary)
        assert prior['passed'] and prior['identity'] == identity, 'Existing result identity changed; do not overwrite'
        assert all(sha(L / p) == h for p, h in prior['dependencies'].items()), 'Baseline asset changed'
        assert sha(E / 'baseline.json') == prior['baselineSHA256']
        print('Reused exact read-only native baseline; no new Unreal process.')
        return
    assert not E.exists(), 'Keep failed evidence; review before any new attempt'
    spec = importlib.util.spec_from_file_location('guard556', L / 'Tools/World279/native.py')
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    g.idle(H)
    dependencies = {}
    queue = [p['ueAsset'] for p in c['main']['parts'] + c['backup']['parts']]
    while queue:
        asset = queue.pop()
        rel = 'Content/' + asset.removeprefix('/Game/') + '.uasset'
        if rel in dependencies: continue
        p = L / rel
        if not p.is_file():
            assert p.with_suffix('').is_dir(), ('Missing asset dependency', p)
            continue
        dependencies[rel] = sha(p)
        queue.extend(v.decode() for v in set(re.findall(rb'/Game/[A-Za-z0-9_/-]+', p.read_bytes())) if v.decode() != asset)
    for p in c['main']['parts'] + c['backup']['parts']:
        rel = 'Content/' + p['ueAsset'].removeprefix('/Game/') + '.uasset'
        assert dependencies[rel] == p['nativeAsset']['sha256']
    for rel, h in dependencies.items():
        if (H / rel).exists(): assert sha(H / rel) == h, ('Isolated dependency differs', rel)
    write(E / 'inputs.json', dict(identity=identity, dependencies=dependencies))
    made = []
    try:
        for rel in dependencies:
            p = H / rel
            if not p.exists():
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes((L / rel).read_bytes())
                made.append(rel)
        env = dict(os.environ, WF556_LAB=str(L), WAYFARER_COMMANDLET='1', PYTHONDONTWRITEBYTECODE='1')
        args = [str(g.base.ENGINE / 'Binaries/Win64/UnrealEditor-Cmd.exe'), str(H / 'HostProject.uproject'),
                '-run=pythonscript', '-script=' + str(T / 'read_baseline.py'), *g.FLAGS]
        with reserve('texture', timeout=45): code = g.hidden(args, H, env, 'read', E)
        assert code == 0 and read(E / 'baseline.json')['passed'], 'Native baseline failed; see read.log'
        assert all(sha(H / rel) == h for rel, h in dependencies.items()), 'Read-only host input changed'
        write(summary, dict(task='MAIN556', passed=True, identity=identity, dependencies=dependencies,
                            baselineSHA256=sha(E / 'baseline.json'), parts=20,
                            candidateValidated=False, gpuVerified=False, installed=False))
    finally:
        assert all(sha(L / rel) == h for rel, h in dependencies.items()), 'Production asset changed'
        for rel in made:
            p = H / rel
            assert p.resolve().is_relative_to(H.resolve()) and sha(p) == dependencies[rel]
            p.unlink()
        write(E / 'protection.json', dict(productionUnchanged=True, temporaryCopiesRemoved=len(made),
                                         personalSaveAccessed=False, runtimeCodeChanged=False, gpuUsed=False))
    print('20 current assets read under NullRHI; baseline ready for candidate comparison.')

if __name__ == '__main__': main()
