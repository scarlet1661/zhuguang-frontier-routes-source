"""Same-pose ordinary acceptance for revised mother rock and visual equipment."""
STATES = [v+'-'+p for v in ('near-exterior','berth-wide','berth-connections') for p in ('before','after')]

def metrics(p):
    assert p['passed'] and p['normalEntry'] and p['arrived'] and not p['personalSaveAccessed']
    assert p['simulationHeldOnlyForPairs']
    for k in ('oneNativeSurface','foundationQueryHit','sameRouteArrived','originalEquipmentQueries'):
        assert p['checks'][k],k
    assert [s['file'] for s in p['samples']]==[n+'.png' for n in STATES]
    assert len(p['parts'])==1 and len(p['equipment'])==2
    assert p['parts'][0]['before'].startswith('/Game/World428/Foundation574/Meshes/')
    assert p['parts'][0]['after'].startswith('/Game/World428/Surface577R1/Meshes/')
    for d in p['equipment']:
        assert d['before'].startswith('/Game/World428/Finish563/Meshes/')
        assert d['after'].startswith('/Game/World428/Connections577/Meshes/')
        assert d['query']!=d['after'] and d['noVisualCollision']
    for i in (0,2,4):
        a,b=p['samples'][i:i+2]
        assert not a['after'] and b['after']
        for k in ('camera','rotation','fov','exposure','state','external','seated','phase','phaseProgress','siteRoot','queries'):
            assert a[k]==b[k],k
    assert all(s['external'] and s['orbitManuallyTurned'] for s in p['samples'])
    assert p['samples'][0]['rangeCm']<=75000

