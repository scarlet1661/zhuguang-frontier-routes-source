"""Identity and same-camera checks; artistic benefit requires viewing the images."""
STATES = ['hood-front-before', 'hood-front-after']


def metrics(p):
    assert p.get('hood588') is True and p['passed'] and p['normalEntry']
    assert not p['personalSaveAccessed'] and p['simulationHeldOnlyForPairs']
    assert p['checks']['oneNativeSurface'] and p['checks']['otherAssetsUnchanged']
    assert p['checks']['flightVisualsInitialized'] and not p['transitBindingChanges']
    assert [s['file'] for s in p['samples']] == [s + '.png' for s in STATES]
    assert len(p['parts']) == 1
    part = p['parts'][0]
    assert part['before'] == '/Game/Wayfarer/Meshes/batch_013_part_02463.batch_013_part_02463'
    assert part['after'] == '/Game/Wayfarer/Inspection588/K01Hood/Meshes/part_02463.part_02463'
    assert part['collision'] == 0 and part['overrides'] == 0
    before, after = p['samples']
    assert not before['after'] and after['after']
    for field in ('camera', 'rotation', 'fov', 'exposure', 'state', 'external', 'seated', 'phase', 'phaseProgress', 'siteRoot'):
        assert before[field] == after[field], field
    assert before['camera'] == 'X=4213.564 Y=-523.784 Z=779.359'
    assert before['rotation'] == 'P=-9.090278 Y=172.913969 R=0.000000'
    assert before['fov'] == 52 and before['exposure'] == dict(method=0, min=1, max=1, bias=1)
    assert all(s['external'] and s['orbitManuallyTurned'] for s in p['samples'])
    assert before['rangeCm'] <= 75000 and before['phase'] == 'orbital_arrive'
