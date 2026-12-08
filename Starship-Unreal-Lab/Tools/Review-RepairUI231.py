"""Read-only P2 acceptance checks; receipts only in MAIN231 evidence, no launch/install."""
from pathlib import Path
import datetime, hashlib, importlib.util, json, re, sys, time

LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
ART = ROOT / 'Starship-Interior/artifacts'
E = LAB / 'Automation/Evidence/RepairUI231-20261029'
P2 = ART / 'gameplay-art/ART-UI-02-repair-crew-v1/staging-p2'
read = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def write(name, value):
    (E / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
def snapshot(path):
    return {p.relative_to(path).as_posix(): sha(p) for p in path.rglob('*') if p.is_file()}
def verify_manifest(path, expected):
    assert sha(path / 'SHA256SUMS.txt') == expected
    names = set()
    for line in (path / 'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        digest, name = line.split(None, 1); name = name.lstrip('*')
        item = (path / name).resolve()
        assert item.is_relative_to(path.resolve()) and name not in names
        assert sha(item) == digest, str(item)
        names.add(name.replace('\\', '/'))
    actual = {p.relative_to(path).as_posix() for p in path.rglob('*') if p.is_file()}
    assert actual == names | {'SHA256SUMS.txt'}, str(path)
    return dict(path=str(path), entries=len(names), files=len(actual), sha256sums=expected, passed=True)

def main():
    assert sys.argv[1:] in (['--preflight'], ['--final'])
    if sys.argv[1] == '--preflight':
        spec = importlib.util.spec_from_file_location('shipping231_readonly', LAB / 'Tools/Verify-ShippingRuntime.py')
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        reader = module.GpuLoad(); samples = []
        try:
            for _ in range(3):
                time.sleep(1); samples.append(reader.sample())
            players = module.player_activity(module.processes())
        finally:
            reader.close()
        result = dict(at=datetime.datetime.now().astimezone().isoformat(), playerActivity=players,
                      samples=samples, noProcessAltered=True, noClientLaunched=True,
                      deferred=bool(players) or any(s['externalBusyPercent'] > 15 for s in samples))
        write('gpu-preflight.json', result); print(json.dumps(result, ensure_ascii=False)); return

    expected = '0695e0caaebadc6d39686f9fb6aee7c154117f33d94dcaceb433b9d734f2f1a2'
    package = verify_manifest(P2, expected)
    before = read(LAB / 'Automation/Evidence/RepairRuntime230-20261029/p2-observed-before.json')
    assert snapshot(P2) == before['observedSnapshot']
    frozen_paths = {
        'GP007-P1 staging-p1': 'gameplay-art/ART-GP-007-interceptor-grey-v1/staging-p1',
        'GP007-P1 staging-p1-notes': 'gameplay-art/ART-GP-007-interceptor-grey-v1/staging-p1-notes',
        'GP007-P2 staging-p2': 'gameplay-art/ART-GP-007-interceptor-visual-v1/staging-p2',
        'GP008-P1 staging-p1': 'gameplay-art/ART-GP-008-combat-feedback-v1/staging-p1',
        'GP009-P1 staging-p1': 'gameplay-art/ART-GP-009-encounter-hud-v1/staging-p1',
        'engineer staging-p1-r3': 'gameplay-art/ART-GP-006-NPC-engineer-v1/staging-p1-r3',
        'ART-UI-01 staging-b1': 'gameplay-art/ART-UI-01-interface-rebuild-v1/staging-b1',
        'ART-UI-01 staging-b2': 'gameplay-art/ART-UI-01-interface-rebuild-v1/staging-b2',
        'ART-UI-01 staging-b3': 'gameplay-art/ART-UI-01-interface-rebuild-v1/staging-b3',
        'ART-UI-02-P1 staging-p1': 'gameplay-art/ART-UI-02-repair-crew-v1/staging-p1',
        'ART-UI-02-P0 staging-p0': 'gameplay-art/ART-UI-02-repair-guidance-proposal/staging-p0',
        'freight-art-v132 staging': 'freight-art-v132/staging',
    }
    frozen = [verify_manifest(ART / frozen_paths[key], row['SHA256SUMS'])
              for key, row in read(P2 / 'manifest.json')['frozenPackagesChecked'].items()]
    for row in read(P2 / 'contract-reference.json').values():
        if isinstance(row, dict) and 'path' in row and 'sha256' in row:
            assert sha(ROOT / row['path']) == row['sha256']
    rows = read(P2 / 'copy/copy-table-p2.json')['rows']
    source = LAB / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
    text = (source / 'Private/WayfarerInterfaceCopy231.inl').read_text('utf-8')
    copied = {json.loads(a): json.loads(b) for a,b in re.findall(r'\{TEXT\(("(?:\\.|[^"\\])*")\),TEXT\(("(?:\\.|[^"\\])*")\)\}', text)}
    assert copied == {r['id']: r['new'] for r in rows} and len(copied) == 153
    runs = sorted(E.glob('20*/status.json'), key=lambda p:p.stat().st_mtime, reverse=True)
    receipt = runs[0]; status = read(receipt)
    assert status['state'] == 'completed' and status['passed'] and status['productionUnchanged'] and status['pid'] is None
    host = Path(status['host']); evidence = receipt.parent
    assert snapshot(source) == snapshot(host / source.relative_to(LAB))
    reports = {}
    for p in evidence.glob('*-verification.json'):
        data = read(p)
        if isinstance(data.get('checks'), list):
            assert data['passed'], p.name
            reports[p.name] = len(data['checks'])
    assert 'interface231-verification.json' in reports
    previous = read(LAB / 'Automation/Evidence/RepairRuntime230-20261029/review.json')
    installed = LAB / 'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
    assert sha(installed) == previous['installedDllSha256']
    desktop = read(LAB / 'Automation/Evidence/Interface226-20261029/desktop-installation.json')
    assert sha(Path(desktop['executable'])) == desktop['executableSha256']
    for link in desktop['links']: assert sha(Path(link['path'])) == link['sha256']
    original = snapshot(E / 'source-before/WayfarerRuntime'); current = snapshot(source)
    changed = [dict(path=p,before=original.get(p),after=current.get(p)) for p in sorted(set(original)|set(current)) if original.get(p)!=current.get(p)]
    result = dict(task='MAIN231', reviewedAt=datetime.datetime.now().astimezone().isoformat(),
                  status='cpu-native-accepted-gpu-pending', package=package, packageUnchanged=True,
                  frozen=frozen, authorCheck=read(LAB / 'Automation/Evidence/RepairRuntime230-20261029/p2-author-precheck.json')['pass'],
                  copyIds=len(copied), cpuVerified=True, nativeChecks=sum(reports.values()), reports=reports,
                  runtimeEvidence=str(evidence), sourceMatchesCompiledHost=True,
                  isolatedModule=read(evidence/'module-identity.json'), sourceChanges=changed,
                  installed=False, installedRuntime='MAIN230', installedDllSha256=sha(installed),
                  desktopVersion='MAIN227', desktopChanged=False, gpuVerified=False, shippingVerified=False,
                  personalSaveAccessed=False, unityAccessed=False, saveSchemaChanged=False,
                  authorBlockingRevisions=[], gpuGate=read(E/'gpu-preflight.json'),
                  pending=['Shipping 1080p/720p required-view flow, real Slate geometry/legibility/occlusion and notification timing',
                           'Install and desktop publication only after actual client acceptance'],
                  ownFixes=['Missing spare prerequisite keeps its actionable label even when money is also low',
                            'Material permission results emit committed session-log events without success toast',
                            'Failed action context frozen at failure; six defer effects sourced from IF-19',
                            'Retry respects player takeover; repaired-but-hot state retains alert',
                            'HUD next step 16pt and key labels 18pt; bottom notification raised to preserve gap'],
                  failedAttempts=['204215 C++ FString typing; repaired',
                                  '204442 missing-spare reason priority, stale test transaction map and takeover retry test; repaired',
                                  '205751 test local name shadowing C4456; repaired before final successful build'],
                  cleanup=read(LAB / 'Automation/Evidence/Cleanup-20261029-210704-804/result.json'))
    write('review.json',result)
    print(json.dumps({k:result[k] for k in ('status','copyIds','nativeChecks','installed','gpuVerified')},ensure_ascii=False))

if __name__ == '__main__': main()
