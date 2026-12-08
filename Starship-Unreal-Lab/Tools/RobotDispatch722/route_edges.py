"""Verify delivery 38 against the shipped MAIN722 dispatch and its independent save."""
import os
import subprocess
import tempfile
from pathlib import Path
from statistics import median

from dispatch import build, game, lab, observe_stop_request, out, reserve, seed, src


def main():
    observe_stop_request()
    normal = out / 'normal'
    stock = game.read(normal / 'static.json')
    pins = {k: lab / v for k, v in game.read(normal / 'acceptance-plan.json')['options']['baseline_sources'].items()}
    key = 'WayfarerRuntime/Private/WayfarerEngineerPawn.cpp'
    original = pins.get(key, src / key)
    assert game.digest(original) == stock['sourceHashes'][key]
    delivery, = (lab.parent / '交付包/Antigravity-逐光美术').glob('38-*')
    patch, = delivery.glob('*.patch')
    work = out / 'route-edges' / game.digest(patch)[:16]
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        target = Path(tmp) / 'Plugins/WayfarerRuntime/Source' / key
        target.parent.mkdir(parents=True)
        raw = original.read_bytes()
        target.write_bytes(raw.replace(b'\r\n', b'\n'))
        subprocess.run(['git', 'apply', '--no-index', '--whitespace=nowarn', '-'], cwd=tmp,
                       input=patch.read_bytes().replace(b'\r\n', b'\n'), check=True,
                       env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(work)))
        modified = target.read_bytes()
    isolated = work / original.name
    isolated.write_bytes(modified.replace(b'\n', b'\r\n') if b'\r\n' in raw else modified)
    pins[key] = isolated
    expected = stock['sourceHashes'] | {key: game.digest(isolated)}
    assert expected[key] != stock['sourceHashes'][key]
    if not (work / 'build.json').is_file():
        with reserve('build'):
            build(work, 722, isolated_sources=pins)
    compiled = game.read(work / 'build.json')
    binary = work / compiled['binary']
    assert compiled['hostRestored'] and compiled['sourceHashes'] == expected and game.digest(binary) == compiled['sha256']

    run = work / '720'
    if not (run / 'captures.json').is_file():
        game.capture('RobotDispatch722', binary=binary, folder=run, height=720, seed=seed,
                     base_version=722, base_content_only=True)
    base_run = Path(game.read(normal / 'client720.json')['output'])
    results = {}
    for name, folder, exe_sha in [('stock', base_run, stock['hashes'][game.exe.as_posix()]),
                                  ('candidate', run, compiled['sha256'])]:
        phase = game.read(folder / 'phase-104.json')
        captures = game.read(folder / 'captures.json')
        safety = game.read(folder / 'client-safety.json')
        assert safety['exitCode'] == safety['windows'] == safety['endpoints'] == 0
        assert captures['clientSha256'] == exe_sha and game.digest(folder / 'crew-seed.json') == game.digest(seed)
        assert phase['actualPackagedClient'] and phase['passed'] and not any(phase[k] for k in ('personalSaveAccessed','osInput','nativeWindow'))
        m = phase['presentationMetrics']
        assert m['normalEntry'] and m['arrived'] and m['arrivalTicks'] > 0
        assert [(s['file'],s['atStation']) for s in m['samples']] == [('standby.png',False),('at-console.png',True)]
        for s in m['samples']:
            assert game.digest(folder / s['file']) == captures['images'][s['file']]
        results[name] = {k: m[k] for k in ('dispatchFrameMs','dispatchSimulationMs','clickMs','arrivalTicks','feet')}
        results[name]['precedingMedianMs'] = median(m['precedingFrameMs'])
    for k in ('arrivalTicks','feet'):
        assert results['stock'][k] == results['candidate'][k]
    game.write(work / 'review.json', dict(results=results, seedSHA=game.digest(seed), patchSHA=game.digest(patch),
                                         candidateExeSHA=compiled['sha256'], stockPath=str(base_run), candidatePath=str(run)))
    print(work / 'review.json', results, flush=True)


if __name__ == '__main__':
    main()
