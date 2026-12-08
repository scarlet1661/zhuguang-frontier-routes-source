"""Accept only a same-build, same-pose surface comparison from the real client."""
STATES = [v + '-' + p for v in ('near-exterior', 'berth-wide') for p in ('before', 'after')]


def metrics(p):
    assert p['passed'] and p['normalEntry'] and p['arrived'] and not p['personalSaveAccessed']
    assert p['simulationHeldOnlyForPairs']
    for name in ('oneNativeSurface', 'foundationQueryHit', 'sameRouteArrived'):
        assert p['checks'][name], name
    assert [s['file'] for s in p['samples']] == [n + '.png' for n in STATES]
    assert len(p['parts']) == 1
    part = p['parts'][0]
    assert part['before'].startswith('/Game/World428/Foundation574/Meshes/SM_W14_MotherRock.')
    assert part['after'].startswith('/Game/World428/Surface577BandFix/Meshes/SM_W14_MotherRock.')
    for i in (0, 2):
        a, b = p['samples'][i:i + 2]
        assert not a['after'] and b['after']
        for name in ('camera', 'rotation', 'fov', 'exposure', 'state', 'external', 'seated', 'phase', 'phaseProgress', 'siteRoot'):
            assert a[name] == b[name], name
    assert all(s['external'] and s['orbitManuallyTurned'] for s in p['samples'])
    assert p['samples'][0]['rangeCm'] <= 75000
