"""Read-only native-buffer comparison and bounded, CPU mechanism broadphase.

The latter uses the archived movement oracle, not a fresh native sweep. Never
promote its result into a continuous collision or installation approval.
"""
import importlib.util, collections, itertools, json
from pathlib import Path
import numpy as np

sp=importlib.util.spec_from_file_location('r248',Path(__file__).with_name('Review-Turret248.py'))
M=importlib.util.module_from_spec(sp);sp.loader.exec_module(M)
E=Path(M.J(M.OUT/'native-run.json')['evidence'])

def native():
    rows=[]
    for p in sorted((M.PKG/'fbx').glob('*.fbx')):
        a=M.F.component(p);src=a['vertices']*[1,-1,1]
        key=lambda tri:tuple(sorted(tuple(np.round(src[i],3)) for i in tri))
        expected=collections.Counter(key(tri) for tri in a['triangles'])
        for phase in ('import','reload'):
            data=M.J(E/(phase+'-'+p.stem+'-render.json'))
            v=np.array(data['verticesCm']);t=np.array(data['triangles']).reshape(-1,3);n=np.array(data['normals'])
            d=np.linalg.norm(v[:,None]-src[None],axis=2);ids=d.argmin(1)
            maximum=float(d.min(1).max());actual=collections.Counter(key(ids[tri]) for tri in t)
            cross=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])
            cross/=np.linalg.norm(cross,axis=1)[:,None]
            n/=np.linalg.norm(n,axis=1)[:,None]
            # UE front-face winding is opposite right-handed numpy cross.
            outward=-np.sum(cross*n[t].mean(1),axis=1)
            ok=maximum<.001 and actual==expected and float(outward.min())>.9
            rows.append(dict(file=p.name,phase=phase,maxVertexErrorCm=maximum,
                trianglesUnchanged=actual==expected,minOutwardNormalDot=float(outward.min()),passed=ok))
    M.W('turret-native-buffer-review.json',dict(passed=all(r['passed'] for r in rows),checks=rows,
        scope='Actual imported and reloaded render buffers. No GPU/material appearance claim.'))
    assert all(r['passed'] for r in rows)

def matrix(values):
    x=np.array(values).reshape(4,4);perm=[2,0,1]
    y=np.eye(4);y[:3,:3]=x[:3,:3][perm][:,perm];y[:3,3]=x[:3,3][perm]*100
    return y

def corners(a,b):return np.array(list(itertools.product(*zip(a,b))))
def move(v,m):return v@m[:3,:3].T+m[:3,3]

