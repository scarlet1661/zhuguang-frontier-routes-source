"""Read-only acceptance of the single MAIN423 shoulder normal candidate."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
ROOT = LAB / 'Automation/Evidence/Exterior427'
ART = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1'
PACKAGE = ART / 'candidate-starboard-surface-p0'
IDENTITY = '4f806b6fd8ba98dd7687165a3f9f609ddefac9130a78426877c69c9f45804918'
sys.path.insert(0, str(LAB / 'Tools/Workflow'))
from handoff import verify

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    entries = verify(PACKAGE, IDENTITY)
    prep = verify(ART / 'prep-starboard-surface', 'c0155ff1d6a0f324cb178c061e2be6f7a245694ab3f67909827c7073387f2bf3')
    manifest = json.loads((PACKAGE / 'manifest.json').read_bytes())
    source = ART / 'source-starboard-surface-p0'
    assert all(sha(source / n) == h for n, h in manifest['source']['files'].items())
    assert not any(manifest[k] for k in ('unrealVerified', 'gpuVerified', 'installed'))
    contract = LAB / 'Docs/ArtContracts/ART-K01-01-surface-continuity-main423.json'
    assert sha(contract) == manifest['contract']['sha256']
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
    with (ROOT / 'author-check.log').open('wb') as log:
        run = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(source / 'k14_check.py'),
                              str(LAB.parent), str(PACKAGE), '--no-write'],
                             env=env, stdout=log, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW,
                             timeout=120)
    output = (ROOT / 'author-check.log').read_text('utf-8')
    assert run.returncode == 0 and 'K14_CHECK 12/12 not written' in output, output
    assert all(sha(PACKAGE / n) == h for n, h in entries.items()), 'Frozen input changed'
    result = dict(task='MAIN427', package=str(PACKAGE), packageSha256sums=IDENTITY,
                  files=len(entries)+1, sourceFiles=len(manifest['source']['files']),
                  prepFiles=len(prep)+1, cpuDeltaPassed=True, authorChecks='12/12 independently rerun read-only',
                  nativeExecuted=False, gpuVerified=False, installed=False,
                  candidateSha256=manifest['changed']['part_02488']['sha256'],
                  scope='156 normals and UV0 tangent bases; geometry, UV, slots, protected corners and cowl unchanged',
                  evidenceLogSha256=sha(ROOT/'author-check.log'),
                  visualConclusion='CPU normal continuity is improved; whole-ship quality remains unverified',
                  reused='Same geometry: no repeated contact/collision/silhouette or gameplay regression')
    (ROOT / 'cpu.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', 'utf-8')
    print(json.dumps(result, ensure_ascii=False))

if __name__ == '__main__':
    main()
