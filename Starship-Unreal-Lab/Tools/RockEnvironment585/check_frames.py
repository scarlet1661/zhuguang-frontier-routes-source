"""Check actual MAIN585 scene identity and pairs; visual judgement stays separate."""
import math

STATES = ['near-exterior-before', 'near-exterior-after']
EXPECTED = {
    'A03': ('RockC', .5028), 'A04': ('RockC', .7209),
    'B01': ('RockC', .639), 'B02': ('RockC', .6379),
    'C03': ('RockC', .9335), 'C04': ('RockC', .8315),
    'E00': ('RockC', .8584), 'E01': ('RockC', 1.0036),
    'D12': ('RockC', 2.5054), 'D13': ('RockC', 2.5605),
    'D14': ('RockC', 3.4731), 'D15': ('RockC', 3.0956),
    'D16': ('RockC', 3.0852), 'D17': ('RockC', 3.6398),
    'A00': ('RockMain', 1.1024), 'C00': ('RockMain', 1.6339),
    'D00': ('RockMain', 2.2563), 'D01': ('RockMain', 2.2347),
    'D02': ('RockMain', 3.5799), 'D03': ('RockMain', 2.5977),
    'D04': ('RockMain', 2.3171), 'D05': ('RockMain', 3.9014),
}


def metrics(p):
    assert p.get('rockEnvironment585') is True, 'Expected environment585 observer, not an old single-rock receipt'
    assert p['passed'] and p['normalEntry'] and p['arrived']
    assert not p['personalSaveAccessed'] and p['simulationHeldOnlyForPairs']
    for name in ('exact22EnvironmentalVisuals', 'privateVisualKeepsQuery',
                 'physicalScaleAndPrivateParameters', 'otherAssetsUnchanged', 'sameRouteArrived'):
        assert p['checks'][name], name
    assert p['environment']['passed'] and p['environment']['instances'] == 61
    assert len(p['parts']) == 22
    assert {r['id'].rsplit('/', 1)[-1] for r in p['parts']} == set(EXPECTED)
    for row in p['parts']:
        id_ = row['id'].rsplit('/', 1)[-1]
        kind, scale = EXPECTED[id_]
        folder, metres = ('RockC579', 290.) if kind == 'RockC' else ('RockMain583', 420.)
        assert row['id'] == f"belt_mine/environment/{'far' if id_.startswith('D') else 'middle'}/{id_}"
        assert row['before'] == f'/Game/World428/Finish568/Meshes/SM_W04_Mine_{kind}.SM_W04_Mine_{kind}'
        assert row['after'] == f'/Game/World428/{folder}/Meshes/SM_W04_Mine_{kind}.SM_W04_Mine_{kind}'
        assert row['parent'] == f'/Game/World428/{folder}/Materials/MI_W13_{folder}_Photo.MI_W13_{folder}_Photo'
        assert row['query'] == f'/Game/World428/Placed/SM_W04_Mine_{kind}.SM_W04_Mine_{kind}'
        assert math.isclose(row['scale'], scale, rel_tol=1e-8)
        for field, period in [('DetailTiling', 3.), ('SecondTiling', 7.5)]:
            assert abs(row[field] - metres * scale / period) <= 1e-4, (id_, field)
    assert [s['file'] for s in p['samples']] == [s + '.png' for s in STATES]
    before, after = p['samples']
    assert not before['after'] and after['after']
    for field in ('camera', 'rotation', 'fov', 'exposure', 'state', 'external', 'seated', 'phase', 'phaseProgress', 'siteRoot'):
        assert before[field] == after[field], field
    assert all(s['external'] and s['orbitManuallyTurned'] for s in p['samples'])
    assert before['rangeCm'] <= 75000 and before['phase'] == 'orbital_arrive'
