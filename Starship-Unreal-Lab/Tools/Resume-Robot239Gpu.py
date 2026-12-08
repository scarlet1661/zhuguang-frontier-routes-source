"""Resume the immutable MAIN239 visual-only candidate, then restore package pointers.
No build, install, desktop update or personal save access. Existing Shipping GPU /
player / ordinary-token / no-window / no-input gates remain authoritative.
"""
from pathlib import Path
import ctypes, hashlib, json, shutil, subprocess, sys

LAB = Path(__file__).resolve().parents[1]
E = LAB / 'Automation/Evidence'
OUT = E / 'RobotP1239-20261030'
NAMES = ('runtime-package-plan.json', 'runtime-package-verification.json', 'player-package-verification.json')

def read(p):
    return json.loads(p.read_text('utf-8-sig'))

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def main():
    assert not ctypes.windll.shell32.IsUserAnAdmin(), 'Ordinary token required'
    plan = read(OUT / 'package-plan.json')
    assert plan['task'] == 'MAIN239-robot-package' and plan['testOnly'] and not plan['desktopEligible']
    receipt = read(OUT / NAMES[1])
    root = Path(receipt['candidate']).resolve()
    assert root == (LAB / 'Builds/Unreal-Candidate-20261029-164902-511a2708-main239-r1').resolve()
    for rel, digest in receipt['fileHashes'].items():
        assert sha(root / rel) == digest, rel
    current = {n: (E / n).read_bytes() for n in NAMES}
    for n in NAMES:
        assert current[n] == (OUT / 'package-before' / n).read_bytes(), 'Another package task changed pointers; inspect before resuming'
    files = {NAMES[0]: OUT / 'package-plan.json', NAMES[1]: OUT / NAMES[1], NAMES[2]: OUT / NAMES[2]}
    auth = LAB / 'Automation/shipping-acceptance-authorization.json'
    old_auth = auth.read_bytes() if auth.exists() else None
    exe = Path(read(files[NAMES[2]])['executable'])
    try:
        for name, path in files.items():
            shutil.copy2(path, E / name)
        auth.write_text(json.dumps(dict(task='MAIN239', scope='fixed-shipping-robot-30',
            executableSha256=sha(exe), consumed=False, lowGpuGate=True, noUAC=True,
            noOSInput=True, personalSaveAccessed=False, resolution=[1920,1080],
            verifierSha256=sha(LAB / 'Tools/Verify-ShippingRuntime.py')), indent=2), encoding='utf-8')
        p = subprocess.run([sys.executable, '-B', str(LAB / 'Tools/Verify-ShippingRuntime.py')],
            cwd=LAB, shell=False, creationflags=subprocess.CREATE_NO_WINDOW)
        return p.returncode
    finally:
        if auth.exists() and read(auth).get('task') == 'MAIN239':
            shutil.copy2(auth, OUT / 'gpu-authorization-last.json')
            if old_auth is not None:
                auth.write_bytes(old_auth)
        for name, path in files.items():
            if (E / name).read_bytes() == path.read_bytes():
                (E / name).write_bytes(current[name])
            else:
                print('Pointer changed by another task; not restored: ' + name, file=sys.stderr)

if __name__ == '__main__':
    sys.exit(main())
