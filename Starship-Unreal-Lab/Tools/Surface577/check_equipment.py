STATES=['berth-connections-before','berth-connections-after']
def metrics(p):
 assert p['passed'] and p['normalEntry'] and p['arrived'] and not p['personalSaveAccessed']
 assert p['simulationHeldOnlyForPairs']
 for k in ('oneNativeSurface','foundationQueryHit','sameRouteArrived','originalEquipmentQueries'):assert p['checks'][k],k
 assert [s['file'] for s in p['samples']]==[n+'.png' for n in STATES]
 assert len(p['parts'])==1 and len(p['equipment'])==2
 assert p['parts'][0]['before']==p['parts'][0]['after']
 assert p['parts'][0]['after'].startswith('/Game/World428/Foundation574/Meshes/')
 for d in p['equipment']:
  assert d['before'].startswith('/Game/World428/Finish563/Meshes/')
  assert d['after'].startswith('/Game/World428/Connections577/Meshes/')
  assert d['query']!=d['after'] and d['noVisualCollision']
 a,b=p['samples'];assert not a['after'] and b['after']
 for k in ('camera','rotation','fov','exposure','state','external','seated','phase','phaseProgress','siteRoot','queries'):assert a[k]==b[k],k
 assert all(s['external'] and s['orbitManuallyTurned'] for s in p['samples'])

