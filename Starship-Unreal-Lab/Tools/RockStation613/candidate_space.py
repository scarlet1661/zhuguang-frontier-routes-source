"""Check the delivered rock against the live scene table and recorded ship poses in station coordinates."""
import sys
from pathlib import Path
import numpy as np
from candidate_review import out,game
from greybox import overlaps,in_solid
from north_drift import ue_basis,xyz

sys.path.insert(0,str(game.lab/'Tools/Outer561'))
from review import unpack

def run(height=None,launch=False):
    receipt=game.read(out/'admission.json')
    geometry=Path(receipt['fbx'])
    branch=out
    if launch:
        branch=out/'launch-channel'
        geometry=branch/geometry.name
        assert game.digest(geometry)==game.read(branch/'launch-reopen.json')['fbxSHA']
    model=unpack(geometry)
    tris=model['tris'][:,:,[1,0,2]]
    native=game.read(out/'reopen.json')
    assert np.allclose(np.array([tris.min((0,1)),tris.max((0,1))]),native['siteBoundsCm'],atol=.02)
    if height is None:
        root=np.array(native['siteBoundsCm'])
        table=game.read(game.lab/'Content/World428/Data/environment571.json')
        distances={}
        for row in table['instances']:
            low,high=row['boundsUeCm']
            gaps=np.maximum(np.maximum(low-root[1],root[0]-high),0)
            distances[row['id']]=float(np.linalg.norm(gaps))
        assert len(distances)==61 and min(distances.values())>0
        protection=game.read(game.lab/'Automation/Evidence/Environment571/protection.json')
        boxes={k:[a['min'],a['max']] for k,a in protection['originalKeepClearCm'].items()}
        boxes['runtimePad']=game.read(game.lab/'Automation/Evidence/Foundation574/runtime-pad.json')['boundsCm']
        for low,high in boxes.values():
            assert not overlaps(tris,[low,high]) and not in_solid(tris,(np.array(low)+high)/2)
        game.write(out/'scene-clearance.json',dict(fbx=receipt['fbxSHA'],nativeBoundsCm=root.tolist(),
            worldSHA=game.digest(game.lab/'Content/World428/Data/environment571.json'),separatedEnvironmentRocks=len(distances),
            nearestBoxes=min(distances,key=distances.get),minimumBoxSeparationM=min(distances.values())/100,
            neverInsideProtectedBoxes=list(boxes)))
        return
    d=game.read(branch/str(height)/'phase-108.json')['presentationMetrics']
    hull=[xyz(d[k]) for k in ('hullMin','hullMax')]
    result=sweep_poses(tris,d['track'],hull)
    result.update(cameraStartPenetrating=sum(x['startPenetrating'] for x in d['track']),
                  scope='K01 recorded transforms, linear-position / shortest-arc interpolation between adjacent observations. Outer conservative AABB overlaps are candidates only.')
    game.write(branch/str(height)/'ship-clearance.json',result)

def sweep_poses(tris,track,hull,*,oriented=False):
    mins,maxs=tris.min(1),tris.max(1)
    from itertools import product
    corners=np.array(list(product(*zip(*hull))))
    r=np.linalg.norm(corners,axis=1).max()
    counts={'inbound':0,'outbound':0}
    hits=[]
    inside=False
    for a,b in zip(track,track[1:]):
        if a['outbound']!=b['outbound'] or b['s']-a['s']>.12:continue
        positions=[xyz(t['body']) for t in (a,b)]
        axes=[ue_basis(xyz(t['siteRot'])).T for t in (a,b)]
        if np.linalg.norm(positions[1]-positions[0])>10000:continue
        ends=np.concatenate([corners@frame+p for frame,p in zip(axes,positions)])
        # Axis-align only as a broad phase. A rotating corner between endpoints
        # can leave its chord by up to the sagitta of its rotation arc.
        theta=np.arccos(np.clip((np.trace(axes[0]@axes[1].T)-1)/2,-1,1))
        slack=r*(1-np.cos(theta/2))+.06
        low,high=ends.min(0)-slack,ends.max(0)+slack
        mask=np.all(maxs>=low,axis=1)&np.all(mins<=high,axis=1)
        if mask.any() and overlaps(tris[mask],[low,high]):
            if oriented:
                local=(tris[mask]-positions[0])@axes[0].T
                swept=(ends-positions[0])@axes[0].T
                possible=overlaps(local,[swept.min(0)-slack,swept.max(0)+slack])
            else:possible=True
            if possible:hits.append({'seconds':b['s'],'positionCm':positions[1].tolist()})
        if not counts['inbound']:inside=in_solid(tris,positions[0])
        counts['outbound' if a['outbound'] else 'inbound']+=1
    ranges={k:[round(min(xs)/100,2),round(max(xs)/100,2)] for k,flag in [('inbound',False),('outbound',True)] if (xs:=[xyz(t['body'])[0] for t in track if t['outbound']==flag])}
    return dict(segments=counts,siteRangesXM=ranges,startsInside=bool(inside),conservativeBoxHits=hits)

if __name__=='__main__':
    run(int(sys.argv[1]) if sys.argv[1:] else None,'--launch' in sys.argv)
