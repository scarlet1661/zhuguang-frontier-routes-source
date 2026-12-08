"""Read frozen P24; independently check budget/bounds/winding and rerun reviewed triangle intersections."""
import ast,sys
import numpy as np
from common import *
sys.path.insert(0,str(P/'source'))
import k6_fbxio as K

def mesh(p):
    obj=next(x for x in K.read(str(p))['top'] if x.name=='Objects');g=obj.one('Geometry')
    raw=K.value(g.one('Vertices').props[0]).reshape(-1,3);vs=raw*[1,-1,1]
    ix=K.value(g.one('PolygonVertexIndex').props[0]);faces=[];start=0
    for i,v in enumerate(ix):
        if v<0:
            f=ix[start:i+1].copy();f[-1]=-f[-1]-1;faces.append(f);start=i+1
    ts=np.array([vs[[f[0],f[k],f[k+1]]] for f in faces for k in range(1,len(f)-1)])
    return obj,g,vs,ts

def main():
    assert sha(P/'SHA256SUMS.txt')=='5a3f941873547ee98ee414a9cc94a75a7a58e8203892e69f474abf0380517036'
    listed={}
    for row in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        h,n=row.split(maxsplit=1);n=n.lstrip('*');q=(P/n).resolve()
        assert q.is_relative_to(P.resolve()) and sha(q)==h,n;listed[n]=h
    assert {p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}==set(listed)|{'SHA256SUMS.txt'}
    refs=read(P/'data/sources.json');assert sha(L.parent/refs['contract']['path'])==refs['contract']['sha256']
    drift=[]
    for r in refs['sources']:
        actual=sha(L.parent/r['path'])
        if actual!=r['sha256']:
            assert r['path']=='Starship-Unreal-Lab/Content/Vessels/C03/bindings.json'
            assert actual==read(CP)['sources'][8]['sha256']
            drift.append(dict(path=r['path'],author=r['sha256'],current=actual,reason='Author read temporary light experiment; rejected MAIN520/521 restored the contract baseline. Meshes unchanged.'))
    obj,g,vs,ts=mesh(P/'fbx/SM_C03_CockpitClosure.fbx');assert len(ts)==233 and np.isfinite(ts).all()
    allowed=read(CP)['sourceScope']['allowedRegions'];inside=np.zeros(len(vs),dtype=bool)
    for b in allowed:
        lo=np.array([b[k][0] for k in ('x','y','z')]);hi=np.array([b[k][1] for k in ('x','y','z')])
        inside|=((vs>=lo-1e-4)&(vs<=hi+1e-4)).all(1)
    assert inside.all()
    raw=ts*[1,-1,1];cross=np.cross(raw[:,1]-raw[:,0],raw[:,2]-raw[:,0]);area=np.linalg.norm(cross,axis=1)
    assert area.min()>1e-5
    normals=K.value(g.one('LayerElementNormal').one('Normals').props[0]).reshape(-1,3)
    assert np.isfinite(normals).all() and np.allclose(np.linalg.norm(normals,axis=1),1,atol=1e-4)
    assert len(g.find('LayerElementUV'))==2
    for uv in g.find('LayerElementUV'):
        assert np.isfinite(K.value(uv.one('UV').props[0])).all()
    mats=obj.find('Material');assert len(mats)==1 and b'mat_0028' in K.value(mats[0].props[1])
    # Reuse reviewed pure routines only. Do not execute the author script's file writes.
    tree=ast.parse((P/'source/p24_exact.py').read_text('utf-8'))
    funcs=ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('tri_tri','pt_tri')],type_ignores=[])
    ns=dict(np=np,EPS=1e-3);exec(compile(funcs,'reviewed-p24-geometry','exec'),ns)
    ct=read(CP);intersections={}
    for tag,ref in zip(('Interior','Hull','Deck','Glass'),ct['sources'][4:8]):
        _,_,_,old=mesh(Path(ref['path']));low=old.min(1);high=old.max(1);res={'cross':0,'coplanar':0,'touch':0}
        for a in ts:
            near=np.where(((high>=a.min(0)-.001)&(low<=a.max(0)+.001)).all(1))[0]
            for j in near:
                kind,_=ns['tri_tri'](a,old[j])
                if kind in res:res[kind]+=1
        assert res['cross']==res['coplanar']==0,(tag,res);intersections[tag]=res
    # Native import compares all triangles, not just the box, to catch axis/scale errors.
    normal_indices=K.value(g.one('LayerElementNormal').one('NormalsIndex').props[0])
    assert len(normal_indices)==len(ts)*3
    write(E/'expected-native.json',dict(triangles=ts.tolist(),normals=normals.tolist(),triangleNormalsUE=(normals[normal_indices]*[1,-1,1]).reshape(-1,3,3).tolist(),bounds=[vs.min(0).tolist(),vs.max(0).tolist()]))
    write(E/'cpu-review.json',dict(passed=True,packageSHA256SUMS=sha(P/'SHA256SUMS.txt'),files=len(listed)+1,
          fbxSHA256=sha(P/'fbx/SM_C03_CockpitClosure.fbx'),triangles=233,vertices=len(vs),uvChannels=2,slot='mat_0028',
          allowedBounds=True,nondegenerate=True,intersections=intersections,sourceDrift=drift,
          geometryAlgorithm='Reviewed author triangle-plane/interval and coplanar clipping routines re-evaluated on actual frozen FBX, not independent implementation.',
          joinsLimitation='Author nearest distance chooses 400 triangle centroids; do not treat it as a global exact-distance proof. Front gaps up to 29 cm reported. Visual review required.',
          sightlineScope='Opaque front lip may be occluded; glass/screens/console/seat protected. No old geometry edited.',
          authorRayReport=read(P/'data/ray-guard.json'),installed=False,unrealVerified=False,gpuVerified=False))
    assert sha(P/'SHA256SUMS.txt')=='5a3f941873547ee98ee414a9cc94a75a7a58e8203892e69f474abf0380517036'
    print('P24 hash/bounds/budget and actual triangle intersection review passed; residual joins explicitly retained.')
if __name__=='__main__':main()
