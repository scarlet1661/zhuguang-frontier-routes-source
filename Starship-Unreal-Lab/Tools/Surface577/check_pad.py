STATES=['berth-pad-before','berth-pad-after']
def metrics(p):
    assert p['passed'] and p['normalEntry'] and p['arrived'] and p['padSurface'] and not p['personalSaveAccessed']
    assert p['simulationHeldOnlyForPairs']
    floor=min(-165.,p['padHullMinZ']-2.)
    assert -185.<=floor<=-165. and abs(p['padTopCm']-floor)<1e-6
    assert abs(p['padBottomCm']-(floor-50.))<1e-6
    for k in ('oneNativeSurface','foundationQueryHit','sameRouteArrived','originalEquipmentQueries','originalPadContact','padCollisionUnchanged'):
        assert p['checks'][k],k
    assert [s['file'] for s in p['samples']]==[n+'.png' for n in STATES]
    a,b=p['samples'];assert not a['after'] and b['after']
    for k in ('camera','rotation','fov','exposure','state','external','seated','phase','phaseProgress','siteRoot','queries','padMesh','padTransform','padCollision','padQueryTransform','padQueryExtent'):
        assert a[k]==b[k],k
    assert a['padMaterial']!=b['padMaterial']
    assert b['padMaterial']=='/Game/World428/PadSurface577/MI_W14_Berth.MI_W14_Berth'
    assert b['padMesh']=='/Engine/BasicShapes/Cube.Cube' and b['padCollision']==0
    assert all(s['external'] and s['orbitManuallyTurned'] for s in p['samples'])
