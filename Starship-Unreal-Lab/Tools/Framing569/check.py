"""Validate the actual camera-pair receipt; no rendering or save access."""
def metrics(p):
 assert p['passed'] and p['normalEntry'] and p['arrived'] and p['naturalTimeBetweenPairs']
 assert p['routeOrigin']=='outer_hub' and p['routeDestination']=='belt_mine'
 expected={'k01Default4300','wheelBinding','sameVesselKeepsZoom','viewsKeepZoom','pauseBlocksWheel',
  'resumeKeepsZoom','drag','homeKeepsZoom','maxZoom','minZoom','c03DefaultUnchanged','switchBackK01',
  'xReleasesNavigation','cResumesSameDestination','handoffExecuted'}
 assert set(p['inputChecks'])==expected and all(p['inputChecks'].values())
 assert len(p['samples'])==4
 for a,b in (p['samples'][:2],p['samples'][2:]):
  assert not a['candidate'] and b['candidate']
  assert abs(a['requestedDistance']-3100)<.01 and abs(b['requestedDistance']-4300)<.01
  for key in ('state','phase','phaseProgress','direction','fov'):assert a[key]==b[key],key
  assert all(s['shipInFrame'] and s['cameraClear'] for s in (a,b))
  assert all(0<s['arm']<=s['requestedDistance']+.1 for s in (a,b))
 return True
