"""Known-risk probes for MAIN509's new geometry guards; modifies memory only."""
import copy
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import check_candidate as check


def main():
    contract, baseline, old = check.sources()
    results = {}
    control = check.inspect_all(old, old, baseline, contract)
    assert control['guardsPassed'] and not control['envelopeReviewRequired'], control
    results['unchanged_source_control'] = True

    cabinet = 'SM_C03_Cooling_A'
    inventory = baseline['meshInventory'][cabinet]
    inset = copy.deepcopy(old[cabinet])
    f = inset['faces'][0]
    f['position'] = f['position'].mean(0) + (f['position'] - f['position'].mean(0)) * 0.9
    r = check.inspect_mesh(old[cabinet], inset, inventory)
    assert not r['errors'] and not r['envelopeReviewFaces'], r
    results['local_detail_inside_allowed_solid'] = True

    interior = 'SM_C03_Interior'
    inv_i = baseline['meshInventory'][interior]
    screen = next(p for p in inv_i['parts'] if p['name'] == 'instrument_0_plane')['originalFaceStart']
    changed = copy.deepcopy(old[interior])
    changed['faces'][screen]['uv'][1][0, 0] += 0.01
    r = check.inspect_mesh(old[interior], changed, inv_i)
    assert r['missingProtectedFaces'] == 1 and r['errors'], r
    results['protected_screen_uv1_edit_rejected'] = True

    intrusion = copy.deepcopy(old[cabinet])
    intrusion['faces'][0]['position'][0, 1] = 276.0
    r = check.inspect_mesh(old[cabinet], intrusion, inventory)
    assert 0 in r['envelopeReviewFaces'], r
    results['detail_in_service_aisle_flagged'] = True

    origin = copy.deepcopy(old[cabinet])
    origin['transforms'] = ['changed origin']
    assert 'transforms changed' in check.inspect_mesh(old[cabinet], origin, inventory)['errors']
    results['node_transform_change_rejected'] = True

    oversized = dict(old)
    oversized[cabinet] = dict(old[cabinet])
    # 4001 source quads add 8002 triangles, over the independently set 8000 limit.
    oversized[cabinet]['faces'] = old[cabinet]['faces'] + [old[cabinet]['faces'][0]] * 4001
    r = check.inspect_all(old, oversized, baseline, contract)
    assert r['netAddedTriangles'] == 8002 and not r['triangleBudgetPassed'] and not r['guardsPassed'], r
    results['8002_added_triangles_rejected'] = True

    report = dict(passed=True, scope='Checker verification, not candidate acceptance', probes=results,
                  frozenFilesWritten=False, gpuUsed=False)
    path = Path(__file__).resolve().parents[2] / 'Automation/Evidence/Detail509/checker-check.json'
    path.write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode('utf-8'))
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
