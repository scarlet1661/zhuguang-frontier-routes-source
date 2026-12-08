"""Exercise new per-face admission boundaries, without writing an author FBX."""
import copy
import json
import sys
from pathlib import Path

import numpy as np

from check_scope import (CONTRACT_SHA, E, PRIVATE_SLOT, basis, check_face_arrays,
                         context, objects_for, require, same_tree, sha)


def main():
    report = Path(sys.argv[1]).resolve()
    require(report.is_relative_to(E.resolve()) and not report.exists(), 'new evidence report required')
    contract, source, fbx, top = context()
    models = fbx.batch_models(None, wanted={p['id'] for p in contract['parts']}, top=top)
    passed = []
    for row in contract['parts']:
        old = models[row['id']]
        _, geo, _ = objects_for(fbx, top, row['id'])
        old_basis = basis(fbx, geo, len(old['corners']))
        face = row['allowedSourcePolygons'][0]
        corner = int(old['starts'][face])
        new = copy.deepcopy(old)
        new['slots'].append(PRIVATE_SLOT)
        new['mat'][face] = 2
        new['UV']['UVMap'][corner:corner + 3] = [[.25, .25], [.75, .25], [.25, .75]]
        result = check_face_arrays(old, new, row, old_basis, copy.deepcopy(old_basis))
        require(result['materialChangedFaces'] == [face], 'subset must be allowed')
        passed.append(dict(case=f"{row['id']}: one allowed face, other polygons untouched", accepted=True))
        if row['id'] != 'part_02460':
            continue
        protected_face = next(i for i in range(len(old['starts'])) if i not in row['allowedSourcePolygons'])
        protected_corner = int(old['starts'][protected_face])
        cases = []
        broken = copy.deepcopy(new)
        broken['UV']['UVMap'][protected_corner, 0] += .01
        cases.append(('UV0 outside scope', broken, old_basis))
        broken = copy.deepcopy(new)
        broken['mat'][protected_face] = 2
        cases.append(('material outside scope', broken, old_basis))
        broken = copy.deepcopy(new)
        broken['slots'][:2] = broken['slots'][:2][::-1]
        cases.append(('slot order', broken, old_basis))
        broken = copy.deepcopy(new)
        broken['V'][0, 0] += .001
        cases.append(('protected V', broken, old_basis))
        changed_basis = copy.deepcopy(old_basis)
        key = next(k for k in old_basis if k[1] == 'UVMap')
        changed_basis[key][protected_corner, 0] += .01
        cases.append(('outside scope', new, changed_basis))
        for reason, candidate, candidate_basis in cases:
            try:
                check_face_arrays(old, candidate, row, old_basis, candidate_basis)
            except ValueError as exc:
                require(reason in str(exc), f'wrong rejection: {exc}')
                passed.append(dict(case=reason, rejected=True, error=str(exc)))
            else:
                raise AssertionError(f'accepted invalid mutation: {reason}')
        # A transformation hidden in FBX properties must not pass the array checks alone.
        model, _, _ = objects_for(fbx, top, row['id'])
        bad_model = copy.deepcopy(model)
        props = fbx.find(bad_model[2], 'Properties70')[0][2]
        entry = next(p for p in props if p[1][0] == b'Lcl Rotation')
        entry[1][4] += 1
        try:
            same_tree(model, bad_model, object_root=True)
        except ValueError as exc:
            require('protected property' in str(exc), str(exc))
            passed.append(dict(case='FBX transform changed', rejected=True, error=str(exc)))
        else:
            raise AssertionError('accepted changed FBX transform')
    result = dict(task='MAIN587 engineering tool self-check', passed=True,
                  contractSHA=CONTRACT_SHA, sourceSHA=sha(source), cases=passed,
                  authorCandidateChecked=False, authorFilesWritten=False, gpuUsed=False,
                  note='Only in-memory mutations of the pinned source. Not candidate admission or visual acceptance.')
    report.write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    print(json.dumps(dict(passed=True, cases=len(passed), report=str(report)), ensure_ascii=False))


if __name__ == '__main__':
    main()
