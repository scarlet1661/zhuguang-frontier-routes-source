STATES=[v+'-'+p for v in ('approach-exterior','near-exterior','berth-wide') for p in ('before','after')]


def metrics(p):
    assert p['passed'] and p['normalEntry'] and p['arrived'] and not p['personalSaveAccessed']
    assert p['simulationHeldOnlyForPairs'] and p['environment']['passed'] and p['environment']['instances']==61
    for k in ('oneNativeFoundation','quantumContextValid','xReleasesNavigation','cResumesDestination','foundationQueryHit','sameRouteArrived'):
        assert p['checks'][k],k
    assert [s['file'] for s in p['samples']]==[s+'.png' for s in STATES]
    for i in (0,2,4):
        a,b=p['samples'][i:i+2];assert not a['after'] and b['after']
        for k in ('camera','rotation','fov','exposure','state','external','seated','phase','phaseProgress'):
            assert a[k]==b[k],k
    assert all(s['external'] and s['orbitManuallyTurned'] for s in p['samples'])
    # The 2 km trigger is measured at the seated eye before switching to the
    # ordinary orbit. The orbit eye can move outward by the existing 43 m arm;
    # allow 50 m for that camera transition, not an earlier flight trigger.
    assert p['samples'][0]['rangeCm']<=205000 and p['samples'][2]['rangeCm']<=75000
