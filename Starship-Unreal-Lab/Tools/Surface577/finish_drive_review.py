"""Close the failed normal-distance material sample without publishing it."""
import copy
import statistics
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from diagnose import L, E, A, read, write, sha, ref
from check_drive_frames import metrics

O = E / 'normal-r9'
R = L / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'


def main():
    identity = read(O / 'plan.json')['normalExecutableSHA']
    observed = read(E / 'visual-observations-drive.json')
    assert observed['directlyInspected'] and not observed['passed'] and observed['sha256'] == identity
    images, receipts, timings = [], [], {}
    for h in (720, 1080):
        receipt = O / f'client{h}.json'
        r = read(receipt)
        assert r['passed'] and r['normalEntry'] and r['pid'] is None and r['sha256'] == identity
        assert not r['personalSaveAccessed'] and not r['osInput'] and r['nativeWindows'] == 0
        phase = Path(r['output']) / 'phase-108.json'
        m = read(phase)['presentationMetrics']; metrics(m)
        receipts.append(ref(receipt)); timings[str(h)] = {}
        for sample in m['samples']:
            p = phase.parent / sample['file']
            images.append(dict(height=h, state=p.stem, **ref(p), sourceReceipt=str(receipt)))
            d = sample['frameDeltasMs']
            timings[str(h)][p.stem] = dict(count=len(d), medianMs=statistics.median(d), maxMs=max(d))
    # These mutations model the actual three risks in this optional observer.
    rejected = []
    for name, mutate in (
        ('wrong-candidate', lambda d: d['samples'][1]['parts'][0].__setitem__('mesh', d['samples'][0]['parts'][0]['mesh'])),
        ('different-camera', lambda d: d['samples'][1].__setitem__('camera', 'different')),
        ('collision-added', lambda d: d['samples'][1]['parts'][0].__setitem__('collision', 1)),
    ):
        bad = copy.deepcopy(m); mutate(bad)
        try: metrics(bad)
        except AssertionError: rejected.append(name)
        else: raise AssertionError(name)
    write(O / 'audit-negative.json', dict(passed=True, rejected=rejected,
        basis='Three mutated completed receipts, no additional client runs.'))
    write(O / 'visual-review.json', dict(observed, images=images, frameTiming=timings))
    write(E / 'originals-drive-for-claude.json', dict(task='MAIN577 r9 drive material',
        ordinaryClient=True, sha256=identity, syntheticSave=True, images=images,
        visualAccepted=False, authorReworkRequired=False, attemptsExhausted=True,
        visualReview=str(E / 'visual-observations-drive.json')))
    # Roll back only this sample's production code, using exact expected bytes.
    names = {str((R / n).relative_to(L)).replace('\\', '/') for n in
             ('WayfarerExteriorPresentation411.h', 'WayfarerPackageAudit.cpp')}
    names.add('Tools/UI298/release.py')
    rows = [r for r in read(E / 'drive-material/integration.json')['files'] if r['path'] in names]
    assert len(rows) == 3
    for row in rows:
        assert sha(L / row['path']) == row['afterSHA256'], row['path']
        assert sha(Path(row['backup'])) == row['beforeSHA256'], row['path']
    observer = R / 'WayfarerDriveMaterial577Audit.inl'
    plan = read(O / 'acceptance-plan.json')
    assert sha(observer) == plan['inputs'][observer.relative_to(L).as_posix()]
    archive = E / 'drive-material/rejected-runtime'
    archive.mkdir(exist_ok=True)
    archived = []
    for row in rows:
        p = L / row['path']; target = archive / p.name
        assert not target.exists()
        target.write_bytes(p.read_bytes()); archived.append(ref(target))
    target = archive / observer.name
    assert not target.exists(); target.write_bytes(observer.read_bytes()); archived.append(ref(target))
    for row in rows:
        p = L / row['path']; p.write_bytes(Path(row['backup']).read_bytes())
        assert sha(p) == row['beforeSHA256']
    observer.unlink()  # Exact SHA checked, archived; this new optional observer only.
    assets = read(E / 'drive-material/native-r3/assets.json')['assets']
    assert len(assets) == 7 and all(not (L / name).exists() for name in assets)
    installed = read(E / 'desktop-installation-r8.json')
    assert sha(Path(installed['executable'])) == installed['executableSha256']
    assert all(sha(Path(link['path'])) == link['sha256'] for link in installed['links'])
    review = dict(task='MAIN577 drive material', decision='stop-no-install',
        package=ref(A / 'ART-K01-01-exterior-refinement-v1/candidate-drive-material-p3/SHA256SUMS.txt'),
        independentCPU=ref(E / 'drive-material/cpu.json'),
        native=ref(E / 'drive-material/native-verification.json'), clientChecks=receipts,
        visuals=ref(O / 'visual-review.json'), imageIndex=ref(E / 'originals-drive-for-claude.json'),
        technicalChecksPassed=True, visualAccepted=False, installed=False,
        authorReworkRequired=False, attemptsExhausted=True, productionRollback=rows,
        archivedCandidateRuntime=archived, desktop='MAIN577 r8 retained',
        desktopReceipt=ref(E / 'desktop-installation-r8.json'),
        personalSaveAccessed=False, frozenPackagesChanged=False,
        conclusion='Both ordinary resolutions show only a weak casing/ring tone change; material separation was already present. Normal-distance benefit does not meet the contract. Native binding is correct; CPU baseline was not an equivalent rendering of the original shader. No third author attempt.')
    write(E / 'drive-material/final-review.json', review)
    write(L / 'Docs/ArtContracts/ART-K01-01-drive-material-main577-review.json', review)
    write(O / 'release-decision.json', dict(publish=False, reason=review['conclusion'], review=ref(E / 'drive-material/final-review.json')))
    print('r9 rejected visually; exact sample-only production code restored; desktop r8 unchanged.')


if __name__ == '__main__': main()
