"""Sweep the read-back FBXs against both sides of the ship and the new aft liners."""
import json
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fit

def rear_pose(t):
    fore=fit.doors.sample.motion(t)
    u=(-46.6-fore['Shoe'][1][2])/103.9*(46.9/103.9)
    # Invert the original smoothstep so both links and the central actuator use
    # the unmodified fore pose evaluated at the actual aft extension.
    p=.5-np.sin(np.arcsin(1.-2.*np.clip(u,0.,1.))/3.)
    poses=fit.doors.sample.motion(.38+.62*p)
    poses.update({name:fore[name] for name in ('DoorIn','DoorOut')})
    return poses

def run():
    scene=fit.scene();kit=fit.gear();bay=fit.doors.sample.bay
    cassette=fit.doors.triangles(fit.HERE/'model','SM_K01_AftBayCassette')
    result={}
    for name,site,side in [('fore-port',fit.FORE,-1),('aft-starboard',fit.REAR,1),('aft-port',fit.REAR,-1)]:
        rear=site==fit.REAR
        x,y=site
        static={}
        for k,all_tri in scene.items():
            if k in ('part_02444','part_02445','part_02446','part_02447'):continue
            tri=fit.near(all_tri,x,side*y)
            if len(tri):
                p=(tri-[x,side*y,-57 if rear else 0])*[1,side,1]+[561,180,0]
                static[k]=p
        if rear:static['Well']=cassette
        targets={k:(bay.bounds(p),fit.stock.tree(p)) for k,p in static.items()}
        hits={};min_door=float('inf');min_foot=float('inf')
        for i in range(201):
            t=i/200;poses=rear_pose(t) if rear else fit.doors.sample.motion(t)
            for n,tri in kit.items():
                rot,loc=poses[n];p=tri@rot.T+loc;b=bay.bounds(p)
                if n.startswith('Door'):min_door=min(min_door,b[0,2]+163.5-(57 if rear else 0))
                if n=='Shoe':
                    min_foot=min(min_foot,b[0,2]+163.5-(57 if rear else 0))
                    if i==200:sole=round(b[0,2]-(57 if rear else 0),5)
                    if i==0:packed=b[0,2]
                if n=='DoorOut' and i==0:crest=b[1,2]
                if n=='Mount' and i>0:continue
                maybe=[(k,tree) for k,(bb,tree) in targets.items() if bay.overlap(b,bb)]
                if not maybe:continue
                tree=fit.stock.tree(p)
                for k,other in maybe:
                    if n=='Mount' and k==('Well' if rear else 'part_02484'):continue
                    pairs=tree.overlap(other)
                    if pairs:
                        tag=n+'/'+k
                        hits.setdefault(tag,{'first':i,'pt':p[pairs[0][0]].mean(0).round(3).tolist()})['last']=i
        result[name]=dict(samples=201,intersections=hits,groundPlaneCm=-163.5,soleAtFullExtensionCm=sole,
                minDoorToGroundCm=round(min_door,4),closedSoleToBeadsCm=round(packed-crest,5),
                lowestFootRelativeToGroundCm=round(min_foot,4),relativeStrokeCm=46.9 if rear else 103.9)
        print(name,result[name],flush=True)
    (fit.OUT/'fit.json').write_text(json.dumps(result,indent=2))
    assert all(not r['intersections'] and abs(r['soleAtFullExtensionCm']+163.5)<.001 and
        r['closedSoleToBeadsCm']>.64 and r['minDoorToGroundCm']>0 for r in result.values())

if __name__=='__main__':run()
