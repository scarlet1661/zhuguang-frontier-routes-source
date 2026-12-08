"""Release the accepted component-scoped diagnostic frame material with the ordinary client and independent profiles."""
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

OUT = LAB/'Automation/Evidence/Review378/normal'
DEST = LAB/'Builds/Wayfarer-Playable-378'
TERMINAL = OUT.parent/'terminal'
SHOTS = {
    108: ['takeover-console-12', 'takeover-console-followup', 'takeover-console-settled',
          'player-completion-failed', 'player-completion-retried'],
    109: ['player-completed-reopen-first'],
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
    assert p['version']==378 and p['hostRestored'] and not p['testOnly']
    assert s['sourceHashes']==release.playable.candidate.hashes(LAB)
    assert release.sha(Path(s['exe']))==p['normalExecutableSHA']
    return p['normalExecutableSHA']


def main(action):
    configure()
    if action == 'build':
        cpu = release.read(OUT.parent/'cpu.json')
        assert cpu['passed'] and cpu['sourceHashes']==release.playable.candidate.hashes(LAB)
        release.build(378)
        return
    digest = identity()
    if action.startswith('terminal'):
        h = int(action.removeprefix('terminal'))
        print(terminal_runner().capture(h, normal=OUT))
        return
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
            assert metrics['material378']['passed'] and metrics['material378']['sharedUsers']==15
    review = release.read(OUT/'visual-review.json')
    assert review['passed'] and review['sha256']==digest
    assert all(release.sha(Path(row['path']))==row['sha256'] for row in review['images'])
    client = release.playable
    client.OUT, client.DEST, client.paths = OUT, DEST, release.paths
    client.OLD = LAB/'Automation/Evidence/Session372/normal/installed.json'
    client.install(372,378)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('build','terminal720','terminal1080','flow','720','1080','install'))
    main(parser.parse_args().action)
