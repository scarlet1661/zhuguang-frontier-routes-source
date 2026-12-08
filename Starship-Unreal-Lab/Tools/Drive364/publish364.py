"""Build, check and install the MAIN364 ledger correction through existing guarded tools."""
import ctypes
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / 'Tools/UI298'))
import release

OUT = release.E / 'Drive364/normal'
DEST = LAB / 'Builds/Wayfarer-Playable-364'
MODES = ('crewdrive720', 'crewdrive1080', 'flow', '720', '1080')


def configure():
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    assert release.playable.guard.normal_token(release.playable.guard.kernel.GetCurrentProcess())
    assert release.playable.guard.windows(os.getpid()) == 0
    release.OUT, release.DEST = OUT, DEST


def identity():
    plan, static = release.read(OUT / 'plan.json'), release.read(OUT / 'static.json')
    assert plan['version'] == 364 and plan['hostRestored'] and not plan['testOnly']
    assert release.sha(Path(static['exe'])) == plan['normalExecutableSHA']
    assert static['sourceHashes'] == release.playable.candidate.hashes(LAB)
    return plan['normalExecutableSHA']


def main(mode):
    configure()
    if mode == 'build':
        native = release.E / 'Drive364/native/20261105-171522-779419'
        assert all(release.read(native / (name + '.json'))['passed'] for name in ('journey', 'reopen'))
        release.build(364)
        return
    digest = identity()
    if mode in MODES:
        filename = 'flight' + mode if mode in ('720', '1080') else mode
        assert not (OUT / (filename + '.json')).exists(), 'Review the old attempt before reusing a mode'
        if mode.startswith('crewdrive'):
            os.environ['WF364_CREW_LEDGER'] = '1'
        release.smoke(mode)
        return
    assert mode == 'install'
    for name in ('crewdrive720', 'crewdrive1080', 'flow', 'flight720', 'flight1080'):
        receipt = release.read(OUT / (name + '.json'))
        assert receipt['passed'] and receipt['pid'] is None
        assert receipt['sha256'] == digest
        assert not any(receipt.get(k, False) for k in ('nativeWindows', 'osInput', 'personalSaveAccessed'))
    review = release.read(OUT / 'visual-review.json')
    assert review['passed'] and review['sha256'] == digest
    assert all(release.sha(Path(row['path'])) == row['sha256'] for row in review['images'])
    client = release.playable
    client.OUT, client.DEST, client.paths = OUT, DEST, release.paths
    client.OLD = release.E / 'Delivery362/normal-r3/installed.json'
    client.install(362, 364)


if __name__ == '__main__':
    assert len(sys.argv) == 2 and sys.argv[1] in (*MODES, 'build', 'install')
    main(sys.argv[1])
