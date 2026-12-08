"""Record the directly inspected ordinary frames and publish through the existing gate."""
import hashlib
import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/Quantum537'
O = E / 'normal'
sys.dont_write_bytecode = True
sys.path.insert(0, str(L / 'Tools'))
from Workflow import acceptance


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode())


def review():
    identity = read(O / 'plan.json')['normalExecutableSHA']
    images = []
    for h in (720, 1080):
        receipt = O / f'client{h}.json'
        r = read(receipt)
        assert r['passed'] and r['normalEntry'] and r['pid'] is None
        assert not r['testOnly'] and r['sha256'] == identity
        out = Path(r['output'])
        metrics = read(out / 'phase-108.json')['presentationMetrics']
        assert metrics['passed'] and metrics['naturalTime'] and metrics['arrived']
        assert metrics['routeOrigin'] == 'haven' and metrics['routeDestination'] == 'meadow'
        assert len(metrics['samples']) == 6
        for phase in ('depart', 'quantum', 'approach'):
            for view in ('cockpit', 'exterior'):
                state = f'{phase}-{view}'
                p = out / (state + '.png')
                assert any(s['file'] == p.name for s in metrics['samples'])
                images.append(dict(height=h, state=state, path=str(p), sha256=sha(p), sourceReceipt=str(receipt)))
    note = dict(passed=True, directlyInspected=True, sha256=identity,
        scope='MAIN537 celestial-depth clipping only; not complete quantum-art acceptance.',
        observations=[
            '720p and 1080p: quantum flow continues across the visible planet and sky, removing the former depth-cut patch.',
            'Opaque ship, cockpit pillar, console and HUD remain protected; no new near-object FX overlay observed.',
            'Departure and approach frames show no persistent quantum veil; both ordinary routes reach meadow at natural simulation time.'
        ],
        limitations=[
            'The broad sheath still has geometric bright edges; MAIN538 author task addresses its weight only.',
            'Default C03 exterior camera crops the aft hull; separate framing work, unchanged in this material fix.',
            'Narrow left background strip in exterior cruise and temporal glyph ghosting remain separate observations.',
            'Existing Route527 observer places the synthetic player at the seat; this is not manual flight acceptance.'
        ], images=images,
        nativeMaterialReceipt=dict(path=str(E/'native/reopen.json'), sha256=sha(E/'native/reopen.json')),
        packageIdentity=dict(staticSHA256=sha(O/'static.json'), planSHA256=sha(O/'acceptance-plan.json')))
    write(O/'visual-review.json', note)
    checks = {}
    for name, kind in read(O/'acceptance-plan.json')['requiredChecks'].items():
        filename = f'client{1080 if name.endswith("1080") else 720}.json' if kind == 'client' else (
            'workflow-tests.json' if name == 'workflow-tests' else 'audit-negative.json' if name == 'audit-negative' else 'cpu.json')
        p = O / filename
        assertions = ['/passed']
        if kind == 'client':
            assertions.append('/normalEntry')
        if name == 'focused-native':
            assertions += ['/nativeImportedAndReopened', '/onlyDepthCutoffChanged', '/hullStillRejected', '/celestialProxyAccepted']
        checks[name] = dict(receipt=str(p), sha256=sha(p), assertions=assertions)
    write(O/'acceptance.json', dict(planSHA256=sha(O/'acceptance-plan.json'), checks=checks, visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json', acceptance.verify(O, 537))
    write(E/'originals-for-claude.json', dict(task='MAIN537', ordinaryClient=True, sha256=identity,
        packageIdentity=note['packageIdentity'], images=images, syntheticSave=True,
        observerPlacedAtSeat=True, manualFlightTest=False, limitations=note['limitations']))
    print('MAIN537: 12 ordinary frames reviewed; scoped release acceptance passed.')


def desktop():
    prior = L/'Automation/Evidence/Liner529/desktop-installation.json'
    r = read(prior)
    assert read(O/'installed.json')['installed']
    identity = read(O/'plan.json')['normalExecutableSHA']
    assert sha(Path(r['executable'])) == identity
    assert all(sha(Path(x['path'])) == x['sha256'] for x in r['links'])
    r.update(version=537, executableSha256=identity, programReceipt=str(O/'installed.json'),
        priorReceipt=str(prior), programUpdated=True, shortcutChanged=False, personalSaveAccessed=False)
    write(E/'desktop-installation.json', r)
    print('Desktop MAIN537 verified; shortcut bytes and save arguments unchanged.')


if __name__ == '__main__':
    {'review': review, 'desktop': desktop}[sys.argv[1]]()