def broadphase():
    data=M.LAB/'SourceData';bindings=M.J(data/'runtime-bindings.json');oracle=M.J(data/'runtime-unity-oracle.json')
    manifest=M.J(data/'import-manifest.json');nodes={n['id']:n for n in bindings['nodes']}
    parts={p['id']:p for p in manifest['parts']+manifest['colliders']}
    panel_sources={p for d in bindings['motion']['doors'] for p in d['panels']}
    node_by_source={n['source']:n for n in bindings['nodes']}
    def chain(node):
        out=[]
        while node:out.append(nodes[node]['source']);node=nodes[node]['parent']
        return out
    groups={'boarding':[],'freight':[],'doors':[]}
    for actor in bindings['actors']:
        if actor['actor'] not in parts or not actor['node']:continue
        ancestors=chain(actor['node']);group='freight' if 'n00518' in ancestors else 'boarding' if 'n00306' in ancestors else 'doors' if any(s in panel_sources for s in ancestors) else None
        if group:
            p=parts[actor['actor']];initial=matrix(nodes[actor['node']]['world'])
            local=move(corners(p['boundsMin'],p['boundsMax']),np.linalg.inv(initial))
            groups[group].append((actor,nodes[actor['node']]['source'],local,ancestors))
    # Every sampled visual/collider AABB is retained in the union. This can only
    # overestimate geometry for those samples, but says nothing between frames.
    group_bounds={}
    for group,items in groups.items():
        assert items, 'Missing mechanism membership: '+group
        lo=np.full(3,np.inf);hi=-lo;count=0
        frames=oracle['frames'] if group!='doors' else [oracle['frames'][-1]]
        for frame in frames:
            poses={p['id']:matrix(p['world']) for p in frame['poses']}
            for actor,source,local,ancestors in items:
                v=move(local,poses[source])
                for f in ([0,1] if group=='doors' else [0]):
                    delta=np.zeros(3)
                    if group=='doors':
                        panel=next(s for s in ancestors if s in panel_sources)
                        door=next(d for d in bindings['motion']['doors'] if panel in d['panels'])
                        root=node_by_source[door['id']];sign=-1 if door['panels'].index(panel)==0 else 1
                        # Difference from the imported panel pose, not an assumed closed reference.
                        base_rel=np.linalg.inv(matrix(root['world']))@matrix(node_by_source[panel]['world'])
                        target_y=sign*(door['halfWidth']*.5+f*(door['halfWidth']+.05))*100
                        delta=matrix(root['world'])[:3,:3]@np.array([0,target_y-base_rel[1,3],0])
                    q=v+delta;lo=np.minimum(lo,q.min(0));hi=np.maximum(hi,q.max(0));count+=1
        group_bounds[group]=dict(actors=len(items),samples=count,minCm=lo.tolist(),maxCm=hi.tolist())
    meshes={}
    for p in (M.PKG/'fbx').glob('*.fbx'):
        a=M.F.component(p);meshes[p.stem.removeprefix('SM_K01Def_')]=a['vertices']*[1,-1,1]
    results={}
    poses=[(float(y),0,float(e)) for y in np.linspace(-175,175,71) for e in np.linspace(-5,75,17)]
    poses += [M.stow(float(s),float(y),float(e)) for s in np.linspace(0,1,101) for y in [-175,0,175] for e in [-5,0,75]]
    for site in ('T1','T2'):
        lo=np.full(3,np.inf);hi=-lo
        for y,a,p in poses:
            for pid,(r,t) in M.hierarchy(y,a,p).items():
                v=meshes[pid+'_'+site if pid=='base' else pid]@r.T+t+M.SITES[site]['originUeCm']
                lo=np.minimum(lo,v.min(0));hi=np.maximum(hi,v.max(0))
        dist={}
        for group,g in group_bounds.items():
            gap=np.maximum(np.maximum(lo-np.array(g['maxCm']),np.array(g['minCm'])-hi),0)
            dist[group]=dict(unionAabbSeparationCm=float(np.linalg.norm(gap)),axisGapCm=gap.tolist(),
                interpretation='sampled union AABBs disjoint' if np.any(gap>0) else 'broadphase inconclusive; not a collision finding')
        results[site]=dict(turretPoseSamples=len(poses),minCm=lo.tolist(),maxCm=hi.tolist(),groups=dist)
    refs=[data/'runtime-bindings.json',data/'runtime-unity-oracle.json',data/'import-manifest.json',M.LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerMechanisms.cpp']
    M.W('turret-mechanism-broadphase.json',dict(task='MAIN248',nativeSweepVerified=False,continuousVerified=False,
        scope='SourceData imported geometry bounding boxes, 101 archived oracle frames, door linear endpoints, sampled turret envelopes; excludes later runtime geometry substitutions.',
        sources={str(p.relative_to(M.ROOT)).replace('\\','/'):M.sha(p) for p in refs},mechanisms=group_bounds,sites=results,
        pending=['Fresh native full-game sweeps with turret and repaired collision','independent freight lift/entry gate extremes','continuous interpolation bound and current replacement membership']))

if __name__=='__main__':
    native();broadphase();print(json.dumps({'nativeBuffersPassed':True,'mechanismReport':'turret-mechanism-broadphase.json'}))
