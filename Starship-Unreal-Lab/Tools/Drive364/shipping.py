"""Recheck damaged freight on the unchanged MAIN362 desktop-equivalent client."""
import ctypes
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / 'Tools/UI298'))
import release

BASE = release.E / 'Delivery362/normal-r3'
OUT = release.E / 'Drive364/shipping'
SHA = '2964f410d6e7fe68b3b399ed9f935a047243a4c6f21acf268206e7a5e42819dd'


def run(mode):
    assert mode in ('portkit720', 'crewdrive1080', 'risk1080')
    # Fail before creating a client if the execution context cannot observe windows.
    assert release.playable.guard.normal_token(release.playable.guard.kernel.GetCurrentProcess())
    assert release.playable.guard.windows(os.getpid()) == 0
    plan, static = release.read(BASE / 'plan.json'), release.read(BASE / 'static.json')
    assert plan['version'] == 362 and not plan['testOnly'] and plan['hostRestored']
    assert plan['normalExecutableSHA'] == release.sha(Path(static['exe'])) == SHA
    assert static['sourceHashes'] == release.playable.candidate.hashes(LAB)
    assert not (OUT / (mode + '.json')).exists(), 'Review an existing receipt before rerunning'
    OUT.mkdir(parents=True, exist_ok=True)
    release.write(OUT / 'plan.json', dict(plan, acceptanceTask='MAIN364', reusedBuild=True))
    release.write(OUT / 'static.json', static)
    release.OUT = OUT
    release.DEST = Path(static['root']).parent
    release.smoke(mode)
    result = release.read(OUT / (mode + '.json'))
    assert result['passed'] and result['sha256'] == SHA and result['pid'] is None
    assert not any(result[k] for k in ('personalSaveAccessed', 'nativeWindows', 'osInput'))


if __name__ == '__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    run(sys.argv[1])
