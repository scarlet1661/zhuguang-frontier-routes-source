"""Read-only MAIN528 author acceptance; reproduce once into engine evidence.

This proves input identity and reproducibility, not the shader's runtime cause.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
ART = ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-FLIGHT-03-quantum-boundary-v1'
PACKAGE = ART / 'candidate-p0'
EVIDENCE = LAB / 'Automation/Evidence/Quantum529'
EXPECTED = '7eb920fcfd5bcceb07f781c752ad278f2c551197f4ab35d36bc07abebbd31ca7'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


def identity():
    sums = PACKAGE / 'SHA256SUMS.txt'
    assert sha(sums) == EXPECTED
    rows = []
    for line in sums.read_text('utf-8-sig').splitlines():
        digest, name = line.split(maxsplit=1)
        path = PACKAGE / name.lstrip('*')
        assert path.resolve().is_relative_to(PACKAGE.resolve())
        assert sha(path) == digest, path
        rows.append(dict(path=path.relative_to(PACKAGE).as_posix(), sha256=digest))
    actual = {p.relative_to(PACKAGE).as_posix() for p in PACKAGE.rglob('*') if p.is_file()}
    assert actual == {r['path'] for r in rows} | {'SHA256SUMS.txt'}
    source = read(PACKAGE / 'data/sources.json')
    refs = [source['contract']] + source['sources'] + source['alsoRead']
    for row in refs:
        assert sha(ROOT / row['path']) == row['sha256'], row['path']
    return rows, refs


def main():
    rows, refs = identity()
    output = EVIDENCE / 'reproduced'
    assert not output.exists(), 'Re-use the completed receipt; do not repeat or overwrite an attempt.'
    output.mkdir(parents=True)
    programs = []
    for name in ('f03_project.py', 'f03_framing.py'):
        script = ART / 'source-p0' / name
        frozen = PACKAGE / 'source' / name
        assert sha(script) == sha(frozen), 'Read reviewed source only'
        result = subprocess.run([sys.executable, '-B', str(script), str(output)],
                                capture_output=True, text=True, encoding='utf-8',
                                env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1',
                                     'OPENBLAS_NUM_THREADS': '2', 'OMP_NUM_THREADS': '2'},
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
                                timeout=120)
        (EVIDENCE / (name + '.log')).write_bytes((result.stdout + result.stderr).encode('utf-8'))
        assert result.returncode == 0, name
        programs.append(dict(path=str(script), sha256=sha(script), exitCode=result.returncode))
    for name in ('projection.json', 'framing.json'):
        assert read(output / name) == read(PACKAGE / 'data' / name), name
    images = []
    for original in (PACKAGE / 'views').glob('*.png'):
        assert sha(original) == sha(output / original.name), original.name
        images.append(dict(path=str(original), sha256=sha(original),
                           kind='Route527 game baseline with author CPU analytical overlay'))
    rows_after, refs_after = identity()
    assert rows_after == rows and refs_after == refs
    write(EVIDENCE / 'cpu-review.json', dict(
        task='MAIN529', package=str(PACKAGE), sha256sums=EXPECTED,
        contentFiles=len(rows), totalFiles=len(rows)+1, sourceReferences=len(refs),
        passed=True, reproduction=programs, jsonEqual=['projection.json', 'framing.json'],
        images=images, frozenUnchanged=True, installed=False, unrealVerified=False,
        gpuVerified=False, personalSaveAccessed=False,
        limits=[
            'Reproduction uses author algorithms, not independent runtime confirmation.',
            'FX actor transform is assumed; HUD masks are measured visible panels, not runtime arrays.',
            'Screen-space vertex-color interpolation is approximate, not perspective-correct GPU interpolation.',
            '4210 cm framing recommendation covers only three recorded directions and hull vertices.',
        ]))
    print(json.dumps(dict(passed=True, files=len(rows)+1, refs=len(refs),
                          reproduced=['projection', 'framing'], images=len(images))))


if __name__ == '__main__':
    main()
