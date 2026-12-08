"""Release MAIN393 title and legacy-practice input fixes after ordinary-client acceptance."""
import argparse
import ctypes
import importlib.util
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB/'Tools/UI298'))
import release

OUT = LAB/'Automation/Evidence/Review393/normal'
DEST = LAB/'Builds/Wayfarer-Playable-393'
TERMINAL = OUT.parent/'terminal'
SHOTS = {
    114: ['title-cancel-practice', 'light-start', 'shield-start', 'shield-other', 'shield-ready', 'shield-paused', 'shield-result', 'title-after-shield', 'title-cancel-quit', 'light-keyboard', 'limp-start', 'limp-other', 'limp-ready', 'limp-paused', 'limp-result', 'title-after-limp', 'title-motion', 'light-return-ready', 'light-paused', 'light-result', 'title-after-light', 'title-cancel-credits', 'title-credits', 'title-final'],
    112: ['hud-depart','hud-damaged','hud-balanced','hud-enroute','hud-blocked','hud-permission','hud-console','hud-taken','hud-isolating','hud-isolated','hud-bypass','hud-limited','hud-paused','hud-near','hud-arrived','hud-locker','hud-missed','hud-return'],
}


def configure():
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    assert release.playable.guard.normal_token(release.playable.guard.kernel.GetCurrentProcess())
    assert release.playable.guard.windows(os.getpid()) == 0
    release.OUT, release.DEST = OUT, DEST


def seed():
    p = LAB/'Automation/Evidence/Crew368/shipping/720/crew368-state-107.json'
    assert release.sha(p) == 'f62970ae4326a6cc44b269447cfc0023ac45c5f8d8e8c1f35b208b53476c5d4a'
    d = release.read(p)
    assert d['ship_drive']['field_job']['actor'] == 'engineer'
    assert d['ship_drive']['field_job']['phase'] == 'isolate'
    return p


def terminal_runner():
    spec = importlib.util.spec_from_file_location('capture372ordinary', LAB/'Tools/Session370/capture.py')
    core = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(core)
    core.OUT, core.SHOTS, core.native_identity = TERMINAL, SHOTS, seed
    return core


def identity():
    p, s = release.read(OUT/'plan.json'), release.read(OUT/'static.json')
    assert p['version']==393 and p['hostRestored'] and not p['testOnly']
    assert s['sourceHashes']==release.playable.candidate.hashes(LAB)
    assert release.sha(Path(s['exe']))==p['normalExecutableSHA']
    return p['normalExecutableSHA']


def main(action):
    configure()
    if action == 'build':
        cpu = release.read(OUT.parent/'cpu.json')
        assert cpu['passed'] and cpu['sourceHashes']==release.playable.candidate.hashes(LAB)
        release.build(393)
        return
    digest = identity()
    if action=='flow1080':
        main('flow')
        release.write(OUT/'flow1080.json',release.read(OUT/'flow.json'))
        return
    if action.startswith('terminal'):
        h = int(action.removeprefix('terminal'))
        tool=terminal_runner()
        result=tool.capture(h, normal=OUT)
        if result.get('deferred'):raise RuntimeError('Player active or external GPU workload; deferred')
        assert tool.accepted(TERMINAL/f'shipping/{h}',digest,h)
        release.write(OUT/(action+'.json'),dict(result,output=str(TERMINAL/f'shipping/{h}')))
        print(result)
        return
    if action.startswith('flight'):action=action.removeprefix('flight')
    if action in ('flow', '720', '1080'):
        mode = 'flight'+action if action in ('720','1080') else action
        assert not (OUT/(mode+'.json')).exists(), 'Review incomplete attempts before reusing a mode'
        release.smoke(action)
        return
    assert action == 'install'
    for name in ('flow', 'flight720', 'flight1080'):
        row = release.read(OUT/(name+'.json'))
        assert row['passed'] and row['pid'] is None and row['sha256']==digest
        assert not any(row.get(k, False) for k in ('nativeWindows','osInput','personalSaveAccessed'))
    for height in (720,1080):
        assert terminal_runner().accepted(TERMINAL/f'shipping/{height}', digest, height)
        for phase in SHOTS:
            metrics=release.read(TERMINAL/f'shipping/{height}/phase-{phase}.json')['presentationMetrics']
            assert metrics['passed'] and metrics['normalSessionUnchanged'] and metrics['inputPassed']
    review = release.read(OUT/'visual-review.json')
    assert review['passed'] and review['sha256']==digest
    expected={(TERMINAL/f'shipping/{h}'/(name+'.png')).resolve()
              for h in (720,1080) for names in SHOTS.values() for name in names}
    assert len(review['images'])==len(expected) and {Path(r['path']).resolve() for r in review['images']}==expected
    assert all(release.sha(Path(row['path']))==row['sha256'] for row in review['images'])
    flight=release.read(OUT/'flight-visual-review.json')
    assert flight['passed'] and flight['sha256']==digest and flight['images']
    assert all(release.sha(Path(row['path']))==row['sha256'] for row in flight['images'])
    client = release.playable
    client.OUT, client.DEST, client.paths = OUT, DEST, release.paths
    client.OLD = LAB/'Automation/Evidence/Review390/normal/installed.json'
    client.install(390,393)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('build','terminal720','terminal1080','flow','flow1080','720','1080','flight720','flight1080','install'))
    main(parser.parse_args().action)
