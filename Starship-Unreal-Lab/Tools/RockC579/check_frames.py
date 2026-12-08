"""Validate MAIN579 observer identity and pairing, not visual quality."""
STATES = ['near-exterior-before', 'near-exterior-after']


def metrics(p):
    assert p.get('rockC579') is True, 'Expected MAIN579 RockC observer'
    assert p['passed'] and p['normalEntry'] and p['arrived']
    assert not p['personalSaveAccessed'] and p['simulationHeldOnlyForPairs']
    for name in ('oneNativeSurface', 'privateVisualKeepsQuery', 'otherAssetsUnchanged', 'sameRouteArrived'):
        assert p['checks'][name], name
    assert [s['file'] for s in p['samples']] == [s + '.png' for s in STATES]
    assert len(p['parts']) == 1
    part = p['parts'][0]
    assert part['before'] == '/Game/World428/Finish568/Meshes/SM_W04_Mine_RockC.SM_W04_Mine_RockC'
    assert part['after'] == '/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC.SM_W04_Mine_RockC'
    before, after = p['samples']
    assert not before['after'] and after['after']
    for field in ('camera', 'rotation', 'fov', 'exposure', 'state', 'external', 'seated', 'phase', 'phaseProgress', 'siteRoot'):
        assert before[field] == after[field], field
    assert all(s['external'] and s['orbitManuallyTurned'] for s in p['samples'])
    assert before['rangeCm'] <= 75000 and before['phase'] == 'orbital_arrive'
