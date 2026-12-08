"""Independent XY swept rectangles for the proposed interior loop, in mine-site metres."""
import math
import numpy as np
from yard643 import L, art, out, package, read, write, ref, sha

analysis=art/'analysis-c03-loading-p0'
sums=analysis/'SHA256SUMS.txt'
assert sha(sums)=='9e150b972b03c6e98ca4c40de21ce03461854070c5a613b84879d327541d3461'
items={n:h for h,n in (line.split('  ',1) for line in sums.read_text('utf-8-sig').splitlines())}
assert set(items)|{sums.name}=={f.relative_to(analysis).as_posix() for f in analysis.rglob('*') if f.is_file()}
assert all(sha(analysis/n)==h for n,h in items.items())
inputs=[analysis/'data/c03-loading-analysis.json',package/'data/c03-footprint.json',package/'data/build-report.json',
        L/'SourceData/runtime-cargo-bindings.json',L/'Content/Vessels/C03/bindings.json']
plan,ship,paint,cargo,ship_bindings=map(read,inputs)
assert sha(inputs[-1])==plan['sources']['bindings']['sha256']
layout=paint['layoutUeM']
visual=[m for m in cargo['models'] if m['sourcePath'].startswith('CargoRover/') and m['kind']=='visual']
mins=np.min([m['boundsMin'] for m in visual],axis=0)
maxs=np.max([m['boundsMax'] for m in visual],axis=0)
base=(maxs-mins)/100
assert np.allclose(base[:2],[1.245,1.48],atol=.001)
# Bound each steering/rolling wheel's complete subtree by a sphere about its imported centre.
wheel_sweep=np.zeros(2)
for wheel in cargo['motion']['rover']['wheels']:
    node=next(n for n in cargo['nodes'] if n['sourceId']==wheel)
    matrix=node['matrix']
    pivot=100*np.array([matrix[11],matrix[3],matrix[7]])
    parts=[m for m in visual if m['sourceId'].startswith(wheel+'/')]
    radius=max(np.linalg.norm(np.maximum(abs(np.array(m['boundsMin'])-pivot),abs(np.array(m['boundsMax'])-pivot))) for m in parts)
    wheel_sweep=np.maximum(wheel_sweep,(abs(pivot[:2])+radius)/100)
# Allow 85 cm from centre in both axes. Clearance below applies only to a centred travelling load,
# with the tool retracted on level ground. Cargo contacts are 55 × 60 cm half-extents.
half=.85
assert max(wheel_sweep)<half and max(base[:2])/2<half
route=np.array(plan['routeSiteM'],dtype=float)
legs=[math.dist(a,b) for a,b in zip(route,route[1:])]
assert round(sum(legs[:5]),1)==81.4 and round(sum(legs[5:]),1)==69.8
boxes={}
def add_box(name,extent):
    x0,x1,y0,y1=extent
    boxes[name]=(np.array([x0,y0]),np.array([x1,y1]))
add_box('hull',ship['parkedExtentSiteM'])
for name,part in ship['loadingPartsSiteM'].items():
    if 'AirlockStair' in name:add_box(name,part['extent'])
add_box('service desk',[4.85,5.55,11.6,12.4])
for num,x in layout['bayCentresX'].items():
    add_box('bay '+num,[x-layout['bayHalfLength'],x+layout['bayHalfLength'],-7.72,7.72])
minima={name:float('inf') for name in boxes}
fence=float('inf')
for a,b in zip(route,route[1:]):
    assert (a==b).any()  # axis-aligned travel; bounds equal the full straight-segment sweep
    lo=np.minimum(a,b)-half; hi=np.maximum(a,b)+half
    for name,(l,h) in boxes.items():
        delta=np.maximum(np.maximum(lo-h,l-hi),0)
        minima[name]=min(minima[name],float(np.linalg.norm(delta)))
    fence=min(fence,lo[0]+69.75,69.75-hi[0],lo[1]+59.75,59.75-hi[1])
assert min(minima.values())>0 and fence>0
tracks=ship_bindings['routes']['routes']
outside=[[k['roverCm'] for k in r['keys'] if k['time']<=16] for r in tracks]
assert all(next(k for k in r['keys'] if k['time']==0)['roverCm']==[-760,-960,-260] for r in tracks)
write(out/'loading-route-review.json',dict(kind='engineering planar sweep; not a drive simulation',inputFiles=[ref(p) for p in inputs],
    packageFiles=len(items)+1,siteAxes='X bow; positive Y toward lane',roverInstalledVisualParts=len(visual),
    roverRestExtentXYZm=base.tolist(),steeringWheelConservativeHalfXYm=wheel_sweep.tolist(),testHalfXYm=half,
    cargoCollisionHalfXYm=[.55,.60],rampWidthM=2.20,approachSideMarginM=round(1.10-half,3),
    workingConditions='level ground, centred carrier, forks retracted during circulation; no pedestrians or other traffic',
    clearanceM={k:round(v,3) for k,v in minima.items()},minFenceClearanceM=round(fence,3),
    routeLengthsM=[round(sum(legs[:5]),1),round(sum(legs[5:]),1)],actualRoverPathsToLiftCm=outside,
    motion='Piecewise linear interpolation. Steering changes the wheel modules, not chassis yaw. No minimum turn-radius field.',
    productionRouteUsesYardLoop=False,fenceEastInnerY_m=59.75,branchEndY_m=58.3,
    decision='Keep parking heading. The yard loop is feasible as a layout. Leave paint frozen until a gameplay route uses those junctions.'))
