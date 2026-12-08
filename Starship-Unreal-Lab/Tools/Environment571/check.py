STATES=[v+'-'+p for v in ('approach-cockpit','approach-exterior','berth-exterior') for p in ('before','after')]
def metrics(p):
 assert p['passed'] and p['normalEntry'] and p['arrived'] and not p['personalSaveAccessed']
 assert p['simulationHeldOnlyForPairs'] and p['environment']['passed'] and p['environment']['instances']==61
 for k in ('native61Instances','quantumContextValid','xReleasesNavigation','cResumesDestination','sameRouteArrived'):assert p['checks'][k],k
 assert [s['file'] for s in p['samples']]==[s+'.png' for s in STATES]
 for i in (0,2,4):
  a,b=p['samples'][i:i+2];assert not a['after'] and b['after']
  for k in ('camera','rotation','fov','exposure','state','external','seated','phase','phaseProgress'):assert a[k]==b[k],k
 assert p['samples'][0]['seated'] and not p['samples'][0]['external']
 assert all(s['external'] for s in p['samples'][2:])
