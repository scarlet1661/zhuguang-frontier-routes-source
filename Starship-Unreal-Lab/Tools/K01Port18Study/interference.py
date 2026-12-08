"""Measure true crossings on the ten outlet assemblies and identify obstructing panels."""
import json
import sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
geometry=Path(sys.argv[-1]).resolve()
sys.path.insert(0,str(HERE))
from shoulder_site import ROOT,src,load_site

out=ROOT/'Automation/Evidence/K01Port18Study'
manifest=json.loads((geometry/'manifest.json').read_bytes())['parts']
sites=json.loads((geometry/'stations.json').read_bytes())
def raw(tris):
    return BVHTree.FromPolygons(tris.reshape(-1,3).tolist(),np.arange(len(tris)*3).reshape(-1,3).tolist(),all_triangles=True)

ms,_=load_site()
for k,row in manifest.items():
    ms[k]=(src.batch_models(geometry/row['fbx'],{k})[k],np.array(row['pivotCm']))

parts={}
for k,(m,origin) in ms.items():
    world=m['V']*[100,-100,100]+origin
    ids=m['corners'][src.triangles(m)]
    tris=world[ids]
    parts[k]=(tris,tris.min(1),tris.max(1))

def crossing_length(a,b,tol=.003):
    def normal(t):
        n=np.cross(t[1]-t[0],t[2]-t[0])
        return n/max(np.linalg.norm(n),1e-15)
    na,nb=normal(a),normal(b)
    da=(a-b[0])@nb;db=(b-a[0])@na
    if any(d.min()>=-tol or d.max()<=tol for d in (da,db)):
        return 0.
    u=np.cross(na,nb);u/=max(np.linalg.norm(u),1e-15)
    def interval(t,d):
        values=[]
        for j in range(3):
            i=j-1
            if d[i]*d[j]<0:
                values.append((t[i]+(t[j]-t[i])*d[i]/(d[i]-d[j]))@u)
            if d[j]==0:
                values.append(t[j]@u)
        return min(values),max(values)
    ai,bi=interval(a,da),interval(b,db)
    return max(0.,min(ai[1],bi[1])-max(ai[0],bi[0]))

results={}
visibility={}
for s in sites:
    p=np.array(s['exit']);side='port' if '-port' in s['name'] else 'starboard'
    sign=int(side=='starboard')
    keys=[f'part_{n+sign:05}' for n in (2525,2527,2529)]
    local={}
    for k,(tris,lo,hi) in parts.items():
        mask=(hi>=p-[42,42,42]).all(1)&(lo<=p+[42,42,42]).all(1)
        if mask.any():
            t=tris[mask]
            local[k]=(t,raw(t))
    row={}
    for i,k in enumerate(keys):
        t,tree=local[k]
        for other,(ts,other_tree) in local.items():
            if other in keys[:i+1]:continue
            pairs=tree.overlap(other_tree)
            crossings=[v for a,b in pairs if (v:=crossing_length(t[a],ts[b]))>.003]
            if crossings:
                row[k+' / '+other]={'pairs':len(crossings),'longestCm':round(max(crossings),3)}
    print(s['name'],row,flush=True)
    results[s['name']]=row
    if s['name'].startswith('side-'):
        # Sample the visible edge of every petal from the recorded oblique camera.
        eye=np.array([1010.,745. if sign else -745.,85.])
        axis=np.array(s['axis'])
        metal=local[keys[1]][1]
        counts={}
        for a in np.arange(80)*2*np.pi/80:
            pos=p+.70*(np.cos(a)*np.array([-24,0,18])+np.sin(a)*np.array([8,0,9]))
            target=metal.ray_cast(pos+axis*50,-axis,100)[0]
            assert target is not None
            direction=np.asarray(target)-eye
            distance=np.linalg.norm(direction);direction/=distance
            hits=[]
            for owner,(_,tree) in local.items():
                hit=tree.ray_cast(eye,direction,distance+.05)
                if hit[0] is not None:hits.append((hit[3],owner))
            owner=min(hits)[1]
            counts[owner]=counts.get(owner,0)+1
        visibility[s['name']]=counts
        print('oblique lip',s['name'],counts,flush=True)
(geometry/'crossings.json').write_text(json.dumps(results,indent=2))
(geometry/'camera-rim.json').write_text(json.dumps(visibility,indent=2))
if geometry.name.endswith('-r1'):
    from K01FourGear918 import sweep
    kit=sweep.fit.gear()
    gaps={}
    for station in (s for s in sites if s['name'].endswith('-lower')):
        rear=station['name'].startswith('aft')
        port='-port-' in station['name']
        nozzle=[]
        for n in (2525,2527,2529):
            t,lo,hi=parts[f'part_{n+int(not port):05}']
            p=np.array(station['exit'])
            nozzle.extend(t[((hi>=p-42)&(lo<=p+42)).all(1)].reshape(-1,3)[:,0])
        max_x=max(nozzle)
        gap=float('inf')
        for i in range(201):
            poses=sweep.rear_pose(i/200) if rear else sweep.fit.doors.sample.motion(i/200)
            for n,t in kit.items():
                rot,loc=poses[n]
                xs=t@rot[0]+loc[0]+(-1363 if rear else 0)
                gap=min(gap,float(xs.min())-max_x)
        gaps[station['name']]=round(gap,3)
    (geometry/'gear-longitudinal-gap.json').write_text(json.dumps(gaps,indent=2))
    print('gear sweep: minimum X separation (cm)',gaps)
    assert min(gaps.values())>0
