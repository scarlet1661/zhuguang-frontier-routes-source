"""MAIN229 fixed CPU review; frozen art and runtime sources are read-only."""
import csv
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parent
ART = ROOT / 'Starship-Interior/artifacts/gameplay-art'
PACKAGE = ART / 'ART-UI-02-repair-guidance-proposal/staging-p0'
OUT = PROJECT / 'Automation/Evidence/RepairGuidance229-20261029'
EXPECTED = 'b5e1d39f4f53e221638a1fcc0a0cf903865d23ec49ad5bd291368f9023eb8605'
OUT.mkdir(parents=True, exist_ok=True)

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def save(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def snapshot(p):
    actual = {f.relative_to(p).as_posix(): sha(f) for f in p.rglob('*') if f.is_file()}
    expected = {}
    for row in (p / 'SHA256SUMS.txt').read_text(encoding='utf-8-sig').splitlines():
        if not row.strip():
            continue
        digest, rel = row.split(maxsplit=1)
        rel = rel.lstrip('*').replace('\\', '/')
        assert not Path(rel).is_absolute() and '..' not in Path(rel).parts
        assert rel not in expected
        expected[rel] = digest.lower()
    assert all(actual.get(k) == v for k, v in expected.items())
    assert set(actual) == set(expected) | {'SHA256SUMS.txt'}
    return {'files': len(actual), 'entries': len(expected), 'sha256sums': actual['SHA256SUMS.txt'], 'hashes': actual}

packs = {'p0': PACKAGE, 'p1': ART / 'ART-UI-02-repair-crew-v1/staging-p1'}
packs.update({b: ART / ('ART-UI-01-interface-rebuild-v1/staging-' + b) for b in ('b1', 'b2', 'b3')})
before = {k: snapshot(p) for k, p in packs.items()}
assert before['p0']['sha256sums'] == EXPECTED and before['p0']['files'] == 53
save('frozen-before.json', before)
manifest = read(PACKAGE / 'manifest.json')
source = {path: sha(ROOT / path) for path in manifest['sourceSnapshot']}
save('source-baseline.json', source)
source_drift = [path for path, h in manifest['sourceSnapshot'].items() if source[path] != h]
cmd = [sys.executable, '-B', str(PACKAGE / 'source/rc_check.py'), str(PACKAGE), str(ROOT), '--package', '--report', str(OUT / 'author-check.json')]
run = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
(OUT / 'author-check.log').write_text(run.stdout + run.stderr, encoding='utf-8')
save('author-check-run.json', {'command': cmd, 'exitCode': run.returncode, 'gpuUsed': False, 'engineLaunched': False})
assert run.returncode == 0, run.stdout + run.stderr
with (PACKAGE / 'state-ownership.csv').open(encoding='utf-8-sig', newline='') as f:
    states = list(csv.DictReader(f))
with (PACKAGE / 'copy-proposal.csv').open(encoding='utf-8-sig', newline='') as f:
    copies = list(csv.DictReader(f))
assert len(states) == 26 and len(copies) == 78
p1 = read(packs['p1'] / 'copy/copy-table-p1.json')['rows']
p0 = read(PACKAGE / 'copy/copy-table-p0.json')['rows']
old = {r['id']: r for r in p1}
new = {r['id']: r for r in p0}
changed = {k: {'old': old[k]['new'], 'new': new[k]['new']} for k in old.keys() & new.keys() if old[k]['new'] != new[k]['new']}
save('p0-p1-delta.json', {'sourceSnapshotDrift': source_drift, 'states': len(states), 'copyRows': len(copies), 'addedCopyIds': sorted(new.keys() - old.keys()), 'removedCopyIds': sorted(old.keys() - new.keys()), 'changedCopyText': changed, 'focusStates': [s for s in states if s['stateId'] in ('P7', 'C8', 'C9', 'SF1', 'SF3', 'RT', 'PA')], 'copyRowsMatchCsv': all(new[r['stableId']]['new'] == r['copy'] for r in copies)})

spec = importlib.util.spec_from_file_location('rc_reference229', PACKAGE / 'source/rc_model.py')
rm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rm)
copy = {r['id']: r['new'] for r in read(packs['b1'] / 'copy/copy-table-b1.json')['rows']}
copy.update({k: v['new'] for k, v in new.items()})
b2 = {r['id']: r['new'] for r in read(packs['b2'] / 'copy/copy-table-b2.json')['rows']}
tests = []
s = rm.base(event='pump', step=3, resolved=True, temperature=12, employed=True, assist=True, phase='complete')
tests.append({'id': 'post_repair_still_hot', 'actualAlert': rm.hud(s, copy)['alert'], 'expected': 'overtemperature warning remains above 8C; P7/C8 CSV blanket disappearance needs correction', 'modelMatchesExpected': rm.hud(s, copy)['alert'] is not None})
s = rm.base(event='pump', step=2, spare=True, employed=True, assist=True, phase='working', save_failed=True)
before_reason = rm.crew(s, copy, b2)['reason']
s['step'], s['spare'], s['held'] = 3, False, True
tests.append({'id': 'failed_replace_then_player_replace', 'originalFailure': 'replace', 'beforeReason': before_reason, 'afterPlayerAdvanceReason': rm.crew(s, copy, b2)['reason'], 'expected': 'failure still names replace, not next retest; capture original failed transaction context', 'modelMatchesExpected': '更换泵芯' in rm.crew(s, copy, b2)['reason']})
s = rm.base(event='pump', step=1, backup_on=True, backup_left=30, temperature=12)
actions = rm.device(s, 'engineering', copy)['actions']
tag = next(a[1] for a in actions if a[0] == '暂缓维修')
tests.append({'id': 'defer_with_backup', 'inputTemperatureC': s['temperature'], 'inputBackupSeconds': s['backup_left'], 'actualDeferTag': tag, 'expected': 'current backup cools from 12C toward 6C; no immediate warming claim', 'modelMatchesExpected': tag != '继续升温', 'authority': 'WayfarerColdChain.cpp defer_cooling preserves backup; Tick uses target6/rate0.6 while backup remains'})
save('independent-cases.json', {'method': 'Author Python executed; expected authority read from unchanged C++ source. No native Unreal execution.', 'cases': tests})
after = {k: snapshot(p) for k, p in packs.items()}
assert before == after
assert source == {path: sha(ROOT / path) for path in source}
save('frozen-after.json', after)
print(json.dumps({'authorChecks': read(OUT / 'author-check.json')['passed'], 'files': before['p0']['files'], 'sourceDrift': source_drift, 'states': len(states), 'copyRows': len(copies), 'addedCopyIds': sorted(new.keys() - old.keys()), 'frozenUnchanged': True, 'evidence': str(OUT)}, ensure_ascii=False))
