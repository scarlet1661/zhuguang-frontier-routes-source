"""MAIN583 admission: reuse the accepted strict UV/TBN checker for RockMain."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/RockMain583'
C = L / 'Docs/ArtContracts/ART-WORLD-13-rockmain-material-main583.json'
sys.path.insert(0, str(L / 'Tools'))
from RockC579.check_scope import check, base

sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
ref = lambda p: dict(path=str(p), sha256=sha(p))


def verify(candidate):
    contract = json.loads(C.read_bytes())
    source = Path(contract['main']['source']['path'])
    assert sha(source) == contract['main']['source']['sha256'], 'Contract source changed'
    candidate = candidate.resolve()
    assert candidate.is_file() and candidate != source, 'Expected an independent candidate file'
    result = check(base.k.read(source), base.k.read(candidate))
    expected = contract['main']['geometry']
    for field in ('triangles', 'vertices', 'slots'):
        assert result[field] == expected[field], field
    result.update(candidate=ref(candidate), source=ref(source), contract=ref(C))
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--candidate', type=Path, required=True)
    ap.add_argument('--report', type=Path, required=True)
    args = ap.parse_args()
    report = args.report.resolve()
    assert report.is_relative_to(E) and not report.exists(), 'Use a new engineering evidence path'
    result = verify(args.candidate)
    expected = result.pop('nativeExpected')
    npz = report.with_suffix('.npz')
    assert not npz.exists()
    report.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(npz, **{k: np.array(v) for k, v in expected.items()})
    result.update(task='MAIN583', passed=True, nativeExpected=ref(npz),
        tool=ref(Path(__file__)), reusedChecker=ref(L/'Tools/RockC579/check_scope.py'),
        reusedParser=ref(L/'Tools/Rock568/mesh_delta.py'),
        installed=False, unrealVerified=False, gpuVerified=False, personalSaveAccessed=False,
        notCovered=['Frozen package completeness', 'Material/texture recipe', 'Native import and reopen', 'Visual improvement'])
    report.write_bytes((json.dumps(result, ensure_ascii=False, indent=2)+'\n').encode('utf-8'))
    print(json.dumps(dict(passed=True, report=str(report))))


if __name__ == '__main__':
    main()
