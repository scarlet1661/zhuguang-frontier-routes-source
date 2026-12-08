"""MAIN588 admission reuses the already verified MAIN587 FBX/array checks.

The probe only exercises the new whole-hood boundary; it is not author acceptance.
"""
import argparse
import copy
import importlib.util
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(L / 'Tools'))
from CockpitSurface587 import check_scope as shared

E = L / 'Automation/Evidence/Hood588'
CONTRACT = L / 'Docs/ArtContracts/ART-K01-01-hood-surface-main588.json'
CONTRACT_SHA = 'dcc39118a406d8f44493c50a1397a71f9b44c5c094a0bfa4459b7400dcdcb32e'
PRIVATE_SLOT = 'mat_k01hood588'


def context():
    shared.require(shared.sha(CONTRACT) == CONTRACT_SHA, 'MAIN588 contract identity changed')
    q = json.loads(CONTRACT.read_text('utf-8-sig'))
    rows = [next(r for r in q['sources'] if Path(r['path']).name == n)
            for n in ('batch_013.fbx', 'k1_fbx.py')]
    for row in rows:
        shared.require(shared.sha(Path(row['path'])) == row['sha256'], 'source identity changed')
    spec = importlib.util.spec_from_file_location('hood588_fbx', rows[1]['path'])
    fbx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fbx)
    # MAIN587 functions use one private-slot setting per process; their source stays untouched.
    shared.PRIVATE_SLOT = PRIVATE_SLOT
    return q, fbx, fbx.parse_fbx(Path(rows[0]['path']))


def probe(q, fbx, top):
    row = q['parts'][0]
    shared.require(row['id'] == 'part_02463' and row['allowedSourcePolygons'] == list(range(303, 418)),
                   'unexpected whole hood boundary')
    old = fbx.batch_models(None, wanted={row['id']}, top=top)[row['id']]
    _, geo, _ = shared.objects_for(fbx, top, row['id'])
    basis = shared.basis(fbx, geo, len(old['corners']))
    candidate = copy.deepcopy(old)
    candidate['slots'].append(PRIVATE_SLOT)
    # Last face of the connected hood is allowed; immediately following face is not.
    candidate['mat'][417] = 2
    k = int(candidate['starts'][417])
    candidate['UV']['UVMap'][k:k+3] = [[.25,.25],[.75,.25],[.25,.75]]
    good = shared.check_face_arrays(old, candidate, row, basis, basis)
    shared.require(good['materialChangedFaces'] == [417], 'wrong allowed face')
    candidate['mat'][418] = 2
    try:
        shared.check_face_arrays(old, candidate, row, basis, basis)
    except ValueError as exc:
        shared.require('material outside scope' in str(exc), 'wrong boundary rejection')
        return dict(acceptedFace=417, rejectedFace=418, error=str(exc),
                    reused='MAIN587 parser/tree/geometry/UV1/transform/slot/basis protection; old probes not rerun')
    raise AssertionError('material change crossed the complete hood boundary')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--probe', action='store_true')
    mode.add_argument('--candidate', type=Path)
    ap.add_argument('--report', type=Path, required=True)
    args = ap.parse_args()
    report = args.report.resolve()
    shared.require(report.is_relative_to(E.resolve()) and not report.exists(), 'new package-external report required')
    q, fbx, top = context()
    result = dict(task='MAIN588 engineering tool' if args.probe else 'MAIN588 candidate mesh',
                  contractSHA=CONTRACT_SHA, sharedCheckerSHA=shared.sha(Path(shared.__file__)),
                  authorCandidateChecked=not args.probe, installed=False, unrealVerified=False, gpuVerified=False,
                  notCovered=['texture/binding/package identity', 'optional normal shader', 'native import/reopen',
                              'normal-view benefit, mip filtering and cockpit visibility'])
    try:
        result['details'] = probe(q, fbx, top) if args.probe else shared.check_file(fbx, top, args.candidate.resolve(), q['parts'][0])
        result['passed'] = True
    except (ValueError, AssertionError) as exc:
        result.update(passed=False, error=str(exc))
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_bytes((json.dumps(result, ensure_ascii=False, indent=2)+'\n').encode())
    print(json.dumps(dict(passed=result['passed'], report=str(report), authorCandidateChecked=result['authorCandidateChecked']), ensure_ascii=False))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
