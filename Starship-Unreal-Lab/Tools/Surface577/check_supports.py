STATES=['near-supports-before','near-supports-after']
def metrics(p):
    assert p['passed'] and p['normalEntry'] and p['arrived'] and p['padSupports'] and not p['personalSaveAccessed']
    assert p['simulationHeldOnlyForPairs']
    for k in ('oneNativeSurface','foundationQueryHit','sameRouteArrived','originalEquipmentQueries','originalPadContact','padCollisionUnchanged','supportNoCollisionAtEntry','supportNoCollisionAtArrival'):
        assert p['checks'][k],k
    floor=min(-165.,p['padHullMinZ']-2.)
    assert -185<=floor<=-165 and abs(p['padBottomCm']-(floor-50))<1e-6
    assert [s['file'] for s in p['samples']]==[n+'.png' for n in STATES]
    a,b=p['samples'];assert not a['after'] and b['after']
    for k in ('camera','rotation','fov','exposure','state','external','seated','phase','phaseProgress','siteRoot','queries','padMesh','padTransform','padCollision','padQueryTransform','padQueryExtent','padMaterial'):
        assert a[k]==b[k],k
    assert a['padMaterial']=='/Game/World428/PadSurface577/MI_W14_Berth.MI_W14_Berth'
    assert a['phase']=='orbital_arrive' and all(s['external'] and s['orbitManuallyTurned'] for s in (a,b))
    assert len(a['supports'])==len(b['supports'])==2
    for x,y in zip(a['supports'],b['supports']):
        assert x['asset']==y['asset'] and x['transform']==y['transform'] and x['collision']==y['collision']==0
        assert not x['visible'] and y['visible']
