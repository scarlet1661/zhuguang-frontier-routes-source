"""Record the restored shipped assembly and retain the original r6/r7 evidence."""
import statistics
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from diagnose import L, E, read, write, sha, ref
from check_supports import metrics

sys.path.insert(0, str(L / 'Tools'))
from Workflow import acceptance

O = E / 'normal-r8'


def review():
    plan = read(O / 'acceptance-plan.json')
    identity = read(O / 'plan.json')['normalExecutableSHA']
    package = read(O / 'packaged-world/review.json')
    assert package['passed'] and package['actualInstances'] == package['expectedInstances'] == 108
    assert sha(Path(package['pak']['path'])) == package['pak']['sha256']
    observed = read(E / 'visual-observations-restore.json')
    assert observed['passed'] and observed['directlyInspected'] and observed['sha256'] == identity
    assert observed['pakSHA256'] == package['pak']['sha256']
    images, native, times = [], [], {}
    for h in (720, 1080):
        receipt = O / f'client{h}.json'
        r = read(receipt)
        assert r['passed'] and r['normalEntry'] and r['pid'] is None and r['sha256'] == identity
        output = Path(r['output'])
        phase = output / 'phase-108.json'
        m = read(phase)['presentationMetrics']
        metrics(m)
        native.append(dict(**ref(phase), checks=m['checks']))
        times[str(h)] = {}
        for sample in m['samples']:
            img = output / sample['file']
            images.append(dict(height=h, state=img.stem, **ref(img), sourceReceipt=str(receipt)))
            values = sample['frameDeltasMs']
            times[str(h)][img.stem] = dict(samples=len(values), medianMs=statistics.median(values), maxMs=max(values))
    installed_assets = read(E / 'production-supports-install.json')['files']
    assert all(sha(L / path) == value for path, value in installed_assets.items())
    reused = E / 'supports/native-verification.json'
    assert read(reused)['passed']
    write(O / 'cpu.json', dict(passed=True, sourceHashes=plan['sourceHashes'],
        reusedNativeGeometry=ref(reused), unchangedInstalledAssets=installed_assets,
        currentOrdinaryNative=native, packagedAssembly=ref(O / 'packaged-world/review.json'),
        personalSaveAccessed=False))
    workflow = read(O / 'workflow-tests.json')
    workflow.update(actualNewPackageAccepted=ref(O / 'packaged-world/review.json'),
        scope='Actual r7 omitted two accepted rows; actual r8 contains all 108 production rows. Both ordinary client resolutions restored the two supports and retained original arrival/query behavior.')
    write(O / 'workflow-tests.json', workflow)
    write(O / 'visual-review.json', dict(observed, images=images, frameTiming=times))
    checks = {}
    for name, kind in plan['requiredChecks'].items():
        filename = (f'client{1080 if name.endswith("1080") else 720}.json' if kind == 'client'
                    else 'workflow-tests.json' if name == 'workflow-tests' else 'cpu.json')
        p = O / filename
        checks[name] = dict(receipt=str(p), sha256=sha(p), assertions=['/passed'] + (['/normalEntry'] if kind == 'client' else []))
    write(O / 'acceptance.json', dict(planSHA256=sha(O / 'acceptance-plan.json'),
        checks=checks, visualReview=str(O / 'visual-review.json')))
    write(O / 'acceptance-verified.json', acceptance.verify(O, 577))
    write(E / 'originals-restore-for-claude.json', dict(task='MAIN577 r8', ordinaryClient=True,
        sha256=identity, pakSHA256=package['pak']['sha256'], syntheticSave=True,
        images=images, visualAccepted=True, visualReview=str(E / 'visual-observations-restore.json'),
        authorReworkRequired=False))
    print('r8: actual packaged assembly and four ordinary frames accepted; old evidence retained.')


def desktop():
    previous = E / 'desktop-installation-r7.json'
    r = read(previous)
    installation = read(O / 'installed.json')
    assert installation['installed']
    static = read(O / 'static.json')
    identity = read(O / 'plan.json')['normalExecutableSHA']
    assert sha(Path(r['executable'])) == identity
    assert all(sha(Path(x['path'])) == x['sha256'] for x in r['links'])
    r.update(version=577, revision='r8', executableSha256=identity,
        programReceipt=str(O / 'installed.json'), priorReceipt=str(previous),
        buildRoot=static['root'], packagedWorld=ref(O / 'packaged-world/review.json'),
        programUpdated=True, shortcutChanged=False, personalSaveAccessed=False)
    write(E / 'desktop-installation-r8.json', r)
    write(E / 'desktop-installation.json', r)
    print('Desktop r8 recorded; original shortcut and save arguments retained.')


if __name__ == '__main__':
    {'review': review, 'desktop': desktop}[sys.argv[1]]()
