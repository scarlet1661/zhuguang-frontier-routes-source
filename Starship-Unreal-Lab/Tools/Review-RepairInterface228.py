"""MAIN228: fixed read-only CPU review of frozen ART-UI-02 P1; no engine/save access."""
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parent
PACKAGE = ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-UI-02-repair-crew-v1/staging-p1'
OUT = PROJECT / 'Automation/Evidence/RepairInterface228-20261029'
OUT.mkdir(parents=True, exist_ok=True)
EXPECTED = '978e4a9ac6cc67aa7fe515bfedfcef3f1571790e4436586daf3c63fc38b5b33e'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def save(name, obj):
    (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def frozen(p):
    actual = {f.relative_to(p).as_posix(): sha(f) for f in p.rglob('*') if f.is_file()}
    rows = {}
    for line in (p / 'SHA256SUMS.txt').read_text(encoding='utf-8-sig').splitlines():
        if not line.strip():
            continue
        digest, rel = line.split(maxsplit=1)
        rel = rel.lstrip('*').replace('\\', '/')
        assert not Path(rel).is_absolute() and '..' not in Path(rel).parts
        assert rel not in rows
        rows[rel] = digest.lower()
    mismatches = [rel for rel, digest in rows.items() if actual.get(rel) != digest]
    extras = sorted(set(actual) - set(rows) - {'SHA256SUMS.txt'})
    assert not mismatches and not extras, (mismatches, extras)
    return {'sha256sums': actual['SHA256SUMS.txt'], 'files': len(actual), 'entries': len(rows), 'hashes': actual}

packs = {'p1': PACKAGE}
for batch in ('b1', 'b2', 'b3'):
    packs[batch] = ROOT / ('Starship-Interior/artifacts/gameplay-art/ART-UI-01-interface-rebuild-v1/staging-' + batch)
before = {k: frozen(p) for k, p in packs.items()}
assert before['p1']['sha256sums'] == EXPECTED and before['p1']['files'] == 38
save('frozen-before.json', before)
private = PROJECT / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
public = private.parent / 'Public'
files = [private / n for n in ('WayfarerColdChain.cpp', 'WayfarerEngineer.cpp', 'WayfarerGameplayEngineer.cpp', 'WayfarerGameplay.cpp', 'WayfarerSession.cpp', 'WayfarerSessionEngineer.cpp', 'WayfarerView.cpp', 'WayfarerInterface225.cpp', 'WayfarerInterface226.cpp', 'WayfarerClientHUD.cpp', 'WayfarerEngineerPawn.cpp')]
files += [public / n for n in ('WayfarerEngineer.h', 'WayfarerGameplay.h')]
source_hashes = {str(f.relative_to(PROJECT)): sha(f) for f in files}
save('source-baseline.json', source_hashes)
cmd = [sys.executable, '-B', str(PACKAGE / 'source/rc_check.py'), str(PACKAGE), str(ROOT), '--package', '--report', str(OUT / 'author-check.json')]
run = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
(OUT / 'author-check.log').write_text(run.stdout + run.stderr, encoding='utf-8')
save('author-check-run.json', {'command': cmd, 'exitCode': run.returncode, 'gpuUsed': False, 'engineLaunched': False})
assert run.returncode == 0, run.stdout + run.stderr
spec = importlib.util.spec_from_file_location('rc_reference', PACKAGE / 'source/rc_model.py')
rm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rm)
cases = [
    {'id': 'E228-01a', 'input': {'docked': True, 'event': 'pump', 'step': 1}, 'action': 'isolate', 'expected': True,
     'source': 'WayfarerColdChain.cpp WFCold::Allowed: Journey available/rendezvous; repair does not require undocked'},
    {'id': 'E228-01b', 'input': {'free_voyage': True, 'credits': 60, 'event': 'pump', 'step': 2, 'spare': True}, 'action': 'replace', 'expected': False,
     'source': 'WayfarerSession.cpp Allowed: available stage and credits <120 rejects replacement'},
]
for c in cases:
    c['referenceActual'] = rm.allowed(rm.base(**c['input']), c['action'])
    c['matchesRuntimeSourceRule'] = c['referenceActual'] == c['expected']
save('reference-discrepancies.json', {'method': 'CPU execution of author reference against source-reviewed authority rules; not native Unreal execution', 'cases': cases})
after = {k: frozen(p) for k, p in packs.items()}
assert before == after
assert source_hashes == {str(f.relative_to(PROJECT)): sha(f) for f in files}
save('frozen-after.json', after)
print(json.dumps({'authorChecks': json.loads((OUT / 'author-check.json').read_text(encoding='utf-8'))['passed'], 'packageFiles': before['p1']['files'], 'referenceDiscrepancies': sum(not c['matchesRuntimeSourceRule'] for c in cases), 'frozenUnchanged': True, 'runtimeSourceUnchanged': True, 'evidence': str(OUT)}, ensure_ascii=False))
