"""Install the selected B2 flange revision over the ordinary MAIN741 program."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

from review import BASE, LAB, OUT, game, observe_stop_request, release
from Workflow import acceptance, plan


read, write, sha = game.read, game.write, game.digest
SELECTED = OUT/'relief-radius'
BUNDLE = SELECTED/'combined'
NORMAL = OUT/'normal'
BACKUP = OUT/'rollback-editor-741'
PROGRAM = LAB/'Builds/Wayfarer-Playable-742/Windows'
POSES = ('pump-ready.png', 'pump-withdraw.png')


def checked_assets():
    first = read(OUT/'native-ready.json')
    revised = read(SELECTED/'native-ready.json')['products']
    assert first['products'] | revised == plan.PUMP_742
    assert set(first['inputs']['bindings']) == plan.PUMP_742.keys()
    assert read(OUT/'host-restored.json')['originals'] == first['inputs']['bindings']
    for folder in (OUT, SELECTED):
        assert read(folder/'import.json') == read(folder/'reopen.json')
    assert read(SELECTED/'comparison/review.json')['native'] == read(SELECTED/'reopen.json')
    files = {name: (SELECTED if name in revised else OUT)/'native'/name for name in plan.PUMP_742}
    assert all(sha(path) == plan.PUMP_742[name] for name, path in files.items())
    assert all(sha(LAB/name) == v for name, v in first['inputs']['materials'].items())
    additions = plan.flange_bundle_742(LAB)
    assert all(sha(BUNDLE/Path(name).name) == v for name, v in additions.items())
    return first['inputs']['bindings'], files, additions


def adopt(originals, files):
    # Verify and save the entire previous set before the first replacement.
    for name in files:
        dest, backup = LAB/name, BACKUP/name
        current = sha(dest)
        assert current in (originals[name], plan.PUMP_742[name]), name
        if not backup.exists():
            assert current == originals[name]
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dest, backup)
        assert sha(backup) == originals[name]
    write(BACKUP/'paths.json', originals)
    applied = []
    try:
        for name, source in files.items():
            dest = LAB/name
            if sha(dest) == plan.PUMP_742[name]:
                continue
            temp = dest.with_suffix('.stage742')
            assert not temp.exists()
            try:
                shutil.copy2(source, temp)
                assert sha(temp) == plan.PUMP_742[name] and sha(dest) == originals[name]
                os.replace(temp, dest)
                applied.append(name)
            finally:
                temp.unlink(missing_ok=True)
    except BaseException:
        for name in reversed(applied):
            dest = LAB/name
            assert sha(dest) == plan.PUMP_742[name]
            temp = dest.with_suffix('.restore742')
            assert not temp.exists()
            shutil.copy2(BACKUP/name, temp)
            os.replace(temp, dest)
        raise


def stage():
    originals, files, additions = checked_assets()
    old = read(BASE/'static.json')
    assert old['version'] == 741 and old['passed'] and not old['testOnly']
    game.guard.idle(LAB)
    adopt(originals, files)
    paths = [*files, Path(__file__), Path(game.__file__), Path(plan.__file__), Path(acceptance.__file__),
             Path(release.playable.__file__)]
    scope = plan.create(paths, task='MAIN742', publish=True, baseline=BASE/'static.json', baseline_runtime=True,
                        scope_review='Promote the photographed B2 rounded pockets, both flanges and twelve fasteners. Preserve the reviewed placement relative to the upper clamp. Reuse the exact MAIN741 runtime and accepted cooked containers.')
    assert scope['sourceHashes'] == old['sourceHashes'] and not scope['fullRegression'] and not scope['sourceDelta']
    NORMAL.mkdir(parents=True, exist_ok=True)
    write(NORMAL/'acceptance-plan.json', scope)
    write(NORMAL/'capture-plan.json', [dict(height=h, state=Path(p).stem) for h in (720, 1080) for p in POSES])
    lock = acceptance.freeze(NORMAL, 742)
    sources = {name: (Path(old['root'])/name, digest) for name, digest in old['hashes'].items()}
    guide = '开始游玩.txt'
    text = sources[guide][0].read_bytes()
    assert text.count(b'MAIN741') == 1 and sha(sources[guide][0]) == sources[guide][1]
    updated = text.replace(b'MAIN741', b'MAIN742')
    if not (NORMAL/guide).exists():
        (NORMAL/guide).write_bytes(updated)
    assert (NORMAL/guide).read_bytes() == updated
    sources[guide] = (NORMAL/guide, sha(NORMAL/guide))
    assert not additions.keys() & sources.keys()
    sources.update({name: (BUNDLE/Path(name).name, digest) for name, digest in additions.items()})
    for name, (source, digest) in sources.items():
        dest = PROGRAM/name
        assert dest.resolve().is_relative_to(PROGRAM.resolve()) and not dest.is_symlink()
        assert not {'saved', 'userdir', 'playerdata'} & {p.lower() for p in Path(name).parts}
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.link(source, dest)
        assert sha(dest) == digest, name
    assert {p.relative_to(PROGRAM).as_posix() for p in PROGRAM.rglob('*') if p.is_file()} == sources.keys()
    write(NORMAL/'static.json', dict(old, version=742, root=str(PROGRAM), exe=str(PROGRAM/game.exe),
          launcher=str(PROGRAM/'逐光.exe'), hashes={n: v for n, (_, v) in sources.items()}))
    write(NORMAL/'plan.json', dict(version=742, testOnly=False, hostRestored=True,
          normalExecutableSHA=old['hashes'][game.exe.as_posix()], acceptancePlanSHA256=lock['planSHA256'],
          cookManifestSHA256=sha(BUNDLE/'files.json'), previousBuildSHA256=sha(BASE/'static.json')))
    print('MAIN742 staged; original program, reviewed containers, editor rollback verified.', flush=True)


def capture(height):
    folder = NORMAL/'shipping'/str(height)
    if not (folder/'captures.json').exists():
        game.capture('PumpCore737', base_version=742, base_content_only=True, folder=folder, height=height,
                     seed=SELECTED/'shipping'/str(height)/'crew-seed.json', fixed_step=True)


def compare_pixels(name, height, image, selected):
    """Use the changed pixels from the two inspected variants if a PNG differs in incidental pixels."""
    from PIL import Image
    import numpy as np
    prior = OUT/'shipping'/str(height)/name
    review = read(SELECTED/'comparison/review.json')['views'][str(height)]['receipts'][name]
    assert [sha(prior), sha(selected)] == review['originalFirstAndRevisedSha256']
    if sha(image) == sha(selected):
        return dict(identicalPNG=True)
    rects = ([(460,322,572,473),(983,380,1135,588)] if name=='pump-withdraw.png'
             else [(521,280,594,371),(795,307,868,414)])
    comparison = {}
    for side, rect in zip(('left','right'), rects):
        box = tuple(round(x*height/720) for x in rect)
        crops = []
        for path in (prior, selected, image):
            with Image.open(path) as picture:
                assert picture.size == (height*16//9, height)
                crops.append(np.asarray(picture.convert('RGB').crop(box), dtype=np.int16))
        mask = np.abs(crops[0]-crops[1]).max(axis=2)>12
        assert int(mask.sum()) == review['changedPixelsAbove12'][side]
        errors = [float(np.abs(crops[2]-ref)[mask].mean()) for ref in crops[:2]]
        assert errors[1] < 2 and errors[1] < errors[0], (name, side, errors)
        comparison[side] = errors
    return dict(identicalPNG=False, averageErrorToFirstAndSelected=comparison)


def verify():
    scope = read(NORMAL/'acceptance-plan.json')
    binary = read(NORMAL/'plan.json')['normalExecutableSHA']
    images = []
    for h in (720, 1080):
        folder, selected = NORMAL/'shipping'/str(h), SELECTED/'shipping'/str(h)
        cap, original = read(folder/'captures.json'), read(selected/'captures.json')
        phase, safety = read(folder/'phase-110.json'), read(folder/'client-safety.json')
        assert safety['exitCode'] == safety['windows'] == safety['endpoints'] == 0
        assert phase['passed'] and phase['actualPackagedClient'] and phase['presentationMetrics']['normalEntry']
        assert not any(phase[k] for k in ('osInput', 'nativeWindow', 'personalSaveAccessed'))
        assert not cap['testOnly'] and cap['clientSha256'] == original['clientSha256'] == binary
        assert cap['samples'] == original['samples'] and sha(folder/'crew-seed.json') == sha(selected/'crew-seed.json')
        assert {s['file'] for s in cap['samples']} == set(POSES)
        assert read(folder/'repaired.json')['voyage']['resolved']
        def install_rows(path):
            return [e for e in read(path)['economy']['ledger'] if e.get('kind') == 'pump_install']
        charges = install_rows(folder/'repaired.json')
        assert charges == install_rows(selected/'repaired.json') and len(charges)-len(install_rows(folder/'stocked.json'))==1
        receipt = NORMAL/f'client{h}.json'
        matches = {}
        for name in POSES:
            path = folder/name
            assert cap['images'][name] == sha(path)
            matches[name] = compare_pixels(name, h, path, selected/name)
            images.append(dict(height=h, state=path.stem, path=str(path), sha256=sha(path), sourceReceipt=str(receipt)))
        write(receipt, dict(passed=True, normalEntry=True, testOnly=False, sha256=binary, output=str(folder),
              pid=None, resolution=[h*16//9,h], osInput=False, nativeWindows=0, personalSaveAccessed=False,
              verifiedImages=matches, phaseSHA256=sha(folder/'phase-110.json'), newInstallEntries=1))
    tests = ['test_acceptance.Routing.test_real_build_install_and_zip_call_gate_before_work',
             'test_acceptance.ReleaseGate.test_old_client']
    result = subprocess.run([sys.executable, '-B', '-m', 'unittest', '-v', *tests], cwd=LAB/'Tools/Workflow',
                            check=True, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    (NORMAL/'workflow-tests.log').write_bytes(result.stdout+result.stderr)
    write(NORMAL/'workflow.json', dict(passed=True, inputHashes=scope['inputs'], testLog=sha(NORMAL/'workflow-tests.log')))
    _, files, cooked = checked_assets()
    assert all(sha(LAB/k) == plan.PUMP_742[k] for k in files)
    write(NORMAL/'native.json', dict(passed=True, sourceHashes=scope['sourceHashes'], meshHashes=plan.PUMP_742,
          originalReopen=sha(OUT/'reopen.json'), finalReopen=sha(SELECTED/'reopen.json'), cooked=cooked))
    write(NORMAL/'visual-review.json', dict(passed=True, sha256=binary, images=images,
          approvedComparison=str(SELECTED/'comparison/review.json'), playerAccepted='就这样装上去吧',
          acceptedClampPosition=str(SELECTED/'occlusion-views/geometry-and-sightline.json')))
    routes = {'workflow-tests':'workflow', 'focused-native':'native', 'normal-entry':'client720',
              'affected-client-720':'client720', 'affected-client-1080':'client1080'}
    checks = {}
    for check in scope['requiredChecks']:
        path = NORMAL/(routes[check]+'.json')
        checks[check] = dict(receipt=str(path), sha256=sha(path), assertions=['/normalEntry' if check=='normal-entry' else '/passed'])
    write(NORMAL/'acceptance.json', dict(planSHA256=sha(NORMAL/'acceptance-plan.json'), checks=checks,
          visualReview=str(NORMAL/'visual-review.json')))
    write(NORMAL/'acceptance-verified.json', acceptance.verify(NORMAL, 742))
    print('MAIN742 accepted in the staged normal program.', flush=True)


def install():
    prior = read(BASE.parent/'desktop-installation.json')
    assert prior['version'] == 741 and all(sha(Path(link['path'])) == link['sha256'] for link in prior['links'])
    game.guard.idle(LAB)
    if not (NORMAL/'installed.json').exists():
        subprocess.run([sys.executable,'-B',str(LAB/'Tools/Workflow/planned_release.py'),'install','--version','742',
                        '--evidence',str(NORMAL),'--previous-receipt',str(BASE/'installed.json')], check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    done = read(NORMAL/'installed.json')
    assert done['installed'] and done['version'] == 742 and not done['personalSaveAccessed']
    for key, ref in [('target', NORMAL), ('rollback', BASE)]:
        assert all(sha(Path(done[key])/name) == digest for name,digest in read(ref/'static.json')['hashes'].items())
    exe = Path(prior['executable'])
    assert exe == Path(done['target'])/game.exe and sha(exe) == read(NORMAL/'plan.json')['normalExecutableSHA']
    assert all(sha(Path(link['path'])) == link['sha256'] for link in prior['links'])
    write(OUT/'desktop-installation.json', dict(task='MAIN742',version=742,executable=str(exe),executableSha256=sha(exe),
          links=prior['links'], priorReceipt=str(BASE/'installed.json'), programReceipt=str(NORMAL/'installed.json'),
          desktopChanged=True, personalSaveAccessed=False, shortcutRewritten=False, rollback=done['rollback'],
          editorAssetRollback=str(BACKUP/'paths.json'), meshCount=14, bundles=2))
    subprocess.run([sys.executable,'-B',str(LAB/'Tools/Workflow/versions.py')], check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW)
    print('MAIN742 desktop and MAIN741 rollback verified.', flush=True)


if __name__ == '__main__':
    observe_stop_request()
    for action in sys.argv[1:]:
        if action in ('720', '1080'):
            capture(int(action))
        else:
            {'stage':stage, 'verify':verify, 'install':install}[action]()
